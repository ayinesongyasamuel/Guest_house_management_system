from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import (
    Booking, Room, Guest, log_action,
    BOOKING_CONFIRMED, BOOKING_CANCELLED, BOOKING_NO_SHOW,
    ROOM_STATUS_RESERVED, ROOM_STATUS_AVAILABLE,
    ROLE_MANAGER, ROLE_RECEPTIONIST,
)
from app.decorators import roles_required

bookings_bp = Blueprint("bookings", __name__, url_prefix="/bookings")


@bookings_bp.route("/")
@login_required
def booking_list():
    status_filter = request.args.get("status", "")
    query = Booking.query.order_by(Booking.check_in_date.desc())
    if status_filter:
        query = query.filter_by(status=status_filter)
    bookings = query.limit(200).all()
    rooms = Room.query.order_by(Room.number).all()
    guests = Guest.query.order_by(Guest.full_name).all()
    return render_template("bookings.html", bookings=bookings, rooms=rooms, guests=guests, status_filter=status_filter)


@bookings_bp.route("/create", methods=["POST"])
@login_required
@roles_required(ROLE_RECEPTIONIST, ROLE_MANAGER)
def create_booking():
    room_id = int(request.form.get("room_id"))
    room = Room.query.get_or_404(room_id)

    guest_id = request.form.get("guest_id")
    new_guest_name = request.form.get("new_guest_name", "").strip()
    phone = request.form.get("phone", "").strip()

    if new_guest_name:
        guest = Guest(full_name=new_guest_name, phone=phone)
        db.session.add(guest)
        db.session.flush()
    elif guest_id:
        guest = Guest.query.get_or_404(int(guest_id))
    else:
        flash("Provide guest details.", "danger")
        return redirect(url_for("bookings.booking_list"))

    try:
        check_in = datetime.fromisoformat(request.form.get("check_in_date"))
        check_out = datetime.fromisoformat(request.form.get("check_out_date"))
    except (ValueError, TypeError):
        flash("Enter valid check-in and check-out dates.", "danger")
        return redirect(url_for("bookings.booking_list"))

    # Prevent double-booking: overlap check against confirmed/checked-in bookings
    overlap = Booking.query.filter(
        Booking.room_id == room_id,
        Booking.status.in_([BOOKING_CONFIRMED, "checked_in"]),
        Booking.check_in_date < check_out,
        Booking.check_out_date > check_in,
    ).first()
    if overlap:
        flash(f"Room {room.number} is already booked for part of that period.", "danger")
        return redirect(url_for("bookings.booking_list"))

    booking = Booking(
        guest_id=guest.id,
        room_id=room_id,
        check_in_date=check_in,
        check_out_date=check_out,
        deposit_paid=float(request.form.get("deposit_paid") or 0),
        deposit_method=request.form.get("deposit_method", "cash"),
        source=request.form.get("source", "walk_in"),
        corporate_account=request.form.get("corporate_account", ""),
        status=BOOKING_CONFIRMED,
        created_by_id=current_user.id,
    )
    db.session.add(booking)
    room.status = ROOM_STATUS_RESERVED
    db.session.commit()
    log_action(current_user, "booking_create", f"Reserved room {room.number} for {guest.full_name}")
    flash("Reservation created.", "success")
    return redirect(url_for("bookings.booking_list"))


@bookings_bp.route("/<int:booking_id>/cancel", methods=["POST"])
@login_required
@roles_required(ROLE_RECEPTIONIST, ROLE_MANAGER)
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    reason = request.form.get("reason", "").strip()
    if not reason:
        flash("A cancellation reason is required.", "danger")
        return redirect(url_for("bookings.booking_list"))
    booking.status = BOOKING_CANCELLED
    booking.cancellation_reason = reason
    if booking.room.status == ROOM_STATUS_RESERVED:
        booking.room.status = ROOM_STATUS_AVAILABLE
    db.session.commit()
    log_action(current_user, "booking_cancel", f"Cancelled booking #{booking.id}: {reason}")
    flash("Booking cancelled.", "info")
    return redirect(url_for("bookings.booking_list"))


@bookings_bp.route("/<int:booking_id>/no-show", methods=["POST"])
@login_required
@roles_required(ROLE_RECEPTIONIST, ROLE_MANAGER)
def mark_no_show(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    booking.status = BOOKING_NO_SHOW
    if booking.room.status == ROOM_STATUS_RESERVED:
        booking.room.status = ROOM_STATUS_AVAILABLE
    db.session.commit()
    log_action(current_user, "booking_no_show", f"Booking #{booking.id} marked no-show")
    flash("Booking marked as no-show.", "info")
    return redirect(url_for("bookings.booking_list"))
