"""
overlay.py
----------
All drawing/rendering logic lives here, separate from main.py's control
flow. This keeps main.py readable as "the pipeline" while this file
handles "how it looks on screen."
"""

import cv2

import config
from state_machine import FocusState


def draw_overlay(frame, state: FocusState, phone_result, ear: float, mar: float, session_summary, fps: float = 0.0):
    """Draws the phone bounding box (if any), the state badge, and a small
    live stats panel onto the frame. Returns the modified frame."""

    if phone_result.phone_present:
        _draw_phone_box(frame, phone_result)

    _draw_state_badge(frame, state)
    _draw_stats_panel(frame, ear, mar, session_summary, fps)

    return frame


def _draw_phone_box(frame, phone_result):
    x1, y1, x2, y2 = map(int, phone_result.bbox)
    # Orange once debounced as "held" (about to trigger DISTRACTED), dim
    # while still within the debounce window.
    color = (0, 140, 255) if phone_result.phone_held else (120, 120, 120)
    label = f"phone {phone_result.confidence:.2f}"

    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
    cv2.putText(frame, label, (x1, max(y1 - 8, 0)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)


def _draw_state_badge(frame, state: FocusState):
    color = config.STATE_COLORS[state.value]
    text = state.value

    # Solid background rectangle behind the text so it's readable against
    # any background the webcam happens to be pointed at.
    (text_w, text_h), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 1.0, 2)
    padding = 10
    cv2.rectangle(frame, (10, 10), (10 + text_w + padding * 2, 10 + text_h + padding * 2), color, -1)
    cv2.putText(frame, text, (10 + padding, 10 + text_h + padding - 2),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)


def _draw_stats_panel(frame, ear: float, mar: float, session_summary, fps: float = 0.0):
    h, w = frame.shape[:2]
    lines = [
        f"FPS: {fps:.1f}",
        f"EAR: {ear:.2f}  MAR: {mar:.2f}",
        f"Pickups: {session_summary.phone_pickups}",
        f"Best streak: {session_summary.longest_focus_streak_seconds:.0f}s",
        f"Session: {session_summary.total_seconds:.0f}s",
    ]

    y_start = h - (len(lines) * 22) - 10
    for i, line in enumerate(lines):
        y = y_start + i * 22
        cv2.putText(frame, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
