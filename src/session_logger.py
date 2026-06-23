"""
session_logger.py
------------------
Tracks how long each FocusState has been held during a session, counts
phone pickups, finds the longest focus streak, and can dump a timeline
of (timestamp, state) events to a CSV for later analysis or charting.

Kept deliberately separate from state_machine.py: the state machine's job
is "what's the state right now," this module's job is "what happened
across the whole session." Mixing the two would make state_machine.py
harder to test in isolation.
"""

from dataclasses import dataclass, field
from datetime import datetime
import csv
import os
import time

import config
from state_machine import FocusState


@dataclass
class SessionSummary:
    total_seconds: float
    seconds_per_state: dict
    phone_pickups: int
    longest_focus_streak_seconds: float
    total_break_seconds: float
    break_count: int


class SessionLogger:
    def __init__(self):
        self._session_start = time.monotonic()
        self._last_tick_time = self._session_start
        self._seconds_per_state = {state: 0.0 for state in FocusState}

        self._phone_pickups = 0

        self._current_focus_streak_start: float | None = None
        self._longest_focus_streak = 0.0

        self._total_break_seconds = 0.0
        self._break_count = 0
        self._break_start_time: float | None = None

        # (elapsed_seconds_since_start, state) tuples for the timeline export.
        self._events: list[tuple[float, str]] = []
        self._last_logged_state: FocusState | None = None

    def tick(self, smoothed_state: FocusState, pickup_event: bool):
        """Call once per frame (or once per processed frame if you're
        throttling frame rate) with the current smoothed state."""
        now = time.monotonic()
        elapsed_since_last = now - self._last_tick_time
        self._last_tick_time = now

        self._seconds_per_state[smoothed_state] += elapsed_since_last

        if pickup_event:
            self._phone_pickups += 1

        self._update_focus_streak(smoothed_state, now)
        self._maybe_log_event(smoothed_state, now)

    def _update_focus_streak(self, smoothed_state: FocusState, now: float):
        if smoothed_state == FocusState.FOCUSED:
            if self._current_focus_streak_start is None:
                self._current_focus_streak_start = now
            current_streak = now - self._current_focus_streak_start
            self._longest_focus_streak = max(self._longest_focus_streak, current_streak)
        else:
            self._current_focus_streak_start = None

    def _maybe_log_event(self, smoothed_state: FocusState, now: float):
        # Only record a new row when the state actually changes -- this
        # keeps the CSV small (state transitions) instead of one row per
        # frame, while still being enough to reconstruct a full timeline
        # (each row implicitly lasts until the next row's timestamp).
        if smoothed_state != self._last_logged_state:
            elapsed = now - self._session_start
            self._events.append((elapsed, smoothed_state.value))
            self._last_logged_state = smoothed_state

    @property
    def is_on_break(self) -> bool:
        return self._break_start_time is not None

    def start_break(self):
        """Call when the user starts a break. Don't call tick() again
        until end_break() -- the gap is excluded from time-in-state
        entirely, rather than being attributed to whatever state was
        active right before the break."""
        if self.is_on_break:
            return
        self._break_start_time = time.monotonic()
        self._break_count += 1

    def end_break(self):
        """Call when a break finishes (timer elapsed, or skipped early).
        Banks the elapsed break time and resets the tick clock so the
        break gap isn't counted as time-in-state on the next tick()."""
        if not self.is_on_break:
            return
        now = time.monotonic()
        self._total_break_seconds += now - self._break_start_time
        self._break_start_time = None
        self._last_tick_time = now

    def summary(self) -> SessionSummary:
        total = time.monotonic() - self._session_start
        return SessionSummary(
            total_seconds=total,
            seconds_per_state=dict(self._seconds_per_state),
            phone_pickups=self._phone_pickups,
            longest_focus_streak_seconds=self._longest_focus_streak,
            total_break_seconds=self._total_break_seconds,
            break_count=self._break_count,
        )

    def export_csv(self, directory: str = config.LOG_DIR) -> str:
        """Writes the session's state-transition timeline to a CSV and
        returns the file path. Filename is timestamped so repeated runs
        don't overwrite each other."""
        os.makedirs(directory, exist_ok=True)
        filename = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        path = os.path.join(directory, filename)

        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["elapsed_seconds", "state"])
            writer.writerows(self._events)

        return path
