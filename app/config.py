import os
from datetime import timedelta
from app.paths import get_persistent_dir

# Where the database and uploads live. get_persistent_dir() points at the
# project folder when run from source, or at the folder the .exe sits in
# when packaged - never at PyInstaller's temporary extraction folder, which
# would silently lose your data every time the app is closed.
basedir = get_persistent_dir()


class Config:
    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "dev-insecure-key-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(basedir, "guesthouse.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(basedir, "uploads")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB upload cap
    PERMANENT_SESSION_LIFETIME = timedelta(hours=10)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    LOW_STOCK_DEFAULT_THRESHOLD = 5
