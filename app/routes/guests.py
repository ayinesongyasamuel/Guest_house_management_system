from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import Guest, Booking, log_action, ROLE_MANAGER
from app.decorators import roles_required
from app.utils import save_upload

guests_bp = Blueprint("guests", __name__, url_prefix="/guests")


@guests_bp.route("/")
@login_required
def guest_list():
    search = request.args.get("q", "").strip()
    query = Guest.query
    if search:
        like = f"%{search}%"
        query = query.filter(db.or_(Guest.full_name.ilike(like), Guest.phone.ilike(like)))
    guests = query.order_by(Guest.full_name).all()
    return render_template("guests.html", guests=guests, search=search)


@guests_bp.route("/create", methods=["POST"])
@login_required
def create_guest():
    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    if not full_name or not phone:
        flash("Name and phone number are required.", "danger")
        return redirect(url_for("guests.guest_list"))
    photo_path = save_upload(request.files.get("photo"), subfolder="guests")
    guest = Guest(
        full_name=full_name,
        phone=phone,
        id_type=request.form.get("id_type", ""),
        id_number=request.form.get("id_number", ""),
        vehicle_plate=request.form.get("vehicle_plate", ""),
        emergency_contact=request.form.get("emergency_contact", ""),
        photo_path=photo_path or "",
        notes=request.form.get("notes", ""),
    )
    db.session.add(guest)
    db.session.commit()
    log_action(current_user, "guest_create", f"Added guest {full_name}")
    flash("Guest profile saved.", "success")
    return redirect(url_for("guests.guest_list"))


@guests_bp.route("/lookup")
@login_required
def lookup_by_phone():
    """AJAX-style endpoint: returning guest auto-fill."""
    phone = request.args.get("phone", "").strip()
    guest = Guest.query.filter_by(phone=phone).first()
    if not guest:
        return {"found": False}
    past_visits = Booking.query.filter_by(guest_id=guest.id).count()
    return {
        "found": True,
        "id": guest.id,
        "full_name": guest.full_name,
        "vip": guest.vip,
        "blacklisted": guest.blacklisted,
        "blacklist_reason": guest.blacklist_reason,
        "past_visits": past_visits,
    }


@guests_bp.route("/<int:guest_id>")
@login_required
def guest_detail(guest_id):
    guest = Guest.query.get_or_404(guest_id)
    bookings = Booking.query.filter_by(guest_id=guest.id).order_by(Booking.created_at.desc()).all()
    return render_template("guest_detail.html", guest=guest, bookings=bookings)


@guests_bp.route("/<int:guest_id>/blacklist", methods=["POST"])
@login_required
@roles_required(ROLE_MANAGER)
def toggle_blacklist(guest_id):
    guest = Guest.query.get_or_404(guest_id)
    guest.blacklisted = not guest.blacklisted
    guest.blacklist_reason = request.form.get("reason", "") if guest.blacklisted else ""
    db.session.commit()
    log_action(current_user, "guest_blacklist", f"{'Blacklisted' if guest.blacklisted else 'Cleared'} {guest.full_name}")
    flash("Guest flag updated.", "info")
    return redirect(url_for("guests.guest_detail", guest_id=guest.id))


@guests_bp.route("/<int:guest_id>/vip", methods=["POST"])
@login_required
@roles_required(ROLE_MANAGER)
def toggle_vip(guest_id):
    guest = Guest.query.get_or_404(guest_id)
    guest.vip = not guest.vip
    db.session.commit()
    flash("VIP tag updated.", "info")
    return redirect(url_for("guests.guest_detail", guest_id=guest.id))
