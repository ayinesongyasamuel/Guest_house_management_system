from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import (
    BarProduct, BarSale, StockIntake, Room, Booking, Folio, Payment, log_action,
    ROLE_MANAGER, BOOKING_CHECKED_IN,
)
from app.decorators import roles_required

bar_bp = Blueprint("bar", __name__, url_prefix="/bar")


@bar_bp.route("/")
@login_required
def pos():
    products = BarProduct.query.order_by(BarProduct.category, BarProduct.name).all()
    occupied_rooms = Room.query.filter_by(status="occupied").all()
    low_stock = [p for p in products if p.stock_qty <= p.low_stock_threshold]
    return render_template("bar.html", products=products, occupied_rooms=occupied_rooms, low_stock=low_stock)


@bar_bp.route("/products/create", methods=["POST"])
@login_required
@roles_required(ROLE_MANAGER)
def create_product():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Product name required.", "danger")
        return redirect(url_for("bar.pos"))
    product = BarProduct(
        name=name,
        category=request.form.get("category", "drink"),
        cost_price=float(request.form.get("cost_price") or 0),
        sell_price=float(request.form.get("sell_price") or 0),
        stock_qty=int(request.form.get("stock_qty") or 0),
        low_stock_threshold=int(request.form.get("low_stock_threshold") or 5),
    )
    db.session.add(product)
    db.session.commit()
    log_action(current_user, "bar_product_create", f"Added product {name}")
    flash(f"{name} added to bar catalog.", "success")
    return redirect(url_for("bar.pos"))


@bar_bp.route("/sell", methods=["POST"])
@login_required
def sell():
    product = BarProduct.query.get_or_404(int(request.form.get("product_id")))
    qty = int(request.form.get("qty") or 1)
    if qty <= 0:
        flash("Quantity must be positive.", "danger")
        return redirect(url_for("bar.pos"))
    if product.stock_qty < qty:
        flash(f"Only {product.stock_qty} units of {product.name} left in stock.", "danger")
        return redirect(url_for("bar.pos"))

    charge_to_room = request.form.get("charge_to_room") == "on"
    room_id = request.form.get("room_id")
    total = round(product.sell_price * qty, 2)

    sale = BarSale(
        product_id=product.id,
        qty=qty,
        unit_price=product.sell_price,
        total=total,
        created_by_id=current_user.id,
    )

    if charge_to_room and room_id:
        room = Room.query.get_or_404(int(room_id))
        booking = Booking.query.filter_by(room_id=room.id, status=BOOKING_CHECKED_IN).first()
        if not booking or not booking.folio:
            flash("That room has no active folio to charge.", "danger")
            return redirect(url_for("bar.pos"))
        sale.room_id = room.id
        sale.booking_id = booking.id
        sale.charged_to_room = True
        booking.folio.bar_charge = (booking.folio.bar_charge or 0) + total
    else:
        sale.payment_method = request.form.get("payment_method", "cash")

    product.stock_qty -= qty
    db.session.add(sale)
    db.session.commit()
    log_action(current_user, "bar_sale", f"Sold {qty} x {product.name} (GH₵ {total})")
    flash(f"Sale recorded: {qty} x {product.name}.", "success")
    if product.stock_qty <= product.low_stock_threshold:
        flash(f"Low stock alert: {product.name} has only {product.stock_qty} left.", "warning")
    return redirect(url_for("bar.pos"))


@bar_bp.route("/stock-intake", methods=["POST"])
@login_required
@roles_required(ROLE_MANAGER)
def stock_intake():
    product = BarProduct.query.get_or_404(int(request.form.get("product_id")))
    qty = int(request.form.get("qty") or 0)
    if qty <= 0:
        flash("Enter a positive quantity received.", "danger")
        return redirect(url_for("bar.pos"))
    intake = StockIntake(
        product_id=product.id,
        qty=qty,
        cost_total=float(request.form.get("cost_total") or 0),
        supplier=request.form.get("supplier", ""),
        created_by_id=current_user.id,
    )
    product.stock_qty += qty
    db.session.add(intake)
    db.session.commit()
    log_action(current_user, "stock_intake", f"Received {qty} x {product.name}")
    flash(f"Stock updated: +{qty} {product.name}.", "success")
    return redirect(url_for("bar.pos"))


@bar_bp.route("/shift-bottle-count", methods=["POST"])
@login_required
def bottle_count_check():
    """End-of-shift: compare expected stock vs physical count for one product."""
    product = BarProduct.query.get_or_404(int(request.form.get("product_id")))
    actual = int(request.form.get("actual_count") or 0)
    variance = actual - product.stock_qty
    if variance != 0:
        flash(
            f"Variance detected for {product.name}: expected {product.stock_qty}, counted {actual} "
            f"({'short' if variance < 0 else 'over'} by {abs(variance)}).",
            "danger",
        )
        log_action(current_user, "bottle_count_variance", f"{product.name}: expected {product.stock_qty}, counted {actual}")
    else:
        flash(f"{product.name} count matches system stock.", "success")
    return redirect(url_for("bar.pos"))
