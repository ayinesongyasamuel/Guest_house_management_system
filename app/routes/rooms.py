from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import (
    Room, Guest, Booking, Folio, MaintenanceLog, log_action,
    ROOM_STATUS_AVAILABLE, ROOM_STATUS_OCCUPIED, ROOM_STATUS_DIRTY, ROOM_STATUS_MAINTENANCE, ROOM_STATUS_RESERVED,
    BOOKING_CHECKED_IN, BOOKING_CHECKED_OUT, BOOKING_CONFIRMED,
    ROLE_OWNER, ROLE_MANAGER, ROLE_RECEPTIONIST, ROLE_HOUSEKEEPER,
)
from app.decorators import roles_required
from app.utils import next_receipt_number

rooms_bp = Blueprint("rooms", __name__, url_prefix="/rooms")


@rooms_bp.route("/")
@login_required
def room_rack():
    rooms = Room.query.order_by(Room.number).all()
    return render_template("rooms.html", rooms=rooms)


@rooms_bp.route("/manage", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_MANAGER)
def manage_rooms():
    if request.method == "POST":
        number = request.form.get("number", "").strip()
        if not number:
            flash("Room number is required.", "danger")
            return redirect(url_for("rooms.manage_rooms"))
        if Room.query.filter_by(number=number).first():
            flash("That room number already exists.", "danger")
            return redirect(url_for("rooms.manage_rooms"))
        room = Room(
            number=number,
            category=request.form.get("category", "Standard"),
            rate_overnight=float(request.form.get("rate_overnight") or 0),
            rate_short_stay=float(request.form.get("rate_short_stay") or 0),
            short_stay_duration_hours=int(request.form.get("short_stay_duration_hours") or 3),
            extra_hour_fee=float(request.form.get("extra_hour_fee") or 0),
            amenities=request.form.get("amenities", ""),
        )
        db.session.add(room)
        db.session.commit()
        log_action(current_user, "room_create", f"Added room {number}")
        flash(f"Room {number} added.", "success")
        return redirect(url_for("rooms.manage_rooms"))
    rooms = Room.query.order_by(Room.number).all()
    return render_template("rooms_manage.html", rooms=rooms)


@rooms_bp.route("/<int:room_id>")
@login_required
def room_detail(room_id):
    room = Room.query.get_or_404(room_id)
    active_booking = Booking.query.filter(
        Booking.room_id == room.id, Booking.status == BOOKING_CHECKED_IN
    ).first()
    guests = Guest.query.order_by(Guest.full_name).all()
    return render_template("room_detail.html", room=room, active_booking=active_booking, guests=guests)


@rooms_bp.route("/<int:room_id>/checkin", methods=["POST"])
@login_required
@roles_required(ROLE_RECEPTIONIST, ROLE_MANAGER)
def checkin(room_id):
    room = Room.query.get_or_404(room_id)
    if room.status == ROOM_STATUS_OCCUPIED:
        flash("Room is already occupied.", "danger")
        return redirect(url_for("rooms.room_detail", room_id=room.id))

    guest_id = request.form.get("guest_id")
    new_guest_name = request.form.get("new_guest_name", "").strip()
    phone = request.form.get("phone", "").strip()

    if new_guest_name:
        guest = Guest.query.filter_by(phone=phone).first() if phone else None
        if not guest:
            guest = Guest(
                full_name=new_guest_name,
                phone=phone,
                id_type=request.form.get("id_type", ""),
                id_number=request.form.get("id_number", ""),
                vehicle_plate=request.form.get("vehicle_plate", ""),
                emergency_contact=request.form.get("emergency_contact", ""),
            )
            db.session.add(guest)
            db.session.flush()
        if guest.blacklisted:
            flash(f"Warning: this guest is flagged ({guest.blacklist_reason}). Checked in anyway — notify the manager.", "warning")
    elif guest_id:
        guest = Guest.query.get_or_404(int(guest_id))
        if guest.blacklisted:
            flash(f"Warning: this guest is flagged ({guest.blacklist_reason}). Checked in anyway — notify the manager.", "warning")
    else:
        flash("Select a returning guest or enter a new guest's details.", "danger")
        return redirect(url_for("rooms.room_detail", room_id=room.id))

    stay_type = request.form.get("stay_type", "overnight")
    rate = room.rate_overnight if stay_type == "overnight" else room.rate_short_stay
    deposit = float(request.form.get("deposit") or 0)
    deposit_method = request.form.get("deposit_method", "cash")

    now = datetime.utcnow()
    if stay_type == "short_stay":
        check_out_est = now + timedelta(hours=room.short_stay_duration_hours or 3)
    else:
        check_out_est = now + timedelta(days=1)

    booking = Booking(
        guest_id=guest.id,
        room_id=room.id,
        stay_type=stay_type,
        check_in_date=now,
        check_out_date=check_out_est,
        actual_check_in=now,
        num_guests=int(request.form.get("num_guests") or 1),
        agreed_rate=rate,
        deposit_paid=deposit,
        deposit_method=deposit_method,
        source=request.form.get("source", "walk_in"),
        status=BOOKING_CHECKED_IN,
        created_by_id=current_user.id,
    )
    db.session.add(booking)
    db.session.flush()

    folio = Folio(booking_id=booking.id, room_charge=rate)
    db.session.add(folio)
    db.session.flush()  # assign folio.id before any payment references it
    if deposit > 0:
        from app.models import Payment
        payment = Payment(folio_id=folio.id, amount=deposit, method=deposit_method, received_by_id=current_user.id)
        folio.total_paid = deposit
        db.session.add(payment)

    room.status = ROOM_STATUS_OCCUPIED
    db.session.commit()
    log_action(current_user, "checkin", f"Checked in {guest.full_name} to room {room.number}")
    flash(f"{guest.full_name} checked into room {room.number}.", "success")
    return redirect(url_for("rooms.room_rack"))


