"""
show_joints.py — Visualize MediaPipe detected joints on all pose images

Usage:
    python show_joints.py assets/poses/

Saves annotated images to assets/poses/debug/ folder.
"""

import cv2
import os
import sys
import numpy as np

try:
    import mediapipe as mp
except ImportError:
    print("ERROR: mediapipe not installed.")
    sys.exit(1)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}

# Joint connections to draw skeleton lines
CONNECTIONS = [
    # Torso
    (11, 12), (11, 23), (12, 24), (23, 24),
    # Left arm
    (11, 13), (13, 15),
    # Right arm
    (12, 14), (14, 16),
    # Left leg
    (23, 25), (25, 27),
    # Right leg
    (24, 26), (26, 28),
]

# Joint names for labelling (only the 12 we care about)
JOINT_LABELS = {
    11: "L.SHO",
    12: "R.SHO",
    13: "L.ELB",
    14: "R.ELB",
    15: "L.WRI",
    16: "R.WRI",
    23: "L.HIP",
    24: "R.HIP",
    25: "L.KNE",
    26: "R.KNE",
    27: "L.ANK",
    28: "R.ANK",
}

KEY_INDICES = set(JOINT_LABELS.keys())


def draw_joints(image: np.ndarray, landmarks) -> np.ndarray:
    h, w = image.shape[:2]
    out = image.copy()

    # Draw skeleton lines first (behind dots)
    for a, b in CONNECTIONS:
        lm_a = landmarks[a]
        lm_b = landmarks[b]
        if lm_a.visibility > 0.3 and lm_b.visibility > 0.3:
            x1, y1 = int(lm_a.x * w), int(lm_a.y * h)
            x2, y2 = int(lm_b.x * w), int(lm_b.y * h)
            cv2.line(out, (x1, y1), (x2, y2), (0, 255, 0), 2)

    # Draw joint dots and labels
    for idx in KEY_INDICES:
        lm = landmarks[idx]
        if lm.visibility < 0.3:
            continue
        x, y = int(lm.x * w), int(lm.y * h)

        # Dot
        cv2.circle(out, (x, y), 7, (0, 0, 255), -1)   # red filled
        cv2.circle(out, (x, y), 7, (255, 255, 255), 2) # white outline

        # Label
        label = JOINT_LABELS[idx]
        cv2.putText(out, label, (x + 8, y - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 0), 1, cv2.LINE_AA)

    return out


def main():
    if len(sys.argv) < 2:
        print("Usage: python show_joints.py <image_folder>")
        print("Example: python show_joints.py assets/poses/")
        sys.exit(1)

    folder = sys.argv[1]
    if not os.path.isdir(folder):
        print(f"ERROR: '{folder}' is not a folder.")
        sys.exit(1)

    # Output folder
    out_dir = os.path.join(folder, "debug")
    os.makedirs(out_dir, exist_ok=True)

    images = sorted([
        f for f in os.listdir(folder)
        if os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS
    ])

    if not images:
        print(f"No images found in '{folder}'")
        sys.exit(1)

    print(f"Found {len(images)} image(s). Processing...\n")

    mp_pose = mp.solutions.pose
    detector = mp_pose.Pose(
        static_image_mode=True,
        model_complexity=1,
        min_detection_confidence=0.3,
    )

    for filename in images:
        path = os.path.join(folder, filename)
        image = cv2.imread(path)
        if image is None:
            print(f"  ✗ Could not read: {filename}")
            continue

        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        result = detector.process(rgb)

        if result.pose_landmarks is None:
            print(f"  ✗ No person detected: {filename}")
            continue

        annotated = draw_joints(image, result.pose_landmarks.landmark)

        # Save to debug folder
        out_name = os.path.splitext(filename)[0] + "_joints.jpg"
        out_path = os.path.join(out_dir, out_name)
        cv2.imwrite(out_path, annotated)
        print(f"  ✓ {filename} → debug/{out_name}")

    detector.close()
    print(f"\nDone! Open the 'debug' folder inside '{folder}' to view the images.")


if __name__ == "__main__":
    main()