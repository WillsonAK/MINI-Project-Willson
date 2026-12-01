# Face Recognition Smart Attendance System

A Windows-friendly college mini project using Tkinter, SQLite, OpenCV face detection and recognition, CSV export, and optional SMTP email notifications.

## Features

- Register students with ID, name, and email.
- Capture 20 sharp face samples from the webcam.
- Recognize registered faces and record attendance once per student per day.
- View students, today's attendance, and searchable attendance history.
- Export all attendance records to `exports/attendance_export_YYYY-MM-DD.csv`.
- Send an attendance confirmation email when SMTP is configured.
- Continue recording attendance when email is unavailable.

## Requirements and Installation

- Windows with Python 3.14.7 or a compatible Python 3 installation.
- A working webcam for registration and recognition.
- Gmail SMTP requires an App Password, not the normal Gmail password.

From PowerShell in this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The supplied environment was verified with Python 3.14.7, OpenCV 5.0.0, NumPy 2.5.2, and `cv2.face` available.

## Run

```powershell
.\.venv\Scripts\python.exe main.py
```

PowerShell activation is not required.

## Use the Application

1. Choose **Register Student**, enter valid details, and keep one face centered in the camera window. Press `Q` to cancel capture.
2. Choose **Mark Attendance** and look at the camera. A recognized student is recorded once for the current date. Press `Q` to close the camera.
3. Use **Today's Attendance** or **Attendance History** to inspect records.
4. Choose **Export Attendance** to create a CSV in the `exports` folder.

## Email Configuration

Copy `.env.example` to `.env` and replace the placeholders:

```text
EMAIL_ADDRESS=your_email@gmail.com
EMAIL_APP_PASSWORD=your_gmail_app_password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
```

For Gmail, enable two-step verification and create an App Password. Never commit `.env`; it is ignored by `.gitignore`. The application never displays or prints the password. If `.env` is missing or SMTP fails, attendance is still stored and the result explains the email status.

## Project Structure

```text
data/faces/<student_id>/       captured grayscale face samples
exports/                       generated CSV files
models/                        reserved for future model files
attendance.db                 SQLite database, created automatically
database.py                    schema, queries, duplicate-safe writes, export
face_register.py               webcam capture and quality checks
face_recognition_attendance.py live recognition and camera loop
student_service.py             registration validation
attendance_service.py          attendance and email coordination
email_service.py               environment-based SMTP sender
gui.py                         Tkinter dashboard
main.py                        application entry point
```

## Troubleshooting

- **Camera unavailable:** close other camera applications, check Windows camera permissions, and try again.
- **No face samples captured:** improve lighting, show one face only, move closer, and keep still enough for sharp frames.
- **Unknown face:** register more samples with even lighting and ensure the same person is facing the camera.
- **Email not configured:** copy `.env.example` to `.env` and use a Gmail App Password. Attendance remains functional without it.
- **OpenCV import error:** install with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
- **Duplicate attendance:** this is expected; SQLite enforces one record per student per date.

The first camera/recognizer start downloads the public Haar cascade to `models/haarcascade_frontalface_default.xml` when the OpenCV wheel does not bundle it. OpenCV-contrib's LBPH recognizer is then used for recognition. If downloading is blocked, place that file in `models/` manually.

THis Line is changed by Devehs Singh.


HEy ! BTW BTW