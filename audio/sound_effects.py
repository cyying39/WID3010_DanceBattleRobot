import numpy as np
import pygame


class SoundEffects:
    """Generates tones programmatically — no .wav files needed."""

    _SAMPLE_RATE = 44100

    def __init__(self):
        self._initialized = False

    def _ensure_init(self) -> None:
        if not self._initialized:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=self._SAMPLE_RATE, size=-16, channels=1, buffer=512)
            self._initialized = True

    def play_countdown_beep(self) -> None:
        self._play_tone(440, 0.18)

    def play_go(self) -> None:
        self._play_tone(880, 0.28)

    def play_round_end(self) -> None:
        self._ensure_init()
        t1 = self._make_tone(660, 0.15)
        t2 = self._make_tone(440, 0.22)
        t1.play()
        pygame.time.delay(160)
        t2.play()

    def play_winner(self) -> None:
        self._ensure_init()
        for freq, delay in [(523, 120), (659, 120), (784, 200)]:
            self._make_tone(freq, 0.18).play()
            pygame.time.delay(delay)

    def _play_tone(self, freq: float, duration: float) -> None:
        self._ensure_init()
        self._make_tone(freq, duration).play()

    def _make_tone(self, freq: float, duration: float, volume: float = 0.45):
        self._ensure_init()
        n = int(self._SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, endpoint=False)
        wave = np.sin(2 * np.pi * freq * t)
        fade = np.linspace(1.0, 0.0, n)
        mono = (wave * fade * volume * 32767).astype(np.int16)
        # Duplicate to stereo if the mixer was initialised in stereo mode
        mixer_info = pygame.mixer.get_init()
        channels = mixer_info[2] if mixer_info else 2
        if channels == 2:
            stereo = np.column_stack([mono, mono])
            return pygame.sndarray.make_sound(stereo)
        return pygame.sndarray.make_sound(mono)
