"""
main.py
-------
Entry point. Wires together:

    webcam --> MediaPipe Face Mesh (face presence + EAR/MAR landmarks)
           --> YOLO phone detector
           --> FocusStateMachine (fuses signals, smooths flicker)
           --> SessionLogger (tracks durations / pickups / streaks)
           --> OpenCV overlay window (shows boxes + current state + HUD)

Run with:
    python main.py

Controls:
    q  -> quit and print/save session summary
"""

import time
from collections import deque

import cv2
import mediapipe as mp

import config
from drowsiness import DrowsinessDetector
from phone_detector import PhoneDetector
from state_machine import FocusStateMachine, FrameSignals
from session_logger import SessionLogger
from overlay import draw_overlay


def main():
    cap = cv2.VideoCapture(config.CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

    if not cap.isOpened():
        raise RuntimeError(
            "Could not open webcam. Check config.CAMERA_INDEX, or that no "
            "other application is currently using the camera."
        )

    face_mesh = mp.solutions.face_mesh.FaceMesh(
        max_num_faces=1,
        refine_landmarks=True,     # gives more precise eye/iris landmarks
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    drowsiness_detector = DrowsinessDetector()
    phone_detector = PhoneDetector()
    state_machine = FocusStateMachine()
    session_logger = SessionLogger()

    print("FocusMirror running. Press 'q' in the video window to stop.")

    frame_times = deque(maxlen=30)  # rolling window for a smoothed FPS readout

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("Warning: failed to read frame from camera, stopping.")
                break

            frame_times.append(time.monotonic())
            fps = (len(frame_times) - 1) / (frame_times[-1] - frame_times[0]) if len(frame_times) > 1 else 0.0

            frame = cv2.flip(frame, 1)  # mirror so it feels natural, like a mirror

            face_present, ear, mar, sleepy = _process_face(frame, face_mesh, drowsiness_detector)
            phone_result = phone_detector.detect(frame)

            signals = FrameSignals(
                face_present=face_present,
                phone_held=phone_result.phone_held,
                sleepy=sleepy,
            )
            update = state_machine.update(signals)
            session_logger.tick(update.smoothed_state, update.phone_pickup_event)

            frame = draw_overlay(
                frame=frame,
                state=update.smoothed_state,
                phone_result=phone_result,
                ear=ear,
                mar=mar,
                session_summary=session_logger.summary(),
                fps=fps,
            )

            cv2.imshow("FocusMirror", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()
        face_mesh.close()
        _print_and_save_summary(session_logger)


def _process_face(frame, face_mesh, drowsiness_detector):
    """
    Runs MediaPipe Face Mesh and, if a face is found, runs the drowsiness
    detector on its landmarks. Returns the values main() needs for both
    the state machine and the on-screen HUD.
    """
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(rgb_frame)

    if not results.multi_face_landmarks:
        drowsiness_detector.reset()
        return False, 0.0, 0.0, False

    landmarks = results.multi_face_landmarks[0].landmark
    result = drowsiness_detector.update(landmarks)
    return True, result.ear, result.mar, result.sleepy


def _print_and_save_summary(session_logger: SessionLogger):
    summary = session_logger.summary()
    path = session_logger.export_csv()

    print("\n--- Session Summary ---")
    print(f"Total time: {summary.total_seconds:.0f}s")
    for state, seconds in summary.seconds_per_state.items():
        print(f"  {state.value:<12} {seconds:6.1f}s")
    print(f"Phone pickups: {summary.phone_pickups}")
    print(f"Longest focus streak: {summary.longest_focus_streak_seconds:.0f}s")
    print(f"Timeline saved to: {path}")


if __name__ == "__main__":
    main()
