"""
extract_poses.py — Auto-extract joint angles from pose images and add to reference_poses.json

Usage:
    python extract_poses.py assets/poses/

What it does:
    1. Scans the folder for image files (.jpg, .jpeg, .png)
    2. Runs MediaPipe Pose on each image to extract joint angles
    3. For each image, asks you for a description and difficulty (1-3)
    4. Appends the new poses to reference_poses.json (skips if name already exists)
"""

import cv2
import json
import os
import sys
import numpy as np

try:
    import mediapipe as mp
except ImportError:
    print("ERROR: mediapipe not installed. Run: pip install mediapipe==0.10.11")
    sys.exit(1)


# ── Same angle logic as utils/angle_math.py ───────────────────────────────────

_LM = {
    "LEFT_SHOULDER":  11, "RIGHT_SHOULDER": 12,
    "LEFT_ELBOW":     13, "RIGHT_ELBOW":    14,
    "LEFT_WRIST":     15, "RIGHT_WRIST":    16,
    "LEFT_HIP":       23, "RIGHT_HIP":      24,
    "LEFT_KNEE":      25, "RIGHT_KNEE":     26,
    "LEFT_ANKLE":     27, "RIGHT_ANKLE":    28,
}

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
    n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
    if n1 < 1e-6 or n2 < 1e-6:
        return 0.0
    cos_angle = np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0)
    return float(np.degrees(np.arccos(cos_angle)))


def extract_joint_angles(world_landmarks) -> dict:
    pts = {}
    for name, idx in _LM.items():
        lm = world_landmarks[idx]
        pts[name] = np.array([lm.x, lm.y, lm.z], dtype=np.float32)

    angles = {}
    for joint, (a_key, v_key, b_key) in _JOINT_TRIPLETS.items():
        a, v, b = pts[a_key], pts[v_key], pts[b_key]
        angles[joint] = round(angle_between_vectors(a - v, b - v), 1)

    return angles


# ── Main extraction logic ──────────────────────────────────────────────────────

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def process_image(image_path: str, pose_detector) -> dict | None:
    """Run MediaPipe on one image, return angles dict or None if no pose found."""
    frame = cv2.imread(image_path)
    if frame is None:
        print(f"  ✗ Could not read image: {image_path}")
        return None

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = pose_detector.process(rgb)

    if result.pose_world_landmarks is None:
        print(f"  ✗ No person detected in: {os.path.basename(image_path)}")
        print(f"    Tips: make sure the full body is visible, good lighting, clear background")
        return None

    angles = extract_joint_angles(result.pose_world_landmarks.landmark)
    return angles


def ask_difficulty() -> int:
    while True:
        raw = input("  Difficulty (1=easy, 2=medium, 3=hard): ").strip()
        if raw in ("1", "2", "3"):
            return int(raw)
        print("  Please enter 1, 2, or 3.")


def name_from_filename(filename: str) -> str:
    """Convert filename to a readable pose name. e.g. 'my_cool_pose.jpg' → 'My Cool Pose'"""
    stem = os.path.splitext(filename)[0]           # remove extension
    return stem.replace("_", " ").replace("-", " ").title()


def main():
    # ── Args ──────────────────────────────────────────────────────────────────
    if len(sys.argv) < 2:
        print("Usage: python extract_poses.py <image_folder>")
        print("Example: python extract_poses.py assets/poses/")
        sys.exit(1)

    folder = sys.argv[1]
    if not os.path.isdir(folder):
        print(f"ERROR: '{folder}' is not a folder.")
        sys.exit(1)

    # ── Find JSON file ─────────────────────────────────────────────────────────
    script_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(script_dir, "poses", "reference_poses.json")
    if not os.path.exists(json_path):
        print(f"ERROR: Could not find reference_poses.json at {json_path}")
        print("Make sure you run this script from the DanceBattleRobot root folder.")
        sys.exit(1)

    with open(json_path, "r", encoding="utf-8") as f:
        existing_poses = json.load(f)

    existing_names = {p["name"].lower() for p in existing_poses}
    print(f"Loaded {len(existing_poses)} existing poses from reference_poses.json\n")

    # ── Find images ────────────────────────────────────────────────────────────
    images = sorted([
        f for f in os.listdir(folder)
        if os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS
    ])

    if not images:
        print(f"No image files found in '{folder}'")
        sys.exit(1)

    print(f"Found {len(images)} image(s) in '{folder}':\n")
    for img in images:
        print(f"  • {img}")
    print()

    # ── MediaPipe setup ────────────────────────────────────────────────────────
    mp_pose = mp.solutions.pose
    pose_detector = mp_pose.Pose(
        static_image_mode=True,      # important: static mode for photos
        model_complexity=2,          # highest accuracy for still images
        enable_segmentation=False,
        min_detection_confidence=0.3,
    )

    # ── Process each image ─────────────────────────────────────────────────────
    new_poses = []
    skipped   = []

    for filename in images:
        image_path = os.path.join(folder, filename)
        suggested_name = name_from_filename(filename)

        print(f"{'─'*55}")
        print(f"Image: {filename}")

        # Ask for pose name (pre-filled from filename)
        raw_name = input(f"  Pose name [{suggested_name}]: ").strip()
        pose_name = raw_name if raw_name else suggested_name

        # Skip if already exists
        if pose_name.lower() in existing_names:
            print(f"  ⚠ '{pose_name}' already exists in reference_poses.json — skipping.")
            skipped.append(filename)
            continue

        # Extract angles
        print(f"  Running MediaPipe...")
        angles = process_image(image_path, pose_detector)

        if angles is None:
            skip = input("  Skip this image? (y/n): ").strip().lower()
            if skip != "n":
                skipped.append(filename)
                continue
            # Let user manually enter a fallback description anyway
            angles = {}

        # Print extracted angles for transparency
        print(f"  ✓ Angles extracted:")
        for joint, val in angles.items():
            print(f"      {joint:<30} {val:6.1f}°")

        # Ask for description and difficulty
        description = input("  Short description (what to do): ").strip()
        if not description:
            description = pose_name
        difficulty = ask_difficulty()

        new_poses.append({
            "name":        pose_name,
            "description": description,
            "difficulty":  difficulty,
            "angles":      angles,
        })
        print(f"  ✓ Added '{pose_name}'")

    pose_detector.close()

    # ── Write back to JSON ─────────────────────────────────────────────────────
    print(f"\n{'═'*55}")
    if new_poses:
        existing_poses.extend(new_poses)
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(existing_poses, f, indent=2, ensure_ascii=False)
        print(f"✓ Added {len(new_poses)} new pose(s) to reference_poses.json")
        print(f"  Total poses now: {len(existing_poses)}")
    else:
        print("No new poses were added.")

    if skipped:
        print(f"\nSkipped {len(skipped)} image(s): {', '.join(skipped)}")

    print("\nDone! Update TOTAL_ROUNDS in game/config.py if you want more rounds.")


if __name__ == "__main__":
    main()