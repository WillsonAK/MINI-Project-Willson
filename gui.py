from __future__ import annotations

import csv
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from attendance_service import AttendanceService
from database import Database
from email_service import EmailService
from face_recognition_attendance import FaceRecognizer
from face_register import capture_face_samples
from student_service import StudentService
from utils import BASE_DIR, ensure_directories


class AttendanceApp(tk.Tk):
    def __init__(self, database: Database | None = None) -> None:
        super().__init__()
        ensure_directories()
        self.database = database or Database()
        self.email_service = EmailService()
        self.student_service = StudentService(self.database)
        self.attendance_service = AttendanceService(self.database, self.email_service)
        self.title("Face Recognition Smart Attendance")
        self.geometry("920x600")
        self.minsize(780, 500)
        self.configure(bg="#edf2f4")
        self._build_style()
        self._build_dashboard()

    def _build_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Title.TLabel", background="#19324a", foreground="white",
                        font=("Segoe UI", 24, "bold"))
        style.configure("Subtitle.TLabel", background="#19324a", foreground="#c8d6e5",
                        font=("Segoe UI", 10))
        style.configure("Action.TButton", font=("Segoe UI", 11), padding=12)
        style.configure("Treeview", rowheight=30, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    def _build_dashboard(self) -> None:
        header = tk.Frame(self, bg="#19324a", height=115)
        header.pack(fill="x")
        ttk.Label(header, text="SMART ATTENDANCE", style="Title.TLabel").pack(anchor="w", padx=30, pady=(22, 0))
        ttk.Label(header, text="Face recognition with automatic attendance confirmation",
                  style="Subtitle.TLabel").pack(anchor="w", padx=32, pady=(2, 20))
        body = tk.Frame(self, bg="#edf2f4")
        body.pack(fill="both", expand=True, padx=30, pady=28)
        actions = [
            ("Register Student", self.register_student),
            ("Mark Attendance", self.mark_attendance),
            ("View Students", self.view_students),
            ("Today's Attendance", self.today_attendance),
            ("Attendance History", self.history),
            ("Export Attendance", self.export_attendance),
            ("Email Settings", self.email_settings),
            ("Exit", self.destroy),
        ]
        for index, (label, command) in enumerate(actions):
            button = ttk.Button(body, text=label, command=command, style="Action.TButton")
            button.grid(row=index // 2, column=index % 2, sticky="ew", padx=10, pady=10)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        for row in range(4):
            body.rowconfigure(row, weight=1)
        ttk.Label(body, text="Database: attendance.db", foreground="#52616b",
                  background="#edf2f4").grid(row=4, column=0, columnspan=2, pady=(22, 0))

    def _run_camera(self, function, on_success=None) -> None:
        def worker() -> None:
            try:
                result = function()
                if on_success:
                    self.after(0, lambda: on_success(result))
            except Exception as error:
                self.after(0, lambda: messagebox.showerror("Camera error", str(error), parent=self))
        threading.Thread(target=worker, daemon=True).start()

    def register_student(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Register Student")
        dialog.transient(self)
        dialog.grab_set()
        fields: dict[str, ttk.Entry] = {}
        for row, label in enumerate(("Student ID", "Student Name", "Email Address")):
            ttk.Label(dialog, text=label).grid(row=row, column=0, padx=18, pady=10, sticky="w")
            fields[label] = ttk.Entry(dialog, width=36)
            fields[label].grid(row=row, column=1, padx=18, pady=10)
        progress = ttk.Label(dialog, text="Camera will open after validation.")
        progress.grid(row=3, column=0, columnspan=2, padx=18, pady=8)

        def submit() -> None:
            student_id = fields["Student ID"].get().strip()
            name = fields["Student Name"].get().strip()
            email = fields["Email Address"].get().strip()
            error = self.student_service.validate(student_id, name, email)
            if error:
                messagebox.showwarning("Check details", error, parent=dialog)
                return
            progress.configure(text="Camera active. Keep exactly one face visible.")
            button.configure(state="disabled")

            def capture() -> int:
                return capture_face_samples(
                    __import__("utils").FACES_DIR / student_id,
                    lambda saved, total: self.after(0, lambda: progress.configure(
                        text=f"Captured {saved} of {total} samples")),
                )

            def complete(count: int) -> None:
                if count:
                    self.database.add_student(student_id, name, email)
                    messagebox.showinfo("Registered", f"{name} registered successfully.", parent=dialog)
                    dialog.destroy()
                else:
                    messagebox.showwarning("Not registered", "No face samples were captured.", parent=dialog)
                    button.configure(state="normal")
            self._run_camera(capture, complete)
        button = ttk.Button(dialog, text="Register Student", command=submit)
        button.grid(row=4, column=0, columnspan=2, pady=16)

    def mark_attendance(self) -> None:
        try:
            recognizer = FaceRecognizer(self.database)
        except Exception as error:
            messagebox.showerror("Recognition unavailable", str(error), parent=self)
            return
        if not self.database.students():
            messagebox.showinfo("No students", "Register at least one student first.", parent=self)
            return
        def callback(student_id: str, attendance_date: str, attendance_time: str) -> None:
            student = self.database.get_student(student_id)
            if student:
                marked, message = self.attendance_service.record(
                    student_id, student["name"], student["email"], attendance_date, attendance_time
                )
                if marked:
                    self.after(0, lambda: messagebox.showinfo("Attendance", message, parent=self))
        self._run_camera(lambda: recognizer.run(callback))

    def _table_window(self, title: str, rows, columns: tuple[str, ...], filters=False) -> None:
        window = tk.Toplevel(self)
        window.title(title)
        window.geometry("850x480")
        frame = ttk.Frame(window, padding=18)
        frame.pack(fill="both", expand=True)
        entries: dict[str, ttk.Entry] = {}
        if filters:
            for index, label in enumerate(("Student ID", "Name", "Date (YYYY-MM-DD)")):
                ttk.Label(frame, text=label).grid(row=0, column=index * 2, padx=5, pady=5)
                entry = ttk.Entry(frame, width=18)
                entry.grid(row=0, column=index * 2 + 1, padx=5, pady=5)
                entries[label] = entry
        table = ttk.Treeview(frame, columns=columns, show="headings")
        for column in columns:
            table.heading(column, text=column)
            table.column(column, width=145, anchor="center")
        table.grid(row=1, column=0, columnspan=6, sticky="nsew", pady=(12, 0))
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        scrollbar.grid(row=1, column=6, sticky="ns")
        table.configure(yscrollcommand=scrollbar.set)
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)
        def refresh() -> None:
            table.delete(*table.get_children())
            if filters:
                current = self.database.attendance(
                    entries["Student ID"].get(), entries["Name"].get(),
                    entries["Date (YYYY-MM-DD)"].get()
                )
            else:
                current = rows() if callable(rows) else rows
            for row in current:
                table.insert("", "end", values=tuple(row))
        if filters:
            ttk.Button(frame, text="Refresh", command=refresh).grid(row=0, column=6, padx=8)
        refresh()

    def view_students(self) -> None:
        self._table_window("Registered Students", self.database.students,
                           ("Student ID", "Name", "Email"))

    def today_attendance(self) -> None:
        self._table_window("Today's Attendance", self.database.today_attendance,
                           ("Student ID", "Name", "Date", "Time", "Email Status"))

    def history(self) -> None:
        self._table_window("Attendance History", lambda: self.database.attendance(),
                           ("Student ID", "Name", "Date", "Time", "Email Status"), filters=True)

    def export_attendance(self) -> None:
        rows = self.database.attendance()
        path = self.database.export_attendance(rows)
        messagebox.showinfo("Export complete", f"Exported {len(rows)} records to:\n{path}", parent=self)

    def email_settings(self) -> None:
        configured = "Configured" if self.email_service.configured else "Not configured"
        messagebox.showinfo(
            "Email Settings",
            f"Status: {configured}\n\nSet EMAIL_ADDRESS, EMAIL_APP_PASSWORD, SMTP_SERVER, and SMTP_PORT in .env.\n"
            "The password is never displayed by the application.", parent=self,
        )


def start() -> None:
    app = AttendanceApp()
    app.mainloop()
