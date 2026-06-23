"""
config.py
---------
Central place for every tunable constant in FocusMirror.

Why this file exists:
    Vision thresholds (EAR sensitivity, phone-zone height, timing windows)
    almost always need tuning per-person, per-webcam, per-lighting.
    Instead of hunting through multiple files to tweak a number, everything
    sits here. Change a value, rerun, see the effect immediately.
"""

# ---------------------------------------------------------------------------
# CAMERA
# ---------------------------------------------------------------------------
CAMERA_INDEX = 0          # 0 = default webcam. Try 1 if you have multiple cams.
FRAME_WIDTH = 960
FRAME_HEIGHT = 540

# ---------------------------------------------------------------------------
# DROWSINESS (Eye Aspect Ratio)
# ---------------------------------------------------------------------------
# EAR = (vertical eye openness) / (horizontal eye width)
# Open eyes  -> EAR roughly 0.25 - 0.35 (varies per person)
# Closed eyes -> EAR drops sharply, usually below 0.20
#
# Start with this default and tune using the calibration script
# (see calibrate.py) -- different eye shapes / camera angles shift this.
EAR_THRESHOLD = 0.30  # calibrated with glasses on: closed ~0.20, open ~0.45

# How many consecutive frames EAR must stay below threshold before we
# call it "sleepy" rather than a single blink (a normal blink is ~2-4 frames
# at 30fps, so this needs to be clearly longer than a blink).
EAR_CONSEC_FRAMES = 20          # roughly ~0.6-1s of sustained closure at 25-30fps

# Yawning as a secondary sleepy signal (Mouth Aspect Ratio)
MAR_THRESHOLD = 0.6
MAR_CONSEC_FRAMES = 15

# ---------------------------------------------------------------------------
# PHONE DETECTION
# ---------------------------------------------------------------------------
PHONE_CLASS_NAME = "cell phone"   # default COCO class name in pretrained YOLO
PHONE_CONF_THRESHOLD = 0.15       # YOLO confidence cutoff for counting a detection
# Lowered from 0.45 -- partially-occluded/cropped phones (half out of frame)
# get lower-confidence boxes from YOLO and were being filtered out entirely.

# yolov8n (nano) trades accuracy for speed -- it's the variant most likely
# to miss partially-occluded/cropped phones. yolov8s (small) is still fast
# enough for one class in real time on CPU, but sees more detail.
PHONE_MODEL_PATH = "yolov8s.pt"

# Default YOLO inference resolution (640) downscales our 960x540 frame,
# shrinking small/partial objects further. Running inference at a higher
# resolution preserves more detail for the model to work with.
PHONE_INFERENCE_IMGSZ = 960

# YOLO is the most expensive step per frame (more so now on yolov8s at
# imgsz=960). Phone position barely changes frame-to-frame, and we already
# require PHONE_HELD_CONSEC_FRAMES of sustained detection before triggering
# DISTRACTED, so running YOLO on every Nth frame (and reusing the last
# result in between) costs little accuracy for a large FPS win.
PHONE_DETECT_EVERY_N_FRAMES = 2

# Any detected phone counts as DISTRACTED -- no on-desk-vs-held-up
# distinction. Require it detected for this many consecutive frames before
# triggering, so a single flickered detection doesn't immediately flip the
# state. ~0.6s at a typical 25fps.
PHONE_HELD_CONSEC_FRAMES = 15

# ---------------------------------------------------------------------------
# PRESENCE / AWAY
# ---------------------------------------------------------------------------
AWAY_SECONDS_THRESHOLD = 5.0      # no face detected for this long -> AWAY

# ---------------------------------------------------------------------------
# STATE SMOOTHING
# ---------------------------------------------------------------------------
# Raw per-frame state can flicker (one bad frame = false trigger).
# We take a majority vote over a short rolling window before committing
# to a displayed state change. This trades a small amount of latency
# for a much more stable, demo-ready output.
STATE_SMOOTHING_WINDOW = 15       # frames considered for majority vote

# ---------------------------------------------------------------------------
# SESSION LOGGING
# ---------------------------------------------------------------------------
LOG_DIR = "logs"
PHONE_PICKUP_COOLDOWN_SECONDS = 3.0
# ^ Minimum gap between counting two separate "pickups." Prevents one
#   continuous phone-hold from being counted as 10 pickups due to flicker
#   at the FOCUSED/DISTRACTED boundary.

# ---------------------------------------------------------------------------
# DISPLAY
# ---------------------------------------------------------------------------
STATE_COLORS = {
    "FOCUSED":    (0, 200, 0),     # green   (BGR for OpenCV)
    "DISTRACTED": (0, 140, 255),   # orange
    "SLEEPY":     (0, 0, 255),     # red
    "AWAY":       (140, 140, 140), # gray
}
