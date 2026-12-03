from datetime import datetime, timedelta, date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db
from app.models import (
    ShiftReport, Payment, BarSale, Room, Booking, log_action,
    PAY_CASH, PAY_MOMO, ROOM_STATUS_OCCUPIED, ROLE_MANAGER,
)
from app.decorators import roles_required

shift_bp = Blueprint("shift", __name__, url_prefix="/shift")


@shift_bp.route("/")
@login_required
def shift_home():
    reports = ShiftReport.query.order_by(ShiftReport.created_at.desc()).limit(30).all()
    return render_template("shift.html", reports=reports)


@shift_bp.route("/close", methods=["POST"])
@login_required
def close_shift():
    shift_start_str = request.form.get("shift_start")
    try:
        shift_start = datetime.fromisoformat(shift_start_str)
    except (ValueError, TypeError):
        flash("Enter a valid shift start time.", "danger")
        return redirect(url_for("shift.shift_home"))
    shift_end = datetime.utcnow()

    cash_total = db.session.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter(
        Payment.method == PAY_CASH, Payment.created_at >= shift_start, Payment.created_at <= shift_end
    ).scalar()
    momo_total = db.session.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter(
        Payment.method == PAY_MOMO, Payment.created_at >= shift_start, Payment.created_at <= shift_end
    ).scalar()
    bar_sales_total = db.session.query(func.coalesce(func.sum(BarSale.total), 0.0)).filter(
        BarSale.created_at >= shift_start, BarSale.created_at <= shift_end
    ).scalar()
    occupied_rooms_count = Room.query.filter_by(status=ROOM_STATUS_OCCUPIED).count()

    unpaid_total = 0.0
    for b in Booking.query.filter(Booking.status == "checked_in").all():
        if b.folio:
            unpaid_total += max(b.folio.balance, 0)

    report = ShiftReport(
        staff_id=current_user.id,
        shift_start=shift_start,
        shift_end=shift_end,
        cash_total=cash_total or 0,
        momo_total=momo_total or 0,
        occupied_rooms_count=occupied_rooms_count,
        unpaid_balance_total=round(unpaid_total, 2),
        bar_sales_total=bar_sales_total or 0,
        expected_bottle_count=request.form.get("expected_bottle_count") or None,
        actual_bottle_count=request.form.get("actual_bottle_count") or None,
        variance_notes=request.form.get("variance_notes", ""),
    )
    db.session.add(report)
    db.session.commit()
    log_action(current_user, "shift_close", f"Shift report #{report.id} filed")
    flash("Shift handover report filed. Awaiting incoming staff sign-off.", "success")
    return redirect(url_for("shift.shift_home"))


@shift_bp.route("/<int:report_id>/sign-off", methods=["POST"])
@login_required
def sign_off(report_id):
    report = ShiftReport.query.get_or_404(report_id)
    if report.signed_off_by_id:
        flash("This report is already signed off.", "info")
        return redirect(url_for("shift.shift_home"))
    report.signed_off_by_id = current_user.id
    db.session.commit()
    log_action(current_user, "shift_signoff", f"Signed off shift report #{report.id}")
    flash("Handover signed off.", "success")
    return redirect(url_for("shift.shift_home"))
