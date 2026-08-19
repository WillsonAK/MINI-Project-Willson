from __future__ import annotations

from pathlib import Path

import numpy as np

from database import Database
from utils import FACES_DIR, face_cascade_path, now_strings


class FaceRecognizer:
    def __init__(self, database: Database) -> None:
        try:
            import cv2
        except ImportError as error:
            raise RuntimeError("OpenCV is not installed. Install requirements.txt first.") from error
        self.cv2 = cv2
        self.database = database
        self.cascade = cv2.CascadeClassifier(str(face_cascade_path(cv2)))
        self.lbph = getattr(getattr(cv2, "face", None), "LBPHFaceRecognizer_create", lambda: None)()
        self.orb = cv2.ORB_create(nfeatures=500)
        self.samples: dict[int, tuple[str, str]] = {}
        self.orb_descriptors: dict[str, list[np.ndarray]] = {}
        self._train()

    def _train(self) -> None:
        images, labels = [], []
        for label, student in enumerate(self.database.students()):
            self.samples[label] = (student["student_id"], student["name"])
            files = list((FACES_DIR / student["student_id"]).glob("*.png"))
            for file in files:
                image = self.cv2.imread(str(file), self.cv2.IMREAD_GRAYSCALE)
                if image is None:
                    continue
                if self.lbph is not None:
                    images.append(image)
                    labels.append(label)
                else:
                    keypoints, descriptors = self.orb.detectAndCompute(image, None)
                    if descriptors is not None:
                        self.orb_descriptors.setdefault(student["student_id"], []).append(descriptors)
        if self.lbph is not None and images:
            self.lbph.train(images, np.array(labels))

    def recognize(self, face: np.ndarray) -> tuple[str, str] | None:
        if self.lbph is not None and self.samples:
            label, confidence = self.lbph.predict(face)
            if confidence <= 75 and label in self.samples:
                student_id, name = self.samples[label]
                return student_id, name
            return None
        keypoints, descriptors = self.orb.detectAndCompute(face, None)
        if descriptors is None:
            return None
        matcher = self.cv2.BFMatcher(self.cv2.NORM_HAMMING, crossCheck=True)
        best_id, best_score = None, 0
        for student_id, sample_descriptors in self.orb_descriptors.items():
            scores = []
            for sample in sample_descriptors:
                matches = matcher.match(descriptors, sample)
                scores.append(sum(match.distance < 55 for match in matches) / max(len(matches), 1))
            if scores and max(scores) > best_score:
                best_id, best_score = student_id, max(scores)
        student = self.database.get_student(best_id) if best_id else None
        return (student_id, student["name"]) if student and best_score >= 0.18 else None

    def run(self, attendance_callback, status_callback=None) -> None:
        camera = self.cv2.VideoCapture(0, self.cv2.CAP_DSHOW)
        if not camera.isOpened():
            camera.release()
            raise RuntimeError("Camera is unavailable or permission was denied.")
        try:
            while True:
                okay, frame = camera.read()
                if not okay:
                    continue
                gray = self.cv2.cvtColor(frame, self.cv2.COLOR_BGR2GRAY)
                faces = self.cascade.detectMultiScale(gray, 1.2, 5, minSize=(100, 100))
                for x, y, width, height in faces:
                    face = gray[y:y + height, x:x + width]
                    recognized = self.recognize(face)
                    label = "Unknown"
                    if recognized:
                        student_id, name = recognized
                        label = f"{name} ({student_id})"
                        attendance_date, attendance_time = now_strings()
                        attendance_callback(student_id, attendance_date, attendance_time)
                    self.cv2.rectangle(frame, (x, y), (x + width, y + height), (0, 220, 0), 2)
                    self.cv2.putText(frame, label, (x, max(y - 10, 20)),
                                     self.cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 220, 0), 2)
                self.cv2.putText(frame, "Press Q to close", (20, 35),
                                 self.cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
                self.cv2.imshow("Mark Attendance", frame)
                if self.cv2.waitKey(1) & 0xFF == ord("q"):
                    break
        finally:
            camera.release()
            self.cv2.destroyAllWindows()
