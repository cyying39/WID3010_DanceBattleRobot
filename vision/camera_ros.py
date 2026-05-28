from __future__ import annotations
import threading
import time
import numpy as np

try:
    import rospy
    from sensor_msgs.msg import Image
    from cv_bridge import CvBridge
    import cv2
    _ROS_AVAILABLE = True
except ImportError:
    _ROS_AVAILABLE = False

class CameraSource:
    def __init__(self, index=0, width=640, height=480, topic="/usb_cam/image_raw"):
        self._topic  = topic
        self._width  = width
        self._height = height
        self._bridge = CvBridge() if _ROS_AVAILABLE else None
        self._frame  = np.zeros((height, width, 3), dtype=np.uint8)
        self._lock   = threading.Lock()
        self._ok     = False
        self._sub    = None

    def open(self):
        if not _ROS_AVAILABLE:
            raise RuntimeError("[CameraROS] rospy not installed.")
        try:
            rospy.init_node("dance_battle_camera", anonymous=True, disable_signals=True)
        except rospy.exceptions.ROSException:
            pass
        self._sub = rospy.Subscriber(self._topic, Image, self._image_callback, queue_size=1, buff_size=10_000_000)
        print(f"[CameraROS] Subscribed to {self._topic}")
        print("[CameraROS] Waiting for first frame...")
        start = time.time()
        while not self._ok:
            if time.time() - start > 10.0:
                raise RuntimeError("[CameraROS] No frames after 10s — is usb_cam_node running?")
            time.sleep(0.1)
        print("[CameraROS] First frame received!")

    def read(self):
        with self._lock:
            return self._ok, self._frame.copy()

    def release(self):
        if self._sub is not None:
            self._sub.unregister()
            self._sub = None

    @property
    def frame_size(self):
        return self._width, self._height

    def _image_callback(self, msg):
        try:
            frame = self._bridge.imgmsg_to_cv2(msg, "bgr8")
            frame = cv2.flip(frame, 1)
            with self._lock:
                self._frame  = frame
                self._width  = frame.shape[1]
                self._height = frame.shape[0]
                self._ok     = True
        except Exception as e:
            print(f"[CameraROS] Frame error: {e}")
