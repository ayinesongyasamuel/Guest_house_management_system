from datetime import datetime, timedelta, date
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db
from app.models import (
    Room, Booking, BarSale, Expense, Payment, Folio,
    ROOM_STATUS_AVAILABLE, ROOM_STATUS_OCCUPIED, ROOM_STATUS_DIRTY,
    BOOKING_CHECKED_IN, BOOKING_CHECKED_OUT, PAY_CASH, PAY_MOMO,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    today = date.today()
    start_of_day = datetime(today.year, today.month, today.day)
    end_of_day = start_of_day + timedelta(days=1)

    total_rooms = Room.query.count()
    available_rooms = Room.query.filter_by(status=ROOM_STATUS_AVAILABLE).count()
    occupied_rooms = Room.query.filter_by(status=ROOM_STATUS_OCCUPIED).count()
    ready_rooms = Room.query.filter(Room.status.in_([ROOM_STATUS_AVAILABLE])).count()
    dirty_rooms = Room.query.filter_by(status=ROOM_STATUS_DIRTY).count()

    active_guests_today = Booking.query.filter(
        Booking.status == BOOKING_CHECKED_IN
    ).count()

    checkins_today = Booking.query.filter(
        Booking.actual_check_in >= start_of_day, Booking.actual_check_in < end_of_day
    ).count()
    checkouts_today = Booking.query.filter(
        Booking.actual_check_out >= start_of_day, Booking.actual_check_out < end_of_day
    ).count()

    # Cash vs MoMo totals today
    cash_total = db.session.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter(
        Payment.method == PAY_CASH, Payment.created_at >= start_of_day, Payment.created_at < end_of_day
    ).scalar()
    momo_total = db.session.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter(
        Payment.method == PAY_MOMO, Payment.created_at >= start_of_day, Payment.created_at < end_of_day
    ).scalar()

    bar_sales_today = db.session.query(func.coalesce(func.sum(BarSale.total), 0.0)).filter(
        BarSale.created_at >= start_of_day, BarSale.created_at < end_of_day
    ).scalar()

    room_revenue_today = db.session.query(func.coalesce(func.sum(Payment.amount), 0.0)).join(
        Folio, Payment.folio_id == Folio.id
    ).filter(Payment.created_at >= start_of_day, Payment.created_at < end_of_day).scalar()

    expenses_today = db.session.query(func.coalesce(func.sum(Expense.amount), 0.0)).filter(
        Expense.expense_date == today
    ).scalar()

    total_revenue_today = round((room_revenue_today or 0), 2)
    net_profit_today = round(total_revenue_today - (expenses_today or 0), 2)

    # Last 7 days check-in vs check-out series
    days = []
    checkin_series = []
    checkout_series = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        d_start = datetime(d.year, d.month, d.day)
        d_end = d_start + timedelta(days=1)
        days.append(d.strftime("%a"))
        checkin_series.append(
            Booking.query.filter(Booking.actual_check_in >= d_start, Booking.actual_check_in < d_end).count()
        )
        checkout_series.append(
            Booking.query.filter(Booking.actual_check_out >= d_start, Booking.actual_check_out < d_end).count()
        )

    # Payment status donut: settled vs pending folios
    settled_count = Folio.query.filter_by(status="settled").count()
    pending_count = Folio.query.filter(Folio.status != "settled").count()

    recent_bookings = Booking.query.order_by(Booking.created_at.desc()).limit(10).all()

    return render_template(
        "dashboard.html",
        total_rooms=total_rooms,
        available_rooms=available_rooms,
        occupied_rooms=occupied_rooms,
        ready_rooms=ready_rooms,
        dirty_rooms=dirty_rooms,
        active_guests_today=active_guests_today,
        checkins_today=checkins_today,
        checkouts_today=checkouts_today,
        cash_total=cash_total,
        momo_total=momo_total,
        bar_sales_today=bar_sales_today,
        total_revenue_today=total_revenue_today,
        expenses_today=expenses_today,
        net_profit_today=net_profit_today,
        days=days,
        checkin_series=checkin_series,
        checkout_series=checkout_series,
        settled_count=settled_count,
        pending_count=pending_count,
        recent_bookings=recent_bookings,
    )
