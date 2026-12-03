import csv
import io
from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, request, Response
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db
from app.models import Payment, BarSale, Expense, Booking, AuditLog, PAY_CASH, PAY_MOMO, ROLE_MANAGER
from app.decorators import roles_required

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _parse_range():
    today = date.today()
    default_from = today - timedelta(days=30)
    date_from = request.args.get("from", default_from.isoformat())
    date_to = request.args.get("to", today.isoformat())
    try:
        d_from = datetime.strptime(date_from, "%Y-%m-%d")
        d_to = datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1)
    except ValueError:
        d_from = datetime.combine(default_from, datetime.min.time())
        d_to = datetime.combine(today + timedelta(days=1), datetime.min.time())
    return d_from, d_to, date_from, date_to


def _summary(d_from, d_to):
    room_revenue = db.session.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter(
        Payment.created_at >= d_from, Payment.created_at < d_to
    ).scalar()
    bar_revenue = db.session.query(func.coalesce(func.sum(BarSale.total), 0.0)).filter(
        BarSale.created_at >= d_from, BarSale.created_at < d_to
    ).scalar()
    total_expenses = db.session.query(func.coalesce(func.sum(Expense.amount), 0.0)).filter(
        Expense.expense_date >= d_from.date(), Expense.expense_date < d_to.date()
    ).scalar()
    cash_total = db.session.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter(
        Payment.method == PAY_CASH, Payment.created_at >= d_from, Payment.created_at < d_to
    ).scalar()
    momo_total = db.session.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter(
        Payment.method == PAY_MOMO, Payment.created_at >= d_from, Payment.created_at < d_to
    ).scalar()
    net_profit = round((room_revenue or 0) + (bar_revenue or 0) - (total_expenses or 0), 2)
    return {
        "room_revenue": room_revenue or 0,
        "bar_revenue": bar_revenue or 0,
        "total_expenses": total_expenses or 0,
        "cash_total": cash_total or 0,
        "momo_total": momo_total or 0,
        "net_profit": net_profit,
    }


@reports_bp.route("/")
@login_required
@roles_required(ROLE_MANAGER)
def report_home():
    d_from, d_to, date_from_str, date_to_str = _parse_range()
    summary = _summary(d_from, d_to)
    return render_template("reports.html", summary=summary, date_from=date_from_str, date_to=date_to_str)


@reports_bp.route("/export.csv")
@login_required
@roles_required(ROLE_MANAGER)
def export_csv():
    d_from, d_to, _, _ = _parse_range()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Type", "Date", "Category/Method", "Amount (GHS)", "Notes"])

    for p in Payment.query.filter(Payment.created_at >= d_from, Payment.created_at < d_to).all():
        writer.writerow(["Room Payment", p.created_at.strftime("%Y-%m-%d %H:%M"), p.method, p.amount, p.reference])

    for s in BarSale.query.filter(BarSale.created_at >= d_from, BarSale.created_at < d_to).all():
        writer.writerow(["Bar Sale", s.created_at.strftime("%Y-%m-%d %H:%M"), s.product.name if s.product else "", s.total, f"qty {s.qty}"])

    for e in Expense.query.filter(Expense.expense_date >= d_from.date(), Expense.expense_date < d_to.date()).all():
        writer.writerow(["Expense", e.expense_date.strftime("%Y-%m-%d"), e.category, -abs(e.amount), e.description])

    summary = _summary(d_from, d_to)
    writer.writerow([])
    writer.writerow(["Net Profit (period)", "", "", summary["net_profit"], ""])

    response = Response(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = f"attachment; filename=guesthouse_report_{date.today().isoformat()}.csv"
    return response


@reports_bp.route("/audit-log")
@login_required
@roles_required()  # owner only
def audit_log():
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(500).all()
    return render_template("audit_log.html", logs=logs)
