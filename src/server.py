"""
server.py
---------
Exposes the existing FocusMirror pipeline (face mesh -> drowsiness ->
phone detector -> state machine -> session logger) to a browser frontend
over a WebSocket, instead of an OpenCV window.

The browser captures webcam frames, sends each one as a base64 JPEG, and
this server runs exactly the same per-frame logic as main.py and sends
back a JSON result to render. One WebSocket connection = one session,
matching main.py's "one run = one session" model.

Run with:
    python server.py
"""

import base64
import json

import cv2
import numpy as np
import mediapipe as mp
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from drowsiness import DrowsinessDetector
from phone_detector import PhoneDetector
from state_machine import FocusStateMachine, FrameSignals
from session_logger import SessionLogger

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class FocusMirrorSession:
    """Bundles one browser session's detectors/state -- the WebSocket
    equivalent of main.py's local variables, scoped per connection."""

    def __init__(self):
        self.face_mesh = mp.solutions.face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self.drowsiness_detector = DrowsinessDetector()
        self.phone_detector = PhoneDetector()
        self.state_machine = FocusStateMachine()
        self.session_logger = SessionLogger()

    def process_frame(self, frame) -> dict:
        face_present, ear, mar, sleepy = self._process_face(frame)
        phone_result = self.phone_detector.detect(frame)

        signals = FrameSignals(
            face_present=face_present,
            phone_held=phone_result.phone_held,
            sleepy=sleepy,
        )
        update = self.state_machine.update(signals)
        self.session_logger.tick(update.smoothed_state, update.phone_pickup_event)

        h, w = frame.shape[:2]
        return {
            "type": "result",
            "state": update.smoothed_state.value,
            "ear": ear,
            "mar": mar,
            "phone": {
                "present": phone_result.phone_present,
                "held": phone_result.phone_held,
                "confidence": phone_result.confidence,
                "bbox": list(phone_result.bbox) if phone_result.bbox else None,
            },
            "session": _session_payload(self.session_logger),
            "frame_width": w,
            "frame_height": h,
        }

    def _process_face(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)

        if not results.multi_face_landmarks:
            self.drowsiness_detector.reset()
            return False, 0.0, 0.0, False

        landmarks = results.multi_face_landmarks[0].landmark
        result = self.drowsiness_detector.update(landmarks)
        return True, result.ear, result.mar, result.sleepy

    def end(self) -> dict:
        # If the session ends while a break is still running (user hit
        # Stop instead of resuming), bank the partial break time rather
        # than losing it or leaving it open forever.
        if self.session_logger.is_on_break:
            self.session_logger.end_break()
        csv_path = self.session_logger.export_csv()
        self.face_mesh.close()
        return {
            "type": "summary",
            "session": _session_payload(self.session_logger),
            "csv_path": csv_path,
        }


def _session_payload(session_logger: SessionLogger) -> dict:
    summary = session_logger.summary()
    return {
        "total_seconds": summary.total_seconds,
        "seconds_per_state": {s.value: v for s, v in summary.seconds_per_state.items()},
        "phone_pickups": summary.phone_pickups,
        "longest_focus_streak_seconds": summary.longest_focus_streak_seconds,
        "total_break_seconds": summary.total_break_seconds,
        "break_count": summary.break_count,
    }


def _decode_jpeg_base64(data_url: str):
    # Browser sends a data URL ("data:image/jpeg;base64,...") or raw base64.
    if "," in data_url:
        data_url = data_url.split(",", 1)[1]
    raw = base64.b64decode(data_url)
    np_arr = np.frombuffer(raw, dtype=np.uint8)
    return cv2.imdecode(np_arr, cv2.IMREAD_COLOR)


@app.websocket("/ws/session")
async def session_endpoint(websocket: WebSocket):
    await websocket.accept()
    session = FocusMirrorSession()
    print("FocusMirror session started.")

    try:
        while True:
            text = await websocket.receive_text()
            payload = json.loads(text)

            if payload.get("type") == "frame":
                frame = _decode_jpeg_base64(payload["data"])
                if frame is None:
                    continue
                result = session.process_frame(frame)
                await websocket.send_json(result)

            elif payload.get("type") == "start_break":
                # The browser stops sending frames for the duration of the
                # break and runs the countdown locally; this just marks
                # where the gap starts so it can be excluded from
                # time-in-state and tallied separately.
                session.session_logger.start_break()

            elif payload.get("type") == "end_break":
                session.session_logger.end_break()

            elif payload.get("type") == "end":
                summary = session.end()
                await websocket.send_json(summary)
                break

    except WebSocketDisconnect:
        session.face_mesh.close()
        print("FocusMirror session disconnected.")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
