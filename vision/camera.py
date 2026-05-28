from __future__ import annotations
import cv2
import numpy as np


class CameraSource:
    def __init__(self, index: int = 0, width: int = 1280, height: int = 720):
        self._index = index
        self._width = width
        self._height = height
        self._cap: cv2.VideoCapture | None = None

    def open(self) -> None:
        self._cap = cv2.VideoCapture(self._index)
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)
        if not self._cap.isOpened():
            raise RuntimeError(f"Cannot open camera index {self._index}")

    def read(self) -> tuple[bool, np.ndarray]:
        if self._cap is None:
            return False, np.zeros((self._height, self._width, 3), dtype=np.uint8)
        ok, frame = self._cap.read()
        if ok and frame is not None:
            frame = cv2.flip(frame, 1)  # ← add this line (1 = horizontal flip)
        return ok, frame

    def release(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    @property
    def frame_size(self) -> tuple[int, int]:
        """Returns the actual resolution delivered by the camera after open()."""
        if self._cap is not None and self._cap.isOpened():
            return (
                int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            )
        return self._width, self._height
