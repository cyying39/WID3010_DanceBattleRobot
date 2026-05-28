from __future__ import annotations
import numpy as np

# MediaPipe landmark indices used for angle calculations
_LM = {
    "LEFT_SHOULDER":  11, "RIGHT_SHOULDER": 12,
    "LEFT_ELBOW":     13, "RIGHT_ELBOW":    14,
    "LEFT_WRIST":     15, "RIGHT_WRIST":    16,
    "LEFT_HIP":       23, "RIGHT_HIP":      24,
    "LEFT_KNEE":      25, "RIGHT_KNEE":     26,
    "LEFT_ANKLE":     27, "RIGHT_ANKLE":    28,
}

# Each entry: (point_a_key, vertex_key, point_b_key)
_JOINT_TRIPLETS = {
    "left_elbow":               ("LEFT_SHOULDER",  "LEFT_ELBOW",    "LEFT_WRIST"),
    "right_elbow":              ("RIGHT_SHOULDER", "RIGHT_ELBOW",   "RIGHT_WRIST"),
    "left_shoulder_abduction":  ("LEFT_ELBOW",     "LEFT_SHOULDER", "LEFT_HIP"),
    "right_shoulder_abduction": ("RIGHT_ELBOW",    "RIGHT_SHOULDER","RIGHT_HIP"),
    "left_shoulder_flexion":    ("LEFT_ELBOW",     "LEFT_SHOULDER", "RIGHT_SHOULDER"),
    "right_shoulder_flexion":   ("RIGHT_ELBOW",    "RIGHT_SHOULDER","LEFT_SHOULDER"),
    "left_hip_flexion":         ("LEFT_KNEE",      "LEFT_HIP",      "LEFT_SHOULDER"),
    "right_hip_flexion":        ("RIGHT_KNEE",     "RIGHT_HIP",     "RIGHT_SHOULDER"),
    "left_knee":                ("LEFT_HIP",       "LEFT_KNEE",     "LEFT_ANKLE"),
    "right_knee":               ("RIGHT_HIP",      "RIGHT_KNEE",    "RIGHT_ANKLE"),
    "left_hip_abduction":       ("LEFT_KNEE",      "LEFT_HIP",      "RIGHT_HIP"),
    "right_hip_abduction":      ("RIGHT_KNEE",     "RIGHT_HIP",     "LEFT_HIP"),
}


def angle_between_vectors(v1: np.ndarray, v2: np.ndarray) -> float:
    """Returns angle in degrees [0, 180] between two 3D vectors."""
    n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
    if n1 < 1e-6 or n2 < 1e-6:
        return 0.0
    cos_angle = np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0)
    return float(np.degrees(np.arccos(cos_angle)))


def extract_joint_angles(world_landmarks) -> dict[str, float]:
    """
    Computes 12 joint angles from MediaPipe world_landmarks.
    world_landmarks: list of NormalizedLandmark with x, y, z in metric space.
    Returns dict mapping joint name → angle in degrees.
    """
    pts = {}
    for name, idx in _LM.items():
        lm = world_landmarks[idx]
        pts[name] = np.array([lm.x, lm.y, lm.z], dtype=np.float32)

    angles: dict[str, float] = {}
    for joint, (a_key, v_key, b_key) in _JOINT_TRIPLETS.items():
        a, v, b = pts[a_key], pts[v_key], pts[b_key]
        angles[joint] = angle_between_vectors(a - v, b - v)

    return angles
