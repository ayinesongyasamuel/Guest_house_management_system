from flask import Blueprint, send_from_directory, current_app
from flask_login import login_required

uploads_bp = Blueprint("uploads", __name__, url_prefix="/uploads")


@uploads_bp.route("/<path:filename>")
@login_required
def serve_upload(filename):
    """Serve guest photos, receipt photos, and the business logo.

    These live in a persistent folder next to the database (see app/paths.py)
    rather than inside the app's bundled static folder, so they are never
    lost when the app is packaged into a Windows .exe and the bundle's
    temporary extraction folder is cleaned up.
    """
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)
