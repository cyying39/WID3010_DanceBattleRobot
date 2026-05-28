"""
audio/voice_listener_ros.py — ASR adapter for Jupiter Juno2
"""
import queue

try:
    import rospy
    from std_msgs.msg import String
    _ROS_AVAILABLE = True
except ImportError:
    _ROS_AVAILABLE = False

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
        self._queue = queue.Queue()
        self._sub = None

    def start(self):
        if not _ROS_AVAILABLE:
            print("[VoiceListenerROS] rospy not installed — voice disabled.")
            return
        try:
            rospy.init_node("dance_battle_voice_listener", anonymous=True, disable_signals=True)
        except rospy.exceptions.ROSException:
            pass
        self._sub = rospy.Subscriber("/google_sr", String, self._speech_callback, queue_size=10)
        print("[VoiceListenerROS] Subscribed to /google_sr")

    def stop(self):
        if self._sub is not None:
            self._sub.unregister()
            self._sub = None

    def get_command(self):
        try:
            return self._queue.get_nowait()
        except queue.Empty:
            return None

    def _speech_callback(self, msg):
        text = msg.data.lower().strip()
        print(f"[VoiceListenerROS] Heard: '{text}'")
        matched = None
        for alias in sorted(_COMMAND_ALIASES.keys(), key=len, reverse=True):
            if alias in text:
                matched = _COMMAND_ALIASES[alias]
                break
        if matched:
            print(f"[VoiceListenerROS] Command: '{matched}'")
            self._queue.put(matched)
