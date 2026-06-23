"""
state_machine.py
-----------------
This is the fusion layer -- the actual "intelligence" of FocusMirror.

Three raw, independent signals come in every frame:
    - face_present   (bool)   from the face mesh result
    - phone_held      (bool)   from PhoneDetector
    - sleepy           (bool)   from DrowsinessDetector

This module turns those three booleans into ONE clean state:
    AWAY | DISTRACTED | SLEEPY | FOCUSED

Two problems this module solves that a naive if/else wouldn't:

1. PRIORITY CONFLICTS
   What if someone is sleepy AND holding a phone at the same time?
   We need a deliberate priority order, not whichever condition happens
   to be checked first by accident. See _decide_raw_state() for the
   reasoning behind the chosen order.

2. FRAME-TO-FRAME FLICKER
   Detection isn't perfect -- EAR can dip for one bad frame, YOLO can
   miss a phone for a frame, etc. If we display the raw per-frame state,
   the UI will flicker between states constantly and look broken.
   We fix this with majority-vote smoothing over a short rolling window
   (config.STATE_SMOOTHING_WINDOW) -- the displayed state only changes
   when the recent frames actually agree.
"""

from collections import deque, Counter
from dataclasses import dataclass
from enum import Enum
import time

import config


class FocusState(str, Enum):
    FOCUSED = "FOCUSED"
    DISTRACTED = "DISTRACTED"
    SLEEPY = "SLEEPY"
    AWAY = "AWAY"


@dataclass
class FrameSignals:
    """What the rest of the pipeline feeds into the state machine each frame."""
    face_present: bool
    phone_held: bool
    sleepy: bool


@dataclass
class StateUpdate:
    """What the state machine hands back each frame."""
    raw_state: FocusState          # this frame's unsmoothed decision
    smoothed_state: FocusState     # the stable, displayed state
    state_changed: bool             # True only on the frame smoothed_state flips
    phone_pickup_event: bool        # True on the frame a NEW pickup is counted


def _decide_raw_state(signals: FrameSignals) -> FocusState:
    """
    Priority order (highest first) and the reasoning for it:

    1. AWAY        -- if there's no face, none of the other signals are
                       even meaningful (no face = no eyes to check, no
                       point talking about "holding a phone" relative to
                       a face that isn't there). This must be checked first.

    2. DISTRACTED  -- phone-in-hand is checked before sleepiness on purpose.
                       Holding a phone close to the face can distort EAR
                       readings (partial occlusion, looking down tilts the
                       eyelids in the frame) and cause false "sleepy" hits.
                       Treating phone-use as the dominant signal avoids
                       that misclassification, and is also just the more
                       actionable/interesting state to report.

    3. SLEEPY      -- only evaluated once we know there's no phone in hand.

    4. FOCUSED     -- the default when none of the above are true.
    """
    if not signals.face_present:
        return FocusState.AWAY
    if signals.phone_held:
        return FocusState.DISTRACTED
    if signals.sleepy:
        return FocusState.SLEEPY
    return FocusState.FOCUSED


class FocusStateMachine:
    def __init__(self):
        self._history: deque[FocusState] = deque(maxlen=config.STATE_SMOOTHING_WINDOW)
        self._current_smoothed_state = FocusState.AWAY
        self._last_pickup_time: float | None = None

    def update(self, signals: FrameSignals) -> StateUpdate:
        raw_state = _decide_raw_state(signals)
        self._history.append(raw_state)

        # Majority vote across the rolling window. Counter.most_common(1)
        # gives [(state, count)] for the most frequent entry.
        smoothed_state = Counter(self._history).most_common(1)[0][0]

        state_changed = smoothed_state != self._current_smoothed_state
        self._current_smoothed_state = smoothed_state

        pickup_event = False
        if state_changed and smoothed_state == FocusState.DISTRACTED:
            pickup_event = self._register_pickup_if_not_cooldown()

        return StateUpdate(
            raw_state=raw_state,
            smoothed_state=smoothed_state,
            state_changed=state_changed,
            phone_pickup_event=pickup_event,
        )

    def _register_pickup_if_not_cooldown(self) -> bool:
        """
        Counts a 'pickup' only if enough time has passed since the last one.
        Without this, flicker right at the FOCUSED/DISTRACTED boundary
        during one continuous phone session could register as several
        separate pickups instead of one.
        """
        now = time.monotonic()
        if (
            self._last_pickup_time is None
            or (now - self._last_pickup_time) >= config.PHONE_PICKUP_COOLDOWN_SECONDS
        ):
            self._last_pickup_time = now
            return True
        return False

    @property
    def current_state(self) -> FocusState:
        return self._current_smoothed_state
