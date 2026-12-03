import os
import secrets
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import current_app
from app import db
from app.models import User, BusinessSettings, Folio, ROLE_OWNER
from app.paths import get_persistent_dir

ALLOWED_IMAGE_EXT = {"png", "jpg", "jpeg", "gif", "webp"}


def ensure_bootstrap_admin():
    """Create a default Owner account on first run if no users exist yet."""
    if User.query.first() is None:
        temp_password = secrets.token_urlsafe(9)
        admin = User(
            username="owner",
            full_name="Guesthouse Owner",
            role=ROLE_OWNER,
        )
        admin.set_password(temp_password)
        db.session.add(admin)
        db.session.commit()
        BusinessSettings.get()
        # Written next to the database (persistent even when packaged as a .exe),
        # never inside PyInstaller's temporary extraction folder.
        bootstrap_path = os.path.join(get_persistent_dir(), "FIRST_LOGIN.txt")
        with open(bootstrap_path, "w") as f:
            f.write(
                "A default Owner account was created on first run.\n\n"
                f"Username: owner\nPassword: {temp_password}\n\n"
                "Log in and change this password immediately from your profile menu.\n"
                "This file is safe to delete once you have logged in and changed the password.\n"
            )


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXT


def save_upload(file_storage, subfolder=""):
    """Safely save an uploaded image into the persistent uploads folder.

    Returns a relative path (e.g. "guests/abc123_photo.jpg") suitable for
    passing to url_for('uploads.serve_upload', filename=...), or None.
    """
    if not file_storage or file_storage.filename == "":
        return None
    if not allowed_file(file_storage.filename):
        return None
    filename = secure_filename(file_storage.filename)
    unique_name = f"{secrets.token_hex(8)}_{filename}"
    upload_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], subfolder)
    os.makedirs(upload_dir, exist_ok=True)
    full_path = os.path.join(upload_dir, unique_name)
    file_storage.save(full_path)
    rel_path = os.path.join(subfolder, unique_name).replace("\\", "/")
    return rel_path


def next_receipt_number():
    """Sequential, gap-free-ish receipt numbering staff cannot edit."""
    today_prefix = datetime.utcnow().strftime("RCPT-%Y%m%d-")
    count_today = Folio.query.filter(Folio.receipt_number.like(f"{today_prefix}%")).count()
    return f"{today_prefix}{count_today + 1:04d}"


def register_template_helpers(app):
    @app.context_processor
    def inject_globals():
        return {
            "business": BusinessSettings.get(),
            "now": datetime.utcnow(),
        }

    @app.template_filter("money")
    def money_format(value):
        try:
            return f"GH₵ {float(value):,.2f}"
        except (TypeError, ValueError):
            return "GH₵ 0.00"
