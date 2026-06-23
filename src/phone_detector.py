"""
phone_detector.py
------------------
Wraps a YOLO model (Ultralytics) to detect whether a phone is currently
being HELD UP (i.e. likely to be distracting), as opposed to just sitting
on the desk in frame.

Key design decision:
    A pretrained COCO YOLO model already knows the "cell phone" class --
    we don't need to train a custom model just to find phones. Any phone
    detected anywhere in frame counts as "held" (no on-desk-vs-held-up
    distinction); we debounce over config.PHONE_HELD_CONSEC_FRAMES, the
    same way drowsiness.py debounces eye closure, so a single flickered
    detection doesn't immediately flip the state to DISTRACTED.

    YOLO is by far the most expensive step in the per-frame pipeline, and
    a phone's position barely changes between consecutive frames. We only
    run actual inference every config.PHONE_DETECT_EVERY_N_FRAMES frames
    and reuse the last result on the frames in between -- a big FPS win
    for negligible accuracy loss given the debounce window already in
    place.
"""

from dataclasses import dataclass

import torch
from ultralytics import YOLO

import config


@dataclass
class PhoneDetectionResult:
    phone_present: bool        # any phone detected anywhere in frame
    phone_held: bool           # phone_present, debounced over consecutive frames
    confidence: float          # confidence of the best phone detection (0 if none)
    bbox: tuple                # (x1, y1, x2, y2) of best detection, or None


class PhoneDetector:
    def __init__(self, model_path: str = config.PHONE_MODEL_PATH):
        """
        model_path defaults to config.PHONE_MODEL_PATH. Ultralytics will
        auto-download the weights on first run if not already present
        locally.
        """
        self.model = YOLO(model_path)
        # Run on GPU if one is available -- YOLO inference is the single
        # most expensive step per frame, and a discrete GPU handles it many
        # times faster than CPU. Falls back to CPU automatically otherwise.
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"PhoneDetector running on: {self.device}")
        # Cache the class index for "cell phone" so we don't string-compare
        # every single detection on every frame.
        self._phone_class_id = self._find_class_id(config.PHONE_CLASS_NAME)
        self._held_streak = 0
        self._frame_counter = 0
        self._last_result = PhoneDetectionResult(
            phone_present=False, phone_held=False, confidence=0.0, bbox=None
        )

    def _find_class_id(self, class_name: str):
        names = self.model.names  # dict: {id: name}
        for class_id, name in names.items():
            if name == class_name:
                return class_id
        raise ValueError(
            f"Class '{class_name}' not found in model. "
            f"Available classes: {list(names.values())}"
        )

    def detect(self, frame) -> PhoneDetectionResult:
        self._frame_counter += 1
        if self._frame_counter % config.PHONE_DETECT_EVERY_N_FRAMES != 0:
            return self._last_result

        results = self.model.predict(
            frame,
            conf=config.PHONE_CONF_THRESHOLD,
            imgsz=config.PHONE_INFERENCE_IMGSZ,
            classes=[self._phone_class_id],   # only ask YOLO to look for phones
            device=self.device,
            verbose=False,
        )

        boxes = results[0].boxes
        if boxes is None or len(boxes) == 0:
            self._held_streak = 0
            self._last_result = PhoneDetectionResult(
                phone_present=False, phone_held=False, confidence=0.0, bbox=None
            )
            return self._last_result

        # If multiple phones somehow detected, take the highest-confidence one.
        best_idx = boxes.conf.argmax().item()
        best_box = boxes.xyxy[best_idx].tolist()   # [x1, y1, x2, y2]
        best_conf = boxes.conf[best_idx].item()

        self._held_streak += 1
        is_held = self._held_streak >= config.PHONE_HELD_CONSEC_FRAMES

        self._last_result = PhoneDetectionResult(
            phone_present=True,
            phone_held=is_held,
            confidence=best_conf,
            bbox=tuple(best_box),
        )
        return self._last_result
