from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import Expense, log_action, ROLE_MANAGER
from app.decorators import roles_required
from app.utils import save_upload

expenses_bp = Blueprint("expenses", __name__, url_prefix="/expenses")

CATEGORIES = [
    "Generator Fuel", "Electricity (ECG)", "Water", "Cleaning Supplies",
    "Bar Restocking", "Maintenance/Repairs", "Staff Wages", "Other",
]


@expenses_bp.route("/")
@login_required
@roles_required(ROLE_MANAGER)
def expense_list():
    expenses = Expense.query.order_by(Expense.expense_date.desc()).limit(200).all()
    total = sum(e.amount for e in expenses)
    return render_template("expenses.html", expenses=expenses, total=total, categories=CATEGORIES)


@expenses_bp.route("/create", methods=["POST"])
@login_required
@roles_required(ROLE_MANAGER)
def create_expense():
    amount = float(request.form.get("amount") or 0)
    category = request.form.get("category", "Other")
    if amount <= 0:
        flash("Enter a valid amount.", "danger")
        return redirect(url_for("expenses.expense_list"))
    receipt_path = save_upload(request.files.get("receipt_photo"), subfolder="expenses")
    expense_date = request.form.get("expense_date")
    try:
        expense_date_parsed = datetime.strptime(expense_date, "%Y-%m-%d").date() if expense_date else datetime.utcnow().date()
    except ValueError:
        expense_date_parsed = datetime.utcnow().date()

    expense = Expense(
        category=category,
        amount=amount,
        description=request.form.get("description", ""),
        receipt_photo_path=receipt_path or "",
        expense_date=expense_date_parsed,
        created_by_id=current_user.id,
    )
    db.session.add(expense)
    db.session.commit()
    log_action(current_user, "expense_create", f"{category}: GH₵ {amount}")
    flash("Expense recorded.", "success")
    return redirect(url_for("expenses.expense_list"))
