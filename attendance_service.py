from __future__ import annotations

from database import Database
from email_service import EmailService


class AttendanceService:
    def __init__(self, database: Database, email_service: EmailService) -> None:
        self.database = database
        self.email_service = email_service

    def record(self, student_id: str, name: str, email: str,
               attendance_date: str, attendance_time: str) -> tuple[bool, str]:
        if not self.database.mark_attendance(
            student_id, name, attendance_date, attendance_time, "Pending"
        ):
            return False, "Attendance Already Marked Today"
        sent, status = self.email_service.send_attendance_confirmation(
            email, name, student_id, attendance_date, attendance_time
        )
        self._update_email_status(student_id, attendance_date, status)
        if status == "Not configured":
            return True, "Attendance Marked Successfully\nEmail notification is not configured."
        if not sent:
            return True, "Attendance Marked Successfully\nEmail notification could not be sent."
        return True, "Attendance Marked Successfully\nEmail notification sent."

    def _update_email_status(self, student_id: str, attendance_date: str, status: str) -> None:
        with self.database.connection() as connection:
            connection.execute(
                "UPDATE attendance SET email_status = ? WHERE student_id = ? AND date = ?",
                (status, student_id, attendance_date),
            )
