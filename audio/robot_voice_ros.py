from __future__ import annotations
import random
import threading

try:
    import rospy
    from std_msgs.msg import String, Bool
    _ROS_AVAILABLE = True
except ImportError:
    _ROS_AVAILABLE = False

_COUNTDOWN = {3:"3", 2:"2", 1:"1", 0:["Go!","Dance!","Show me your moves!"]}
_ENCOURAGEMENT = ["Keep going!","Hold it!","Stay there!","Don't move!","Hold the pose!"]
_ROUND_WINNER = {"P1":["Player 1 wins!","P1 takes it!"],"P2":["Player 2 wins!","P2 takes it!"],"TIE":["It's a draw!","It's a tie!"]}
_GAME_OVER_WINNER = {"P1":["Player 1 is the champion!"],"P2":["Player 2 is the champion!"],"TIE":["It's a tie!"]}

class RobotVoice:
    def __init__(self, rate=150, volume=100):
        self._pub = None
        self._speaking = False
        self._judging_frame = 0
        self._lock = threading.Lock()

    def start(self):
        if not _ROS_AVAILABLE:
            return
        try:
            rospy.init_node("dance_battle_voice", anonymous=True, disable_signals=True)
        except rospy.exceptions.ROSException:
            pass
        self._pub = rospy.Publisher("/gtts_input", String, queue_size=5)
        rospy.Subscriber("/gtts_speaking", Bool, self._speaking_callback)
        print("[RobotVoiceROS] Ready — TTS via /gtts_input, status via /gtts_speaking")
        import time
        time.sleep(2.0)  # wait for publisher/subscriber to connect

    def stop(self):
        with self._lock:
            self._speaking = False

    def speak(self, text, interrupt=True):
        if not _ROS_AVAILABLE or self._pub is None or not text:
            return
        self._pub.publish(String(data=text))
        print(f"[RobotVoiceROS] Speaking: '{text}'")

    def say_countdown(self, number):
        val = _COUNTDOWN.get(number, str(number))
        self.speak(random.choice(val) if isinstance(val, list) else val, interrupt=True)

    def say_encouragement(self, frame, interval=90):
        if frame - self._judging_frame >= interval:
            self._judging_frame = frame
            self.speak(random.choice(_ENCOURAGEMENT), interrupt=False)

    def say_round_result(self, winner, p1_pts, p2_pts):
        line = random.choice(_ROUND_WINNER.get(winner, ["Round over!"]))
        self.speak(f"{line} Player 1 scored {p1_pts}. Player 2 scored {p2_pts}.", interrupt=True)

    def say_game_over(self, winner, p1_total, p2_total):
        line = random.choice(_GAME_OVER_WINNER.get(winner, ["Game over!"]))
        self.speak(f"Game over! {line} Player 1: {p1_total}. Player 2: {p2_total}.", interrupt=True)

    def say_idle(self):
        self.speak("Say start game, or press space to begin!", interrupt=False)

    @property
    def is_speaking(self):
        with self._lock:
            return self._speaking

    def _speaking_callback(self, msg):
        with self._lock:
            self._speaking = msg.data
            print(f"[RobotVoiceROS] is_speaking = {msg.data}")
