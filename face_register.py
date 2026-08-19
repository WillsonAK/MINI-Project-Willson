from __future__ import annotations

from pathlib import Path

from utils import face_cascade_path


def capture_face_samples(output_dir: Path, progress_callback=None,
                         sample_count: int = 20) -> int:
    try:
        import cv2
    except ImportError as error:
        raise RuntimeError("OpenCV is not installed. Install requirements.txt first.") from error

    cascade = cv2.CascadeClassifier(str(face_cascade_path(cv2)))
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not camera.isOpened():
        camera.release()
        raise RuntimeError("Camera is unavailable or permission was denied.")
    output_dir.mkdir(parents=True, exist_ok=True)
    saved = 0
    frame_number = 0
    try:
        while saved < sample_count:
            okay, frame = camera.read()
            if not okay:
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = cascade.detectMultiScale(gray, 1.2, 5, minSize=(100, 100))
            display = frame.copy()
            for x, y, width, height in faces:
                cv2.rectangle(display, (x, y), (x + width, y + height), (0, 200, 0), 2)
            cv2.putText(display, f"Samples: {saved}/{sample_count}", (20, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 220, 0), 2)
            cv2.imshow("Register Student - press Q to cancel", display)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if len(faces) == 1 and frame_number % 3 == 0:
                x, y, width, height = faces[0]
                face = gray[y:y + height, x:x + width]
                if cv2.Laplacian(face, cv2.CV_64F).var() >= 80:
                    saved += 1
                    cv2.imwrite(str(output_dir / f"sample_{saved:03d}.png"), face)
                    if progress_callback:
                        progress_callback(saved, sample_count)
            frame_number += 1
    finally:
        camera.release()
        cv2.destroyAllWindows()
    return saved
