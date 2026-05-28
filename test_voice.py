"""
test_voice.py — Test win32com SAPI TTS directly
Run: python test_voice.py
"""
import time
import win32com.client

print("Initializing SAPI...")
speaker = win32com.client.Dispatch("SAPI.SpVoice")
speaker.Rate   = 0
speaker.Volume = 100

lines = [
    "3",
    "2",
    "1",
    "Go!",
    "Keep going! Almost there!",
    "Player 2 wins this round! Player 1 scored 57. Player 2 scored 71.",
    "Game over! Player 2 is the champion!",
    "Say start game, or press space to begin!",
]

for line in lines:
    print(f"Speaking: '{line}'")
    speaker.Speak(line, 0)
    time.sleep(0.3)

print("Done!")