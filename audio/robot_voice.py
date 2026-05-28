"""
audio/robot_voice.py — TTS via Windows SAPI (win32com), reliable on Windows.
Install: pip install pywin32
"""

import queue
import random
import threading

try:
    import win32com.client
    _TTS_AVAILABLE = True
except ImportError:
    _TTS_AVAILABLE = False
    print("[RobotVoice] pywin32 not installed. Run: pip install pywin32")


_COUNTDOWN = {
    3: "3",
    2: "2",
    1: "1",
    0: ["Go!", "Dance!", "Show me your moves!"],
}

_ENCOURAGEMENT = [
    "Keep going!",
    "Hold it!",
    "Stay there!",
    "Don't move!",
    "Hold the pose!",
]

_ROUND_WINNER = {
    "P1": ["Player 1 wins!", "P1 takes it!"],
    "P2": ["Player 2 wins!", "P2 takes it!"],
    "TIE": ["It's a draw!", "It's a tie!"],
}

_GAME_OVER_WINNER = {
    "P1": ["Player 1 is the champion!", "Player 1 wins!"],
    "P2": ["Player 2 is the champion!", "Player 2 wins!"],
    "TIE": ["It's a tie! Both win!", "Perfect draw!"],
}


class RobotVoice:
    def __init__(self, rate: int = 150, volume: int = 100):
        self._rate    = rate   # words per minute (SAPI: 0-200, default ~150)
        self._volume  = volume # 0-100
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._judging_frame = 0
        self._speaking = False
        self._interrupt = False

    def start(self) -> None:
        if not _TTS_AVAILABLE:
            return
        self._thread = threading.Thread(target=self._speak_loop, daemon=True)
        self._thread.start()
        print("[RobotVoice] Started (win32com SAPI).")

    def stop(self) -> None:
        if not _TTS_AVAILABLE:
            return
        self._queue.put(None)

    def speak(self, text: str, interrupt: bool = True) -> None:
        if not _TTS_AVAILABLE:
            return
        if interrupt:
            self._interrupt = True  # signal thread to stop current speech
            while not self._queue.empty():
                try:
                    self._queue.get_nowait()
                except queue.Empty:
                    break
        if text:
            self._queue.put(text)

    # ── Convenience methods ───────────────────────────────────────────────────

    def say_countdown(self, number: int) -> None:
        val = _COUNTDOWN.get(number, str(number))
        text = random.choice(val) if isinstance(val, list) else val
        self.speak(text, interrupt=True)

    def say_encouragement(self, frame: int, interval: int = 90) -> None:
        if frame - self._judging_frame >= interval:
            self._judging_frame = frame
            self.speak(random.choice(_ENCOURAGEMENT), interrupt=False)

    def say_round_result(self, winner: str, p1_pts: int, p2_pts: int) -> None:
        winner_line = random.choice(_ROUND_WINNER.get(winner, ["Round over!"]))
        self.speak(f"{winner_line} P1: {p1_pts}, P2: {p2_pts}.", interrupt=True)

    def say_game_over(self, winner: str, p1_total: int, p2_total: int) -> None:
        winner_line = random.choice(_GAME_OVER_WINNER.get(winner, ["Game over!"]))
        self.speak(f"Game over! {winner_line} P1: {p1_total}, P2: {p2_total}.", interrupt=True)

    def say_idle(self) -> None:
        self.speak("Say start game to begin!", interrupt=False)

    # ── Background thread ─────────────────────────────────────────────────────

    @property
    def is_speaking(self) -> bool:
        return self._speaking

    def _speak_loop(self) -> None:
        try:
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            speaker.Rate   = 0
            speaker.Volume = self._volume
            print("[RobotVoice] SAPI ready.")

            while True:
                try:
                    text = self._queue.get(timeout=0.5)
                except queue.Empty:
                    continue

                if text is None:
                    break

                self._interrupt = False
                self._speaking  = True
                print(f"[RobotVoice] Speaking: '{text}'")

                # Speak async (1) so we can check interrupt flag
                speaker.Speak(text, 1)  # 1 = SVSFlagsAsync
                # Wait until done or interrupted
                while speaker.Status.RunningState != 1:  # 1 = SRSEDone
                    if self._interrupt:
                        speaker.Speak("", 3)  # 3 = SVSFlagsAsync | SVSFPurgeBeforeSpeak (stop)
                        print("[RobotVoice] Interrupted!")
                        break
                    import time as _time
                    _time.sleep(0.05)

                self._speaking = False

        except Exception as e:
            print(f"[RobotVoice] Error: {e}")
            self._speaking = False