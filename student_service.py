from __future__ import annotations

import sqlite3
from pathlib import Path

from database import Database
from utils import FACES_DIR, valid_email, valid_student_id


class StudentService:
    def __init__(self, database: Database) -> None:
        self.database = database

    def validate(self, student_id: str, name: str, email: str) -> str | None:
        if not valid_student_id(student_id):
            return "Student ID may contain letters, numbers, underscores, and hyphens."
        if not name.strip():
            return "Student name is required."
        if not valid_email(email):
            return "Enter a valid email address."
        if self.database.get_student(student_id.strip()):
            return "That Student ID is already registered."
        return None

    def register(self, student_id: str, name: str, email: str,
                 capture_callback) -> tuple[bool, str]:
        student_id, name, email = student_id.strip(), name.strip(), email.strip()
        error = self.validate(student_id, name, email)
        if error:
            return False, error
        sample_dir = FACES_DIR / student_id
        try:
            captured = capture_callback(sample_dir)
            if not captured:
                return False, "No face samples were captured; the student was not saved."
            self.database.add_student(student_id, name, email)
            return True, f"Registered {name} with {captured} face samples."
        except sqlite3.IntegrityError:
            return False, "That Student ID is already registered."
        except OSError as error:
            return False, f"Could not save face samples: {error}"
