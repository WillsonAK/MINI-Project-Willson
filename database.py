from __future__ import annotations

import csv
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Iterator

from utils import DB_PATH, EXPORTS_DIR, ensure_directories


class Database:
    def __init__(self, path: Path | str = DB_PATH) -> None:
        self.path = Path(path)
        ensure_directories()
        self.initialize()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS attendance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    date TEXT NOT NULL,
                    time TEXT NOT NULL,
                    email_status TEXT NOT NULL DEFAULT 'Not configured',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(student_id, date)
                );
                """
            )

    def add_student(self, student_id: str, name: str, email: str) -> None:
        with self.connection() as connection:
            connection.execute(
                "INSERT INTO students (student_id, name, email) VALUES (?, ?, ?)",
                (student_id, name, email),
            )

    def get_student(self, student_id: str) -> sqlite3.Row | None:
        with self.connection() as connection:
            return connection.execute(
                "SELECT student_id, name, email FROM students WHERE student_id = ?",
                (student_id,),
            ).fetchone()

    def students(self) -> list[sqlite3.Row]:
        with self.connection() as connection:
            return connection.execute(
                "SELECT student_id, name, email FROM students ORDER BY student_id"
            ).fetchall()

    def mark_attendance(self, student_id: str, name: str, attendance_date: str,
                        attendance_time: str, email_status: str) -> bool:
        with self.connection() as connection:
            cursor = connection.execute(
                """INSERT OR IGNORE INTO attendance
                   (student_id, name, date, time, email_status)
                   VALUES (?, ?, ?, ?, ?)""",
                (student_id, name, attendance_date, attendance_time, email_status),
            )
            return cursor.rowcount == 1

    def attendance(self, student_id: str = "", name: str = "",
                   attendance_date: str = "") -> list[sqlite3.Row]:
        query = "SELECT student_id, name, date, time, email_status FROM attendance WHERE 1=1"
        values: list[str] = []
        if student_id.strip():
            query += " AND student_id LIKE ?"
            values.append(f"%{student_id.strip()}%")
        if name.strip():
            query += " AND name LIKE ?"
            values.append(f"%{name.strip()}%")
        if attendance_date.strip():
            query += " AND date = ?"
            values.append(attendance_date.strip())
        query += " ORDER BY date DESC, time DESC"
        with self.connection() as connection:
            return connection.execute(query, values).fetchall()

    def today_attendance(self) -> list[sqlite3.Row]:
        return self.attendance(attendance_date=date.today().isoformat())

    def export_attendance(self, rows: list[sqlite3.Row] | None = None) -> Path:
        rows = rows if rows is not None else self.attendance()
        EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
        path = EXPORTS_DIR / f"attendance_export_{date.today().isoformat()}.csv"
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(("Student ID", "Name", "Date", "Time", "Email Status"))
            writer.writerows(tuple(row) for row in rows)
        return path
