import queue
import threading

try:
    import speech_recognition as sr
    _SR_AVAILABLE = True
except ImportError:
    _SR_AVAILABLE = False


# All recognised commands and their aliases
_COMMAND_ALIASES = {
    "start game": "start game",
    "start":      "start game",
    "next":       "next",
    "skip":       "next",
    "stop":       "stop",
    "quit":       "stop",
    "exit":       "stop",
    "pause":      "pause",
    "resume":     "resume",
    "continue":   "resume",
    "restart":    "restart",
    "help":       "help",
}


class VoiceListener:
    def __init__(self):
        self._queue: queue.Queue[str] = queue.Queue()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if not _SR_AVAILABLE:
            print("[VoiceListener] speech_recognition not installed — voice disabled.")
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()
        cmds = " | ".join(sorted(set(_COMMAND_ALIASES.keys())))
        print(f"[VoiceListener] Started — listening for: {cmds}")

    def stop(self) -> None:
        self._stop_event.set()

    def get_command(self) -> "str | None":
        try:
            return self._queue.get_nowait()
        except queue.Empty:
            return None

    def _listen_loop(self) -> None:
        recognizer = sr.Recognizer()
        recognizer.energy_threshold = 300
        recognizer.dynamic_energy_threshold = True

        try:
            mic = sr.Microphone()
        except Exception as e:
            print(f"[VoiceListener] Microphone unavailable: {e}")
            return

        with mic as source:
            recognizer.adjust_for_ambient_noise(source, duration=1.0)

        while not self._stop_event.is_set():
            try:
                with mic as source:
                    audio = recognizer.listen(source, timeout=3, phrase_time_limit=4)
                text = recognizer.recognize_google(audio).lower().strip()
                print(f"[VoiceListener] Heard: '{text}'")

                # Match longest alias first to avoid "start" matching "start game"
                matched = None
                for alias in sorted(_COMMAND_ALIASES.keys(), key=len, reverse=True):
                    if alias in text:
                        matched = _COMMAND_ALIASES[alias]
                        break

                if matched:
                    print(f"[VoiceListener] Command: '{matched}'")
                    self._queue.put(matched)

            except sr.WaitTimeoutError:
                pass
            except sr.UnknownValueError:
                pass
            except sr.RequestError as e:
                print(f"[VoiceListener] API error: {e}")
            except Exception as e:
                print(f"[VoiceListener] Unexpected error: {e}")