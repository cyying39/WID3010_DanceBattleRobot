from __future__ import annotations
from poses.pose_library import PoseLibrary, ReferencePose
from vision.pose_scorer import PoseScorer
from game.config import TOTAL_ROUNDS


class RoundManager:
    def __init__(self, pose_library: PoseLibrary, total_rounds: int = TOTAL_ROUNDS):
        self._library      = pose_library
        self._total        = total_rounds
        self._current      = 0
        self._sequence: list[ReferencePose] = []
        self._p1_total     = 0
        self._p2_total     = 0
        self._p1_last      = 0
        self._p2_last      = 0
        self._p1_last_raw  = 0.0   # raw 0.0–1.0 score for star rating
        self._p2_last_raw  = 0.0
        # history: list of (pose_name, p1_pts, p2_pts, p1_stars, p2_stars)
        self._history: list[tuple[str, int, int, int, int]] = []

    def start_game(self) -> None:
        self._sequence = self._library.get_random_sequence(self._total)
        self._current  = 0
        self._p1_total = 0
        self._p2_total = 0
        self._p1_last  = 0
        self._p2_last  = 0
        self._p1_last_raw = 0.0
        self._p2_last_raw = 0.0
        self._history  = []

    def current_pose(self) -> ReferencePose:
        idx = min(self._current, len(self._sequence) - 1)
        return self._sequence[idx]

    def record_scores(self, p1_score: float, p2_score: float) -> None:
        self._p1_last_raw = p1_score
        self._p2_last_raw = p2_score
        self._p1_last = PoseScorer.score_to_points(p1_score)
        self._p2_last = PoseScorer.score_to_points(p2_score)
        self._p1_total += self._p1_last
        self._p2_total += self._p2_last

        pose_name = self.current_pose().name
        p1_stars  = PoseScorer.score_to_stars(p1_score)
        p2_stars  = PoseScorer.score_to_stars(p2_score)
        self._history.append((pose_name, self._p1_last, self._p2_last, p1_stars, p2_stars))

        self._current += 1

    def get_round_winner(self) -> str:
        if self._p1_last > self._p2_last:
            return "P1"
        if self._p2_last > self._p1_last:
            return "P2"
        return "TIE"

    def get_final_winner(self) -> str:
        if self._p1_total > self._p2_total:
            return "P1"
        if self._p2_total > self._p1_total:
            return "P2"
        return "TIE"

    @property
    def current_round(self) -> int:
        return self._current + 1

    @property
    def rounds_remaining(self) -> int:
        return max(0, self._total - self._current)

    @property
    def p1_total(self) -> int:
        return self._p1_total

    @property
    def p2_total(self) -> int:
        return self._p2_total

    @property
    def p1_last(self) -> int:
        return self._p1_last

    @property
    def p2_last(self) -> int:
        return self._p2_last

    @property
    def p1_last_raw(self) -> float:
        return self._p1_last_raw

    @property
    def p2_last_raw(self) -> float:
        return self._p2_last_raw

    @property
    def history(self) -> list:
        """Returns list of (pose_name, p1_pts, p2_pts, p1_stars, p2_stars)."""
        return self._history