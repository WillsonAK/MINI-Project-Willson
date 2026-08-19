from __future__ import annotations

import re
import urllib.request
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
FACES_DIR = DATA_DIR / "faces"
EXPORTS_DIR = BASE_DIR / "exports"
DB_PATH = BASE_DIR / "attendance.db"
CASCADE_URL = "https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/haarcascade_frontalface_default.xml"


def ensure_directories() -> None:
    FACES_DIR.mkdir(parents=True, exist_ok=True)
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (BASE_DIR / "models").mkdir(parents=True, exist_ok=True)


def face_cascade_path(cv2) -> Path:
    """Return a usable Haar cascade, downloading the public model when needed."""
    local_path = BASE_DIR / "models" / "haarcascade_frontalface_default.xml"
    bundled_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    if local_path.exists() and local_path.stat().st_size > 1000:
        return local_path
    if bundled_path.exists():
        return bundled_path
    try:
        urllib.request.urlretrieve(CASCADE_URL, local_path)
    except (OSError, urllib.error.URLError) as error:
        raise RuntimeError(
            "The OpenCV face-detection model is missing and could not be downloaded. "
            f"Place haarcascade_frontalface_default.xml in {local_path}."
        ) from error
    return local_path


def valid_student_id(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{1,40}", value.strip()))


def valid_email(value: str) -> bool:
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value.strip()))


def now_strings() -> tuple[str, str]:
    current = datetime.now()
    return current.strftime("%Y-%m-%d"), current.strftime("%H:%M:%S")
