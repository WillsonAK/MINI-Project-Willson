from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

from utils import BASE_DIR


class EmailService:
    def __init__(self) -> None:
        load_dotenv(BASE_DIR / ".env")
        self.address = os.getenv("EMAIL_ADDRESS", "").strip()
        self.password = os.getenv("EMAIL_APP_PASSWORD", "").strip()
        self.server = os.getenv("SMTP_SERVER", "smtp.gmail.com").strip()
        try:
            self.port = int(os.getenv("SMTP_PORT", "587"))
        except ValueError:
            self.port = 587

    @property
    def configured(self) -> bool:
        return bool(self.address and self.password and self.server and self.port)

    def send_attendance_confirmation(self, recipient: str, name: str,
                                     student_id: str, attendance_date: str,
                                     attendance_time: str) -> tuple[bool, str]:
        if not self.configured:
            return False, "Not configured"
        message = EmailMessage()
        message["Subject"] = "Attendance marked successfully"
        message["From"] = self.address
        message["To"] = recipient
        message.set_content(
            f"Hello {name},\n\nYour attendance has been marked successfully.\n"
            f"Student ID: {student_id}\nDate: {attendance_date}\n"
            f"Time: {attendance_time}\n\nThis is an automatic confirmation."
        )
        try:
            with smtplib.SMTP(self.server, self.port, timeout=10) as smtp:
                smtp.starttls()
                smtp.login(self.address, self.password)
                smtp.send_message(message)
            return True, "Sent"
        except (OSError, smtplib.SMTPException):
            return False, "Failed"
