from __future__ import annotations
from game.config import TOLERANCE_DEG, ANGLE_WEIGHTS

_JOINT_HINTS: dict[str, tuple[tuple, tuple]] = {
    "left_shoulder_abduction":  (("Left arm way up!", "Left arm higher!", "Left arm a bit higher"), ("Left arm way down!", "Lower your left arm", "Left arm slightly lower")),
    "right_shoulder_abduction": (("Right arm way up!", "Right arm higher!", "Right arm a bit higher"), ("Right arm way down!", "Lower your right arm", "Right arm slightly lower")),
    "left_elbow":               (("Bend left elbow a lot!", "Bend left elbow more!", "Left elbow a bit more"), ("Straighten left arm fully!", "Straighten left arm!", "Left arm almost straight")),
    "right_elbow":              (("Bend right elbow a lot!", "Bend right elbow more!", "Right elbow a bit more"), ("Straighten right arm fully!", "Straighten right arm!", "Right arm almost straight")),
    "left_shoulder_flexion":    (("Left arm forward — a lot!", "Reach left arm forward!", "Left arm a touch forward"), ("Left arm back — a lot!", "Pull left arm back!", "Left arm slightly back")),
    "right_shoulder_flexion":   (("Right arm forward — a lot!", "Reach right arm forward!", "Right arm a touch forward"), ("Right arm back — a lot!", "Pull right arm back!", "Right arm slightly back")),
    "left_hip_flexion":         (("Bend left knee much more!", "Bend your left knee!", "Left knee a bit more"), ("Stand up more on left!", "Straighten left side!", "Left leg almost straight")),
    "right_hip_flexion":        (("Bend right knee much more!", "Bend your right knee!", "Right knee a bit more"), ("Stand up more on right!", "Straighten right side!", "Right leg almost straight")),
    "left_knee":                (("Squat left leg deeper!", "Bend left knee more!", "Left knee slightly more"), ("Straighten left leg fully!", "Straighten left leg!", "Left leg nearly straight")),
    "right_knee":               (("Squat right leg deeper!", "Bend right knee more!", "Right knee slightly more"), ("Straighten right leg fully!", "Straighten right leg!", "Right leg nearly straight")),
    "left_hip_abduction":       (("Spread left leg out wide!", "Left leg wider!", "Left foot a bit wider"), ("Bring left leg in close!", "Left leg closer in!", "Left foot slightly closer")),
    "right_hip_abduction":      (("Spread right leg out wide!", "Right leg wider!", "Right foot a bit wider"), ("Bring right leg in close!", "Right leg closer in!", "Right foot slightly closer")),
}

_POSITIVE = ["PERFECT! Hold it!", "Nailed it! Stay there!", "Amazing! Keep holding!", "Yes! Don't move!"]
_GOOD     = ["Great! Almost perfect!", "Looking good! Hold steady!", "So close! Keep it up!"]


def _pick_hint(err: float, low_hints: tuple, high_hints: tuple, is_low: bool) -> str:
    hints = low_hints if is_low else high_hints
    ratio = err / TOLERANCE_DEG
    if ratio >= 0.65: return hints[0]
    if ratio >= 0.35: return hints[1]
    return hints[2]


class PoseScorer:
    def __init__(self, weights: dict[str, float] | None = None):
        self._weights      = weights or ANGLE_WEIGHTS
        self._positive_idx = 0
        self._good_idx     = 0

    def score(
        self,
        detected_angles: dict[str, float],
        reference_angles: dict[str, float],
    ) -> tuple[float, dict[str, float]]:
        errors: dict[str, float] = {}
        weighted_sum = 0.0
        weight_total = 0.0

        for joint, ref_angle in reference_angles.items():
            if joint not in detected_angles:
                continue
            w   = self._weights.get(joint, 1.0)
            err = abs(detected_angles[joint] - ref_angle)
            errors[joint] = detected_angles[joint] - ref_angle  # signed
            similarity = max(0.0, 1.0 - err / TOLERANCE_DEG)
            weighted_sum += w * similarity
            weight_total += w

        overall = (weighted_sum / weight_total) if weight_total > 0 else 0.0
        return overall, errors

    def get_feedback_hints(
        self,
        detected_angles: dict[str, float],
        reference_angles: dict[str, float],
        per_joint_error: dict[str, float],
        score: float = 0.0,
        max_hints: int = 2,
    ) -> list[str]:
        if score >= 0.85:
            return [_POSITIVE[self._positive_idx % len(_POSITIVE)]]
        if score >= 0.68:
            return [_GOOD[self._good_idx % len(_GOOD)]]

        threshold = TOLERANCE_DEG * 0.25
        candidates = [
            (abs(err), joint)
            for joint, err in per_joint_error.items()
            if abs(err) > threshold and joint in _JOINT_HINTS
        ]
        candidates.sort(reverse=True)

        hints = []
        for err, joint in candidates[:max_hints]:
            detected  = detected_angles.get(joint, 0)
            reference = reference_angles.get(joint, 0)
            low_hints, high_hints = _JOINT_HINTS[joint]
            hints.append(_pick_hint(err, low_hints, high_hints, detected < reference))
        return hints

    @staticmethod
    def score_to_stars(score: float) -> int:
        if score >= 0.90: return 5
        if score >= 0.75: return 4
        if score >= 0.55: return 3
        if score >= 0.35: return 2
        return 1

    @staticmethod
    def score_to_points(score: float) -> int:
        return round(score * 100)