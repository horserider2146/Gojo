"""Hand Tracking Module — extracts hand landmarks via MediaPipe Tasks API."""

import os
from dataclasses import dataclass
import numpy as np
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    HandLandmarker,
    HandLandmarkerOptions,
    RunningMode,
)

# Path to the downloaded .task model file
_MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "hand_landmarker.task")


@dataclass
class HandData:
    landmarks: np.ndarray          # (21, 3) normalised x,y,z
    pixel_landmarks: np.ndarray    # (21, 2) pixel coords
    hand_type: str                 # "Left" or "Right"
    confidence: float


class HandTracker:
    def __init__(self, max_hands=2, min_detection_conf=0.7, min_tracking_conf=0.6):
        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=_MODEL_PATH),
            running_mode=RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=min_detection_conf,
            min_hand_presence_confidence=min_tracking_conf,
            min_tracking_confidence=min_tracking_conf,
        )
        self._landmarker = HandLandmarker.create_from_options(options)
        self._timestamp_ms = 0

    def process(self, frame_bgr) -> list[HandData]:
        """Return list of HandData detected in the frame."""
        h, w, _ = frame_bgr.shape
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        self._timestamp_ms += 33  # ~30fps increments
        result = self._landmarker.detect_for_video(mp_image, self._timestamp_ms)

        hands: list[HandData] = []
        if not result.hand_landmarks:
            return hands

        for i, hand_lm in enumerate(result.hand_landmarks):
            lm = np.array([[p.x, p.y, p.z] for p in hand_lm])
            px = np.array([[int(p.x * w), int(p.y * h)] for p in hand_lm])

            # Handedness info
            label = "Right"
            conf = 0.8
            if result.handedness and i < len(result.handedness):
                cat = result.handedness[i][0]
                label = cat.category_name  # "Left" / "Right"
                conf = cat.score

            hands.append(HandData(lm, px, label, conf))

        return hands

    def release(self):
        self._landmarker.close()
