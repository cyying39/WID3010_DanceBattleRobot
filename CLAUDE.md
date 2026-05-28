# DanceBattleRobot — Claude Code Instructions

## Project Overview
Two-player dance pose battle game using laptop webcam + MediaPipe pose detection.
Players stand left/right of camera and copy target poses shown on screen.

## Git / GitHub Workflow (MANDATORY)
- Commit after every meaningful change with a clean, descriptive commit message
- Push to GitHub after every commit — work must never be lost locally only
- Commit messages: imperative mood, lowercase, specific (e.g. `add pose scoring algorithm`)
- Never leave working changes uncommitted at end of session

## Tech Stack
- Python 3.12, venv at `venv/`
- MediaPipe (`mp.solutions.pose`) — pose detection
- PyGame — game UI
- OpenCV — camera capture
- SpeechRecognition + PyAudio — voice commands (Google Speech API)
- NumPy — angle math, tone generation

## Running the Project
```bat
venv\Scripts\activate
python main.py
```

## Key Controls
- SPACE = start game
- N = next round
- ESC = stop / quit
- Voice: "start game", "next", "stop"

## Architecture Notes
- Two-player detection: frame split vertically, one MediaPipe Pose instance per half
- Use `world_landmarks` (not `pose_landmarks`) for all angle math — scale-invariant
- Voice listener runs in daemon thread; communicates via `queue.Queue` to main loop
- All PyGame rendering happens on main thread only

## Future Migration
- Voice module (`audio/voice_listener.py`) is designed to be swapped for robot built-in ASR
- Camera module (`vision/camera.py`) will be replaced with robot camera feed
