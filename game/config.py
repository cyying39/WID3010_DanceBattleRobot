WINDOW_WIDTH  = 1280
WINDOW_HEIGHT = 720
FPS           = 30

POSE_DURATION   = 10.0  # seconds players have to match pose
COUNTDOWN_SEC   = 3
TOTAL_ROUNDS    = 5
AUTO_ADVANCE_SEC = 4.0  # seconds before ROUND_RESULT auto-advances

CAMERA_INDEX = 0
CAMERA_WIDTH  = 1280
CAMERA_HEIGHT = 720

PLAYER_PANEL_W = 400
TARGET_PANEL_W = 480
PLAYER_PANEL_H = 540

TOLERANCE_DEG = 40.0 # was 65.0  # angle error that maps to 0 similarity

ANGLE_WEIGHTS = {
    "left_shoulder_abduction":  3.0,   # was 2.0 — arms matter most
    "right_shoulder_abduction": 3.0,   # was 2.0
    "left_elbow":               2.5,   # was 1.5
    "right_elbow":              2.5,   # was 1.5
    "left_shoulder_flexion":    2.0,   # was 1.0
    "right_shoulder_flexion":   2.0,   # was 1.0
    "left_hip_flexion":         1.0,   # was 1.5 — legs matter less
    "right_hip_flexion":        1.0,   # was 1.5
    "left_knee":                1.0,   # was 1.5
    "right_knee":               1.0,   # was 1.5
    "left_hip_abduction":       0.5,
    "right_hip_abduction":      0.5,
}

SCORE_PERFECT_THRESHOLD = 0.80
SCORE_GOOD_THRESHOLD    = 0.55
SCORE_OK_THRESHOLD      = 0.30

SCORE_PERFECT_PTS = 100
SCORE_GOOD_PTS    = 70
SCORE_OK_PTS      = 40
SCORE_MISS_PTS    = 0
