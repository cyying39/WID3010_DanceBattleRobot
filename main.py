from game.game_controller import GameController
from audio.voice_listener_ros import VoiceListener
import numpy as np
import cv2
import mediapipe as mp


def _warmup_mediapipe():
    """Pre-load the MediaPipe model so voice commands work instantly."""
    print("[Warmup] Loading MediaPipe model...")
    blank = np.zeros((480, 640, 3), dtype=np.uint8)
    detector = mp.solutions.pose.Pose(static_image_mode=False, model_complexity=1)
    detector.process(cv2.cvtColor(blank, cv2.COLOR_BGR2RGB))
    detector.close()
    print("[Warmup] Ready!")


def main() -> None:
    _warmup_mediapipe()

    controller = GameController()
    controller.initialize()

    voice = VoiceListener()
    voice.start()
    controller.set_voice_listener(voice)

    try:
        running = True
        while running:
            running = controller.update()
    finally:
        controller.cleanup()


if __name__ == "__main__":
    main()
