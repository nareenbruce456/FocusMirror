# FocusMirror

A webcam app that watches you while you study and classifies your current
state into one of four buckets: **FOCUSED**, **DISTRACTED** (phone in
hand), **SLEEPY**, or **AWAY**. Built around the idea that a study
session's value isn't just "person detected" — it's the relationship
between presence, attention, and alertness over time.

## How it works (pipeline overview)

```
Webcam frame
    │
    ├──> MediaPipe Face Mesh ──> face present? ──> EAR / MAR ──> sleepy?
    │
    ├──> YOLOv8 (phone class only) ──> phone in upper "held" zone? ──> phone_held?
    │
    ▼
FocusStateMachine (state_machine.py)
    - decides raw state by priority: AWAY > DISTRACTED > SLEEPY > FOCUSED
    - smooths over a rolling window of frames (avoids flicker)
    ▼
SessionLogger (session_logger.py)
    - accumulates time-in-state, phone pickups, longest focus streak
    - exports a timeline CSV at the end of the session
    ▼
overlay.py draws it all onto the frame ──> shown in an OpenCV window
```

## Why these specific design choices

- **No custom-trained model needed.** Pretrained YOLOv8 already knows
  "cell phone" — the interesting logic is in *deciding when a detected
  phone counts as distracting* (held up near the face) vs. *not*
  (resting on the desk), done via a simple frame-position heuristic.
  See `config.PHONE_HELD_ZONE_Y_RATIO`.

- **EAR/MAR over a custom drowsiness model.** Eye Aspect Ratio and Mouth
  Aspect Ratio are well-established, lightweight geometric signals
  computed directly from MediaPipe's face landmarks — no extra model,
  no training data needed, and fast enough to run every frame on CPU.

- **Priority order in the state machine matters.** Phone-in-hand is
  checked *before* sleepiness, because holding a phone near the face can
  distort the eye landmarks (tilted head, partial occlusion) and trigger
  false "sleepy" readings. See the docstring in `state_machine.py` for
  the full reasoning.

- **Majority-vote smoothing**, not raw per-frame state, drives what's
  displayed. A single bad frame (missed detection, motion blur) shouldn't
  flip the whole UI — `config.STATE_SMOOTHING_WINDOW` controls how many
  recent frames get polled before the displayed state actually changes.

## Setup

```bash
pip install -r requirements.txt
```

YOLOv8's nano weights (`yolov8n.pt`) will auto-download on first run.

## Calibrate (recommended before first real session)

Eye shape, glasses, and lighting all shift where "open" vs "closed" sits
on the EAR scale. Run the calibration helper first:

```bash
cd src
python calibrate.py
```

Follow the on-screen prompt (eyes open ~5s, then closed ~3s), then update
`EAR_THRESHOLD` in `config.py` based on the printed suggestion.

## Run

```bash
cd src
python main.py
```

Press `q` in the video window to stop. A summary prints to the console
and a timeline CSV is saved to `logs/`.

## Project structure

```
focusmirror/
├── requirements.txt
├── logs/                  # session timeline CSVs land here
├── models/                # (optional) place custom-trained weights here
└── src/
    ├── config.py           # every tunable threshold, all in one place
    ├── drowsiness.py        # EAR/MAR calculation + debounced sleepy detection
    ├── phone_detector.py     # YOLO wrapper + held-vs-resting zone logic
    ├── state_machine.py      # the fusion layer — signals in, one state out
    ├── session_logger.py      # tracks durations, pickups, streaks, CSV export
    ├── overlay.py              # all on-screen drawing/HUD code
    ├── calibrate.py             # standalone EAR calibration helper
    └── main.py                  # wires everything together, the entry point
```

## Tuning quick-reference (all in `config.py`)

| Constant | What it controls |
|---|---|
| `EAR_THRESHOLD` | How closed eyes need to be to count as "closing" |
| `EAR_CONSEC_FRAMES` | How long that closure must persist to count as sleepy (filters out blinks) |
| `PHONE_HELD_ZONE_Y_RATIO` | How high in the frame a phone must be to count as "held" vs "resting" |
| `PHONE_CONF_THRESHOLD` | YOLO confidence cutoff for counting a phone detection |
| `AWAY_SECONDS_THRESHOLD` | How long with no face before state becomes AWAY |
| `STATE_SMOOTHING_WINDOW` | How many recent frames are polled before the displayed state changes |
| `PHONE_PICKUP_COOLDOWN_SECONDS` | Minimum gap between counting two separate phone "pickups" |

## Stretch ideas (not implemented, but natural next steps)

- Swap the frame-position phone heuristic for actual hand-detection
  overlap (MediaPipe Hands) for more robustness.
- Add a sound/notification trigger when DISTRACTED or SLEEPY persists
  past a configurable duration.
- Plot the exported CSV timeline as an actual chart (matplotlib/Streamlit)
  instead of leaving it as raw data.
- Daily/weekly aggregate stats across multiple session CSVs.
