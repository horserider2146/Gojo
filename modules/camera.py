"""Input Module — captures and normalizes webcam frames."""

import cv2


class Camera:
    def __init__(self, device_id=0, width=1280, height=720):
        self.cap = cv2.VideoCapture(device_id)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.width = width
        self.height = height

    def read(self):
        """Return a mirrored, normalized frame (BGR) or None on failure."""
        ok, frame = self.cap.read()
        if not ok:
            return None
        frame = cv2.flip(frame, 1)  # mirror for natural movement
        return frame

    def release(self):
        self.cap.release()
