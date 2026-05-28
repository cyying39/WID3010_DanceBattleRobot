from __future__ import annotations
import time

import pygame

from game.config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, FPS,
    CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT,
    POSE_DURATION, COUNTDOWN_SEC, AUTO_ADVANCE_SEC, TOTAL_ROUNDS,
)
from game.state_machine import GameStateMachine, State
from game.round_manager import RoundManager
from vision.camera_ros import CameraSource
from vision.frame_splitter import FrameSplitter
from vision.pose_detector import PoseDetector, PoseResult
from vision.pose_scorer import PoseScorer
from utils.angle_math import extract_joint_angles
from poses.pose_library import PoseLibrary
from poses.pose_renderer import PoseRenderer
from ui.display_manager import DisplayManager
from audio.sound_effects import SoundEffects
from audio.robot_voice_ros import RobotVoice
from ai.coach import AICoach


class GameController:
    def __init__(self):
        self._camera        = CameraSource(CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT)
        self._splitter: FrameSplitter | None = None
        self._detector      = PoseDetector()
        self._scorer        = PoseScorer()
        self._library       = PoseLibrary()
        self._renderer      = PoseRenderer()
        self._display       = DisplayManager(WINDOW_WIDTH, WINDOW_HEIGHT, FPS)
        self._sfx           = SoundEffects()
        self._robot_voice   = RobotVoice()
        self._ai_coach      = AICoach()
        self._sm            = GameStateMachine(POSE_DURATION, COUNTDOWN_SEC, AUTO_ADVANCE_SEC)
        self._rounds: RoundManager | None = None

        self._p1_score:  float     = 0.0
        self._p2_score:  float     = 0.0
        self._p1_hints:  list[str] = []
        self._p2_hints:  list[str] = []
        self._p1_errors: dict      = {}
        self._p2_errors: dict      = {}

        self._p1_sum:   float = 0.0
        self._p2_sum:   float = 0.0
        self._p1_frames: int  = 0
        self._p2_frames: int  = 0

        self._p1_final: float = 0.0
        self._p2_final: float = 0.0

        self._game_over_start: float  = 0.0
        self._game_over_spoken: bool  = False
        self._round_result_spoken: bool = False

        self._voice_listener  = None
        self._last_countdown  = 99
        self._judging_frame   = 0
        self._idle_spoken     = False
        self._quit_requested  = False

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def initialize(self) -> None:
        self._library.load()
        self._display.init()
        self._camera.open()
        actual_w, actual_h = self._camera.frame_size
        self._splitter = FrameSplitter(actual_w, actual_h)
        self._robot_voice.start()
        self._ai_coach.start()
        print(f"[Camera] actual resolution: {actual_w}x{actual_h}")

    def cleanup(self) -> None:
        self._camera.release()
        self._detector.close()
        if self._voice_listener is not None:
            self._voice_listener.stop()
        self._robot_voice.stop()
        self._ai_coach.stop()
        self._display.quit()

    # ── Main loop tick ────────────────────────────────────────────────────────

    def update(self) -> bool:
        """Returns False when the game should quit."""
        # ── 1. Read camera ────────────────────────────────────────────────────
        ok, full_frame = self._camera.read()
        p1_frame = p2_frame = None
        p1_result = p2_result = None

        if ok and full_frame is not None and self._splitter is not None:
            p1_frame, p2_frame = self._splitter.split(full_frame)
            p1_result, p2_result = self._detector.detect(p1_frame, p2_frame)

        # ── 2. Pose scoring (only during JUDGING) ─────────────────────────────
        if self._sm.current == State.JUDGING and self._rounds is not None:
            ref_angles = self._rounds.current_pose().angles
            self._update_player_score(1, p1_result, ref_angles)
            self._update_player_score(2, p2_result, ref_angles)
            self._judging_frame += 1
            # Smart feedback every ~2 seconds, only if robot is free and >3s remaining
            if (self._judging_frame % 60 == 0
                    and not self._robot_voice.is_speaking
                    and self._sm.time_remaining > 3.0):
                self._give_live_feedback()
            # Request AI coaching only when >3s remaining
            if self._sm.time_remaining > 3.0:
                if self._p1_score > 0 and self._p1_errors:
                    self._ai_coach.request_coaching(
                        1, self._p1_score, self._p1_errors,
                        on_complete=self._on_ai_coaching
                    )
                if self._p2_score > 0 and self._p2_errors:
                    self._ai_coach.request_coaching(
                        2, self._p2_score, self._p2_errors,
                        on_complete=self._on_ai_coaching
                    )

        # ── 3. Input ──────────────────────────────────────────────────────────
        voice_cmd = self._drain_voice()
        if self._quit_requested:
            return False
        buttons, quit_requested = self._process_events()
        if quit_requested:
            return False

        # ── 4. State machine ──────────────────────────────────────────────────
        remaining = self._rounds.rounds_remaining if self._rounds else 1
        event = self._sm.update(voice_cmd, buttons, remaining,
                                is_speaking=self._robot_voice.is_speaking)
        self._handle_event(event)

        # ── 5. Countdown sound handled via events now ─────────────────────────

        # ── 6. Idle speech (say once when entering idle screen) ───────────────
        if self._sm.current == State.IDLE and not self._idle_spoken:
            self._robot_voice.say_idle()
            self._idle_spoken = True

        # ── 7. Game over speech (once, after animation settles) ───────────────
        if self._sm.current == State.GAME_OVER and self._rounds:
            anim_t = time.perf_counter() - self._game_over_start
            if anim_t >= 1.0 and not self._game_over_spoken:
                self._robot_voice.say_game_over(
                    self._rounds.get_final_winner(),
                    self._rounds.p1_total,
                    self._rounds.p2_total,
                )
                self._game_over_spoken = True

        # ── 7. Render ─────────────────────────────────────────────────────────
        target_surf = None
        if self._rounds is not None:
            target_surf = self._renderer.render(self._rounds.current_pose())

        round_num = self._rounds.current_round if self._rounds else 1

        self._display.render_frame(
            state_name     = self._sm.current.name,
            round_num      = round_num,
            total_rounds   = TOTAL_ROUNDS,
            p1_frame       = p1_frame,
            p2_frame       = p2_frame,
            p1_result      = p1_result,
            p2_result      = p2_result,
            target_surface = target_surf,
            p1_score       = self._p1_score,
            p2_score       = self._p2_score,
            p1_hints       = self._p1_hints,
            p2_hints       = self._p2_hints,
            time_remaining = self._sm.time_remaining,
            p1_total       = self._rounds.p1_total if self._rounds else 0,
            p2_total       = self._rounds.p2_total if self._rounds else 0,
        )

        if self._sm.current == State.ROUND_RESULT and self._rounds:
            self._display.draw_round_result(
                self._rounds.get_round_winner(),
                self._rounds.p1_last,
                self._rounds.p2_last,
                self._rounds.p1_total,
                self._rounds.p2_total,
                p1_stars=PoseScorer.score_to_stars(self._rounds.p1_last_raw),
                p2_stars=PoseScorer.score_to_stars(self._rounds.p2_last_raw),
            )

        elif self._sm.current == State.GAME_OVER and self._rounds:
            anim_t = time.perf_counter() - self._game_over_start
            self._display.draw_game_over(
                self._rounds.p1_total,
                self._rounds.p2_total,
                self._rounds.get_final_winner(),
                history=self._rounds.history,
                anim_t=anim_t,
            )

        self._display.tick()
        return True

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _on_ai_coaching(self, player: int, tip: str) -> None:
        """Called from AI coach thread when a tip is ready — speak it."""
        if tip and not self._robot_voice.is_speaking:
            self._robot_voice.speak(f"Player {player}, {tip}", interrupt=False)

    def _give_live_feedback(self) -> None:
        """Speak hint for loser, encouragement for winner."""
        p1 = self._p1_score
        p2 = self._p2_score

        # If player not detected, ask them to step in
        if p1 == 0 and p2 == 0:
            self._robot_voice.speak("Both players, please step into frame!", interrupt=False)
            return
        if p1 == 0:
            self._robot_voice.speak("Player 1, please step into frame!", interrupt=False)
        if p2 == 0:
            self._robot_voice.speak("Player 2, please step into frame!", interrupt=False)

        if p1 >= p2:
            loser_hints  = self._p2_hints
            loser_name   = "Player 2"
            winner_score = p1
            loser_score  = p2
        else:
            loser_hints  = self._p1_hints
            loser_name   = "Player 1"
            winner_score = p2
            loser_score  = p1

        # Winner gets encouragement if doing well
        if winner_score >= 0.68:
            self._robot_voice.say_encouragement(self._judging_frame, interval=1)

        # Loser gets hint only if detected and scoring low
        if loser_score < 0.5 and loser_hints:
            hint = loser_hints[0]
            if "frame" not in hint.lower():
                self._robot_voice.speak(f"{loser_name}, {hint}", interrupt=False)

    def _update_player_score(self, player: int, result, ref_angles: dict) -> None:
        if player == 1:
            self._p1_frames += 1
        else:
            self._p2_frames += 1

        if result is None:
            if player == 1:
                self._p1_score = 0.0
                self._p1_hints = ["Move into frame!"]
            else:
                self._p2_score = 0.0
                self._p2_hints = ["Move into frame!"]
            return
        try:
            detected = extract_joint_angles(result.world_landmarks)
            score, errors = self._scorer.score(detected, ref_angles)
            hints = self._scorer.get_feedback_hints(detected, ref_angles, errors, score=score)
            if player == 1:
                self._p1_score   = score
                self._p1_hints   = hints
                self._p1_errors  = errors
                self._p1_sum    += score
            else:
                self._p2_score   = score
                self._p2_hints   = hints
                self._p2_errors  = errors
                self._p2_sum    += score
        except Exception:
            pass

    def _handle_event(self, event: "str | None") -> None:
        if event is None:
            return

        if event == "start":
            self._rounds = RoundManager(self._library, TOTAL_ROUNDS)
            self._rounds.start_game()
            self._p1_score = self._p2_score = 0.0
            self._p1_hints = self._p2_hints = []
            self._game_over_spoken = False
            self._round_result_spoken = False
            self._idle_spoken = False

        elif event in ("countdown_3", "countdown_2", "countdown_1"):
            num = int(event.split("_")[1])
            self._sfx.play_countdown_beep()

        elif event == "judging_start":
            self._sfx.play_go()
            self._p1_score = self._p2_score = 0.0
            self._p1_sum   = self._p2_sum   = 0.0
            self._p1_frames = self._p2_frames = 0
            self._judging_frame = 0
            self._ai_coach.clear_tips()

        elif event == "round_end":
            if self._rounds and not self._round_result_spoken:
                self._rounds.record_scores(self._p1_score, self._p2_score)
                self._robot_voice.say_round_result(
                    self._rounds.get_round_winner(),
                    self._rounds.p1_last,
                    self._rounds.p2_last,
                )
                self._round_result_spoken = True
            self._sfx.play_round_end()

        elif event == "game_over":
            self._game_over_start  = time.perf_counter()
            self._game_over_spoken = False
            self._sfx.play_winner()

        elif event == "next_round":
            self._p1_score = self._p2_score = 0.0
            self._p1_sum   = self._p2_sum   = 0.0
            self._p1_frames = self._p2_frames = 0
            self._p1_hints = self._p2_hints = []
            self._judging_frame = 0
            self._round_result_spoken = False

        elif event == "restart":
            self._rounds = None
            self._p1_score = self._p2_score = 0.0
            self._p1_sum   = self._p2_sum   = 0.0
            self._p1_frames = self._p2_frames = 0
            self._game_over_spoken = False
            self._idle_spoken = False

    def _process_events(self) -> tuple[dict[str, bool], bool]:
        buttons = {"space": False, "n": False}
        button_rects = self._display.get_button_rects()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return buttons, True
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return buttons, True
                if event.key == pygame.K_SPACE:
                    buttons["space"] = True
                if event.key == pygame.K_n:
                    buttons["n"] = True
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                if button_rects.get("next") and button_rects["next"].collidepoint(pos):
                    buttons["n"] = True
                if button_rects.get("stop") and button_rects["stop"].collidepoint(pos):
                    return buttons, True

        return buttons, False

    def _drain_voice(self) -> "str | None":
        if self._voice_listener is None:
            return None
        # Drain all pending — stop/quit takes priority
        last_cmd = None
        while True:
            cmd = self._voice_listener.get_command()
            if cmd is None:
                break
            if cmd == "stop":
                self._quit_requested = True
                return None
            if cmd == "pause":
                self._sm.pause()
                self._robot_voice.speak("Paused!", interrupt=True)
            elif cmd == "resume":
                self._sm.resume()
                self._robot_voice.speak("Resuming!", interrupt=True)
            elif cmd == "help":
                self._robot_voice.speak(
                    "Available commands: start game, next, skip, pause, resume, restart, stop.",
                    interrupt=True
                )
            elif cmd == "restart":
                last_cmd = "start game"
            elif cmd == "next":
                self._robot_voice.speak("", interrupt=True)  # interrupt current speech
                last_cmd = cmd
            else:
                last_cmd = cmd
        return last_cmd

    def set_voice_listener(self, listener) -> None:
        self._voice_listener = listener
