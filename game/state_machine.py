from __future__ import annotations
from __future__ import annotations
import time
from enum import Enum, auto


class State(Enum):
    IDLE         = auto()
    COUNTDOWN    = auto()
    JUDGING      = auto()
    ROUND_RESULT = auto()
    GAME_OVER    = auto()


_VALID_TRANSITIONS: dict[State, set[State]] = {
    State.IDLE:         {State.COUNTDOWN},
    State.COUNTDOWN:    {State.JUDGING},
    State.JUDGING:      {State.ROUND_RESULT},
    State.ROUND_RESULT: {State.COUNTDOWN, State.GAME_OVER},
    State.GAME_OVER:    {State.IDLE},
}


class GameStateMachine:
    def __init__(self, pose_duration: float, countdown_sec: int, auto_advance_sec: float):
        self._pose_duration    = pose_duration
        self._countdown_sec    = countdown_sec
        self._auto_advance_sec = auto_advance_sec

        self._state      = State.IDLE
        self._t_entered  = time.perf_counter()

        # Countdown: track which number was last spoken
        self._last_spoken_count = -1
        # Pause support: accumulated paused time
        self._paused_duration = 0.0
        self._pause_start: float | None = None

    # ── Public properties ─────────────────────────────────────────────────────

    @property
    def current(self) -> State:
        return self._state

    @property
    def elapsed(self) -> float:
        paused = self._paused_duration
        if self._pause_start is not None:
            paused += time.perf_counter() - self._pause_start
        return time.perf_counter() - self._t_entered - paused

    @property
    def countdown_value(self) -> int:
        """Returns 3, 2, or 1 while in COUNTDOWN state."""
        remaining = self._countdown_sec - self.elapsed
        return max(1, int(remaining) + 1)

    @property
    def time_remaining(self) -> float:
        if self._state == State.JUDGING:
            return max(0.0, self._pose_duration - self.elapsed)
        if self._state == State.COUNTDOWN:
            return max(0.0, float(self._countdown_sec) - self.elapsed)
        return 0.0

    def pause(self) -> None:
        """Pause the timer (e.g. while robot is speaking)."""
        if self._pause_start is None:
            self._pause_start = time.perf_counter()

    def resume(self) -> None:
        """Resume the timer."""
        if self._pause_start is not None:
            self._paused_duration += time.perf_counter() - self._pause_start
            self._pause_start = None

    # ── Transition ────────────────────────────────────────────────────────────

    def transition(self, new_state: State) -> None:
        if new_state not in _VALID_TRANSITIONS[self._state]:
            raise ValueError(
                f"Illegal transition {self._state.name} → {new_state.name}"
            )
        self._state          = new_state
        self._t_entered      = time.perf_counter()
        self._paused_duration = 0.0
        self._pause_start    = None
        self._last_spoken_count = -1

    # ── Per-frame update ──────────────────────────────────────────────────────

    def update(
        self,
        voice_cmd: "str | None",
        buttons: dict[str, bool],
        rounds_remaining: int,
        is_speaking: bool = False,
    ) -> "str | None":
        elapsed = self.elapsed
        cmd = (voice_cmd or "").lower().strip()
        start_requested = cmd == "start game" or buttons.get("space", False)
        next_requested  = cmd == "next"        or buttons.get("n", False)

        if self._state == State.IDLE:
            if start_requested:
                self.transition(State.COUNTDOWN)
                return "start"

        elif self._state == State.COUNTDOWN:
            cv = self.countdown_value
            # Emit a speak event each time the number changes
            if cv != self._last_spoken_count:
                self._last_spoken_count = cv
                return f"countdown_{cv}"
            # Only auto-advance to JUDGING when timer done AND robot not speaking
            if elapsed >= self._countdown_sec and not is_speaking:
                self.transition(State.JUDGING)
                return "judging_start"

        elif self._state == State.JUDGING:
            if elapsed >= self._pose_duration:
                self.transition(State.ROUND_RESULT)
                return "round_end"

        elif self._state == State.ROUND_RESULT:
            # Manual next always works instantly — auto-advance waits for speech
            advance = next_requested or (elapsed >= self._auto_advance_sec and not is_speaking)
            if advance:
                if rounds_remaining > 0:
                    self.transition(State.COUNTDOWN)
                    return "next_round"
                else:
                    self.transition(State.GAME_OVER)
                    return "game_over"

        elif self._state == State.GAME_OVER:
            if start_requested:
                self.transition(State.IDLE)
                return "restart"

        return None