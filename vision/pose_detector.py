from __future__ import annotations
from dataclasses import dataclass

import mediapipe as mp
import numpy as np

mp_pose = mp.solutions.pose


@dataclass
class PoseResult:
    landmarks: list       # 2D NormalizedLandmark list (33 points, coords in [0,1])
    world_landmarks: list # 3D world coords (metres, body-centre origin)
    visibility: float     # mean visibility across key joints


class PoseDetector:
    """
    Wraps two MediaPipe Pose instances — one per player.
    Player 1 receives the left half-frame, Player 2 the right half-frame.
    """

    _KEY_JOINTS = [11, 12, 13, 14, 23, 24, 25, 26]  # shoulders, elbows, hips, knees

    def __init__(
        self,
        min_detection_confidence: float = 0.3,   # was 0.5
        min_tracking_confidence: float = 0.3,    # was 0.5
    ):
        self._pose1 = mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self._pose2 = mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )

    def detect(
        self, p1_frame: np.ndarray, p2_frame: np.ndarray
    ) -> tuple["PoseResult | None", "PoseResult | None"]:
        """Returns (p1_result, p2_result). Either may be None if no pose found."""
        r1 = self._process(self._pose1, p1_frame)
        r2 = self._process(self._pose2, p2_frame)
        return r1, r2

    _VISIBILITY_THRESHOLD = 0.4   # was 0.55   # below this → treat as no person in frame

    def _process(self, pose_instance, frame: np.ndarray) -> "PoseResult | None":
        import cv2
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        result = pose_instance.process(rgb)
        if result.pose_landmarks is None:
            return None
        vis = float(
            np.mean(
                [result.pose_landmarks.landmark[i].visibility for i in self._KEY_JOINTS]
            )
        )
        if vis < self._VISIBILITY_THRESHOLD:
            return None
        return PoseResult(
            landmarks=result.pose_landmarks.landmark,
            world_landmarks=result.pose_world_landmarks.landmark,
            visibility=vis,
        )

    def close(self) -> None:
        self._pose1.close()
        self._pose2.close()
