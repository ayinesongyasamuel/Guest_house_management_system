from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import BusinessSettings, log_action
from app.decorators import roles_required
from app.utils import save_upload

settings_bp = Blueprint("settings", __name__, url_prefix="/settings")


@settings_bp.route("/", methods=["GET", "POST"])
@login_required
@roles_required()  # owner only
def business_settings():
    settings = BusinessSettings.get()
    if request.method == "POST":
        settings.guesthouse_name = request.form.get("guesthouse_name", "").strip()
        settings.phone_number = request.form.get("phone_number", "").strip()
        settings.address = request.form.get("address", "").strip()
        settings.wifi_password = request.form.get("wifi_password", "").strip()
        settings.receipt_footer = request.form.get("receipt_footer", "").strip()
        settings.tax_percent = float(request.form.get("tax_percent") or 0)
        logo_path = save_upload(request.files.get("logo"), subfolder="branding")
        if logo_path:
            settings.logo_path = logo_path
        settings.is_setup_complete = bool(settings.guesthouse_name)
        db.session.commit()
        log_action(current_user, "settings_update", "Business profile updated")
        flash("Business profile saved.", "success")
        return redirect(url_for("settings.business_settings"))
    return render_template("settings.html", settings=settings)
