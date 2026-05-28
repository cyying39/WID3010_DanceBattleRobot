from __future__ import annotations
import numpy as np


class FrameSplitter:
    """Crops a full frame into left/right halves for Player 1 and Player 2."""

    def __init__(self, frame_width: int, frame_height: int):
        self._width = frame_width
        self._height = frame_height
        self._mid = frame_width // 2

    def split(self, frame: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Returns (p1_frame, p2_frame) — left half and right half."""
        p1 = frame[:, : self._mid]
        p2 = frame[:, self._mid :]
        return p1, p2

    def get_player_x_offset(self, player: int) -> int:
        """Pixel x-offset to remap landmarks back onto the full frame."""
        return 0 if player == 1 else self._mid
