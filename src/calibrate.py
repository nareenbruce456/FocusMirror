"""
calibrate.py
------------
A small standalone script to help you find the right EAR_THRESHOLD for
YOUR eyes and YOUR webcam before running the full app. Eye shape, glasses,
lighting, and camera angle all shift where "open" vs "closed" sits, so the
default in config.py is just a starting point, not a guarantee.

How to use:
    1. Run this script.
    2. Keep your eyes NATURALLY OPEN for ~5 seconds, doing nothing else.
    3. Then CLOSE your eyes for ~3 seconds.
    4. Press 'q' to stop.
    5. Read the printed average EAR for "open" and "closed" -- set
       config.EAR_THRESHOLD to roughly the midpoint between the two.

This script reuses drowsiness.py's EAR calculation directly, so the number
you calibrate here is guaranteed to be measured exactly the same way the
main app measures it.
"""

import cv2
import mediapipe as mp

import config
from drowsiness import LEFT_EYE, RIGHT_EYE, _eye_aspect_ratio


def main():
    cap = cv2.VideoCapture(config.CAMERA_INDEX)
    face_mesh = mp.solutions.face_mesh.FaceMesh(
        max_num_faces=1, refine_landmarks=True,
        min_detection_confidence=0.5, min_tracking_confidence=0.5,
    )

    ear_readings = []

    print("Recording EAR values. Press 'q' when done.")
    print("Tip: hold eyes OPEN for the first ~5s, then CLOSED for ~3s.")

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = face_mesh.process(rgb)

            ear = None
            if results.multi_face_landmarks:
                landmarks = results.multi_face_landmarks[0].landmark
                left = _eye_aspect_ratio(landmarks, LEFT_EYE)
                right = _eye_aspect_ratio(landmarks, RIGHT_EYE)
                ear = (left + right) / 2.0
                ear_readings.append(ear)

            display_text = f"EAR: {ear:.3f}" if ear is not None else "No face detected"
            cv2.putText(frame, display_text, (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imshow("Calibration - press q to stop", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        face_mesh.close()

    if not ear_readings:
        print("No readings captured -- try again with better lighting/framing.")
        return

    print(f"\nMin EAR seen: {min(ear_readings):.3f}")
    print(f"Max EAR seen: {max(ear_readings):.3f}")
    print(f"Avg EAR seen: {sum(ear_readings)/len(ear_readings):.3f}")
    print(
        "\nSuggested config.EAR_THRESHOLD: set it roughly halfway between "
        "your 'eyes open' average and the lowest values you saw while "
        "eyes were closed."
    )


if __name__ == "__main__":
    main()