@rooms_bp.route("/<int:room_id>/extend", methods=["POST"])
@login_required
@roles_required(ROLE_RECEPTIONIST, ROLE_MANAGER)
def extend_stay(room_id):
    room = Room.query.get_or_404(room_id)
    booking = Booking.query.filter_by(room_id=room.id, status=BOOKING_CHECKED_IN).first()
    if not booking:
        flash("No active stay to extend.", "danger")
        return redirect(url_for("rooms.room_detail", room_id=room.id))
    extra_hours = int(request.form.get("extra_hours") or 0)
    booking.check_out_date = booking.check_out_date + timedelta(hours=extra_hours)
    if booking.folio and extra_hours:
        booking.folio.room_charge += (room.extra_hour_fee or 0) * extra_hours
    db.session.commit()
    log_action(current_user, "extend_stay", f"Extended room {room.number} by {extra_hours}h")
    flash(f"Stay extended by {extra_hours} hour(s).", "success")
    return redirect(url_for("rooms.room_detail", room_id=room.id))


@rooms_bp.route("/<int:room_id>/checkout", methods=["POST"])
@login_required
@roles_required(ROLE_RECEPTIONIST, ROLE_MANAGER)
def checkout(room_id):
    room = Room.query.get_or_404(room_id)
    booking = Booking.query.filter_by(room_id=room.id, status=BOOKING_CHECKED_IN).first()
    if not booking:
        flash("No active stay found for this room.", "danger")
        return redirect(url_for("rooms.room_detail", room_id=room.id))

    folio = booking.folio
    overstay_hrs = booking.overstay_hours()
    if overstay_hrs > 0 and folio:
        folio.overstay_fee = round(overstay_hrs * (room.extra_hour_fee or 0), 2)

    is_corporate = bool(booking.corporate_account)
    if folio and folio.balance > 0.009 and not is_corporate:
        flash(
            f"Settlement required before check-out. Outstanding balance: GH₵ {folio.balance:,.2f}. "
            "Go to the room bill to record the final payment.",
            "danger",
        )
        return redirect(url_for("rooms.room_detail", room_id=room.id))

    if folio:
        folio.status = "corporate_pending" if (is_corporate and folio.balance > 0.009) else "settled"
        if not folio.receipt_number:
            folio.receipt_number = next_receipt_number()

    booking.status = BOOKING_CHECKED_OUT
    booking.actual_check_out = datetime.utcnow()
    room.status = ROOM_STATUS_DIRTY
    db.session.commit()
    log_action(current_user, "checkout", f"Checked out room {room.number}; notified housekeeping")
    flash(f"Room {room.number} checked out. Housekeeping notified to turn the room over.", "success")
    return redirect(url_for("rooms.room_rack"))


@rooms_bp.route("/<int:room_id>/mark-ready", methods=["POST"])
@login_required
@roles_required(ROLE_HOUSEKEEPER, ROLE_RECEPTIONIST, ROLE_MANAGER)
def mark_ready(room_id):
    room = Room.query.get_or_404(room_id)
    if room.status != ROOM_STATUS_DIRTY:
        flash("Room is not marked dirty.", "warning")
        return redirect(url_for("rooms.room_rack"))
    room.status = ROOM_STATUS_AVAILABLE
    db.session.commit()
    log_action(current_user, "room_ready", f"Room {room.number} cleaned & marked ready")
    flash(f"Room {room.number} is ready for resale.", "success")
    return redirect(url_for("rooms.room_rack"))


@rooms_bp.route("/<int:room_id>/fault", methods=["POST"])
@login_required
def report_fault(room_id):
    room = Room.query.get_or_404(room_id)
    issue = request.form.get("issue", "").strip()
    if not issue:
        flash("Describe the issue.", "danger")
        return redirect(url_for("rooms.room_detail", room_id=room.id))
    log = MaintenanceLog(room_id=room.id, issue=issue, reported_by_id=current_user.id)
    db.session.add(log)
    set_under_maintenance = request.form.get("set_under_maintenance") == "on"
    if set_under_maintenance:
        room.status = ROOM_STATUS_MAINTENANCE
    db.session.commit()
    log_action(current_user, "fault_report", f"Room {room.number}: {issue}")
    flash("Fault reported.", "success")
    return redirect(url_for("rooms.room_detail", room_id=room.id))


@rooms_bp.route("/maintenance/<int:log_id>/resolve", methods=["POST"])
@login_required
@roles_required(ROLE_MANAGER)
def resolve_fault(log_id):
    log = MaintenanceLog.query.get_or_404(log_id)
    log.status = "fixed"
    log.cost = float(request.form.get("cost") or 0)
    log.resolved_at = datetime.utcnow()
    if log.room.status == ROOM_STATUS_MAINTENANCE:
        log.room.status = ROOM_STATUS_AVAILABLE
    db.session.commit()
    log_action(current_user, "fault_resolve", f"Resolved issue on room {log.room.number}")
    flash("Maintenance issue marked fixed.", "success")
    return redirect(url_for("rooms.room_detail", room_id=log.room_id))
