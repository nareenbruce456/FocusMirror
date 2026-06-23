"""
drowsiness.py
-------------
Detects sleepiness using two well-established, lightweight signals computed
from MediaPipe Face Mesh landmarks:

    1. EAR (Eye Aspect Ratio)  -> detects sustained eye closure
    2. MAR (Mouth Aspect Ratio) -> detects yawning

Both are pure geometry calculations on facial landmark points -- no extra
model needed beyond MediaPipe's face mesh, which also gives us "is a face
even present" for free (used by the presence/away detector).

Reference landmark indices below follow MediaPipe's 468-point face mesh.
"""

from dataclasses import dataclass
from collections import deque
import math

import config


# Landmark indices for the eyes and mouth (MediaPipe Face Mesh topology).
# These specific 6-point sets are the standard points used in EAR research
# (adapted from the original Soukupová & Čech eye-blink paper, mapped onto
# MediaPipe's landmark scheme).
LEFT_EYE = [362, 385, 387, 263, 373, 380]
RIGHT_EYE = [33, 160, 158, 133, 153, 144]
MOUTH = [78, 81, 13, 311, 308, 402, 14, 178]  # outer+inner lip points for MAR


@dataclass
class DrowsinessResult:
    ear: float
    mar: float
    eyes_closed: bool          # True if EAR currently below threshold
    yawning: bool              # True if MAR currently above threshold
    sleepy: bool                # True only after sustained frames (debounced)


def _euclidean(p1, p2) -> float:
    return math.hypot(p1.x - p2.x, p1.y - p2.y)


def _eye_aspect_ratio(landmarks, eye_indices) -> float:
    """
    EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)

    p1..p6 are the 6 eye landmarks in order: [left_corner, top1, top2,
    right_corner, bottom2, bottom1]. Vertical distances shrink a lot when
    the eye closes; the horizontal distance stays roughly constant.
    """
    pts = [landmarks[i] for i in eye_indices]
    vertical_1 = _euclidean(pts[1], pts[5])
    vertical_2 = _euclidean(pts[2], pts[4])
    horizontal = _euclidean(pts[0], pts[3])
    if horizontal == 0:
        return 0.0
    return (vertical_1 + vertical_2) / (2.0 * horizontal)


def _mouth_aspect_ratio(landmarks, mouth_indices) -> float:
    """
    Same idea as EAR but for the mouth: vertical opening over horizontal
    width. Yawning causes a large vertical opening relative to width.
    """
    pts = [landmarks[i] for i in mouth_indices]
    vertical = _euclidean(pts[2], pts[6])      # top inner lip to bottom inner lip
    horizontal = _euclidean(pts[0], pts[4])    # mouth corner to mouth corner
    if horizontal == 0:
        return 0.0
    return vertical / horizontal


class DrowsinessDetector:
    """
    Stateful detector -- tracks consecutive-frame counters so a single
    blink (a few frames) doesn't get misread as drowsiness.

    Usage:
        detector = DrowsinessDetector()
        result = detector.update(face_landmarks)   # call once per frame
    """

    def __init__(self):
        self._ear_closed_streak = 0
        self._mar_open_streak = 0

    def reset(self):
        """Call this when the face disappears (AWAY), so streaks don't
        carry over incorrectly when the person returns."""
        self._ear_closed_streak = 0
        self._mar_open_streak = 0

    def update(self, face_landmarks) -> DrowsinessResult:
        """
        face_landmarks: MediaPipe's normalized landmark list for one face
                         (the `.landmark` attribute of a face_mesh result).
        """
        left_ear = _eye_aspect_ratio(face_landmarks, LEFT_EYE)
        right_ear = _eye_aspect_ratio(face_landmarks, RIGHT_EYE)
        ear = (left_ear + right_ear) / 2.0

        mar = _mouth_aspect_ratio(face_landmarks, MOUTH)

        eyes_closed_now = ear < config.EAR_THRESHOLD
        yawning_now = mar > config.MAR_THRESHOLD

        self._ear_closed_streak = self._ear_closed_streak + 1 if eyes_closed_now else 0
        self._mar_open_streak = self._mar_open_streak + 1 if yawning_now else 0

        sustained_eye_closure = self._ear_closed_streak >= config.EAR_CONSEC_FRAMES
        sustained_yawn = self._mar_open_streak >= config.MAR_CONSEC_FRAMES

        return DrowsinessResult(
            ear=ear,
            mar=mar,
            eyes_closed=eyes_closed_now,
            yawning=yawning_now,
            sleepy=sustained_eye_closure or sustained_yawn,
        )
