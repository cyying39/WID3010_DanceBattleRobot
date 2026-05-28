from __future__ import annotations
import cv2
import numpy as np

# MediaPipe Pose connections (subset of the full 35-connection set — key body lines)
_CONNECTIONS = [
    (11, 12),  # shoulders
    (11, 13), (13, 15),  # left arm
    (12, 14), (14, 16),  # right arm
    (11, 23), (12, 24),  # torso sides
    (23, 24),            # hips
    (23, 25), (25, 27),  # left leg
    (24, 26), (26, 28),  # right leg
]

_JOINT_COLOR  = (0, 255, 128)   # green dots
_BONE_COLOR   = (255, 255, 0)   # yellow lines
_JOINT_RADIUS = 5
_BONE_THICK   = 2


def draw_skeleton_on_frame(
    frame: np.ndarray,
    landmarks,           # mediapipe NormalizedLandmark list
    x_offset: int = 0,
    color_joints: tuple = _JOINT_COLOR,
    color_bones: tuple  = _BONE_COLOR,
) -> None:
    """
    Draws skeleton overlay onto frame in-place.
    landmarks: NormalizedLandmark list from pose_landmarks (2D, coords in [0,1]).
    x_offset: add to x when landmarks come from a half-frame but frame is full-width.
    """
    h, w = frame.shape[:2]
    pts: dict[int, tuple[int, int]] = {}
    for idx, lm in enumerate(landmarks):
        if lm.visibility < 0.3:
            continue
        px = int(lm.x * w) + x_offset
        py = int(lm.y * h)
        pts[idx] = (px, py)

    for a, b in _CONNECTIONS:
        if a in pts and b in pts:
            cv2.line(frame, pts[a], pts[b], color_bones, _BONE_THICK)

    for idx, (px, py) in pts.items():
        cv2.circle(frame, (px, py), _JOINT_RADIUS, color_joints, -1)
