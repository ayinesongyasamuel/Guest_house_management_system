from datetime import datetime, timedelta
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------
ROLE_OWNER = "owner"          # Owner/Admin - full control
ROLE_MANAGER = "manager"      # Operations + reports
ROLE_RECEPTIONIST = "receptionist"  # Bookings & check-ins only
ROLE_BAR = "bar_staff"        # POS only
ROLE_HOUSEKEEPER = "housekeeper"    # Room cleaning updates only

ALL_ROLES = [ROLE_OWNER, ROLE_MANAGER, ROLE_RECEPTIONIST, ROLE_BAR, ROLE_HOUSEKEEPER]

ROOM_STATUS_AVAILABLE = "available"
ROOM_STATUS_OCCUPIED = "occupied"
ROOM_STATUS_RESERVED = "reserved"
ROOM_STATUS_DIRTY = "dirty"
ROOM_STATUS_MAINTENANCE = "maintenance"

BOOKING_CONFIRMED = "confirmed"
BOOKING_CHECKED_IN = "checked_in"
BOOKING_CHECKED_OUT = "checked_out"
BOOKING_NO_SHOW = "no_show"
BOOKING_CANCELLED = "cancelled"

PAY_CASH = "cash"
PAY_MOMO = "momo"
PAY_BANK = "bank_transfer"
PAY_CARD = "card"
PAY_CORPORATE = "corporate_credit"


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(128), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(32), nullable=False, default=ROLE_RECEPTIONIST)
    is_active_account = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    email = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(32), nullable=True)
    reset_token = db.Column(db.String(10), nullable=True)
    reset_token_expires_at = db.Column(db.DateTime, nullable=True)

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)
    def generate_reset_code(self):
        import random
        code = f"{random.randint(0, 999999):06d}"
        self.reset_token = code
        self.reset_token_expires_at = datetime.utcnow() + timedelta(minutes=15)
        return code
    
    def verify_reset_code(self, code):
        if not self.reset_token or not self.reset_token_expires_at:
            return False
        if datetime.utcnow() > self.reset_token_expires_at:
            return False
        return self.reset_token == code
 
    def clear_reset_code(self):
        self.reset_token = None
        self.reset_token_expires_at = None


    @property
    def is_active(self):
        return self.is_active_account

    def has_role(self, *roles):
        return self.role in roles

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


class BusinessSettings(db.Model):
    """Singleton-style table (row id=1) for guesthouse profile."""
    __tablename__ = "business_settings"
    id = db.Column(db.Integer, primary_key=True)
    guesthouse_name = db.Column(db.String(128), default="")
    logo_path = db.Column(db.String(255), default="")
    phone_number = db.Column(db.String(32), default="")
    address = db.Column(db.String(255), default="")
    wifi_password = db.Column(db.String(64), default="")
    receipt_footer = db.Column(db.String(255), default="Thank you for staying with us!")
    tax_percent = db.Column(db.Float, default=0.0)
    is_setup_complete = db.Column(db.Boolean, default=False)

    @staticmethod
    def get():
        settings = BusinessSettings.query.get(1)
        if not settings:
            settings = BusinessSettings(id=1)
            db.session.add(settings)
            db.session.commit()
        return settings


class Room(db.Model):
    __tablename__ = "rooms"
    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.String(16), unique=True, nullable=False)
    category = db.Column(db.String(32), nullable=False, default="Standard")  # Standard/Executive/VIP/Double
    rate_overnight = db.Column(db.Float, nullable=False, default=0.0)
    rate_short_stay = db.Column(db.Float, nullable=False, default=0.0)
    short_stay_duration_hours = db.Column(db.Integer, default=3)
    extra_hour_fee = db.Column(db.Float, default=0.0)
    amenities = db.Column(db.String(255), default="")  # comma separated
    status = db.Column(db.String(20), default=ROOM_STATUS_AVAILABLE)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    bookings = db.relationship("Booking", backref="room", lazy=True)
    maintenance_logs = db.relationship("MaintenanceLog", backref="room", lazy=True)


class Guest(db.Model):
    __tablename__ = "guests"
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(128), nullable=False)
    phone = db.Column(db.String(32), nullable=False, index=True)
    id_type = db.Column(db.String(32), default="")  # Ghana Card / Passport / Driver's License
    id_number = db.Column(db.String(64), default="")
    photo_path = db.Column(db.String(255), default="")
    vehicle_plate = db.Column(db.String(32), default="")
    emergency_contact = db.Column(db.String(64), default="")
    vip = db.Column(db.Boolean, default=False)
    blacklisted = db.Column(db.Boolean, default=False)
    blacklist_reason = db.Column(db.String(255), default="")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    bookings = db.relationship("Booking", backref="guest", lazy=True)


class Booking(db.Model):
    __tablename__ = "bookings"
    id = db.Column(db.Integer, primary_key=True)
    guest_id = db.Column(db.Integer, db.ForeignKey("guests.id"), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"), nullable=False)
    stay_type = db.Column(db.String(16), default="overnight")  # overnight / short_stay
    check_in_date = db.Column(db.DateTime, nullable=True)
    check_out_date = db.Column(db.DateTime, nullable=True)
    actual_check_in = db.Column(db.DateTime, nullable=True)
    actual_check_out = db.Column(db.DateTime, nullable=True)
    num_guests = db.Column(db.Integer, default=1)
    agreed_rate = db.Column(db.Float, default=0.0)
    deposit_paid = db.Column(db.Float, default=0.0)
    deposit_method = db.Column(db.String(24), default=PAY_CASH)
    balance_due = db.Column(db.Float, default=0.0)
    source = db.Column(db.String(24), default="walk_in")  # walk_in/phone/whatsapp/corporate/online
    status = db.Column(db.String(20), default=BOOKING_CONFIRMED)
    cancellation_reason = db.Column(db.String(255), default="")
    discount_amount = db.Column(db.Float, default=0.0)
    discount_approved_by = db.Column(db.String(64), default="")
    corporate_account = db.Column(db.String(128), default="")
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    folio = db.relationship("Folio", backref="booking", uselist=False, cascade="all, delete-orphan")
    bar_sales = db.relationship("BarSale", backref="booking", lazy=True)

    def overstay_hours(self):
        if self.status != BOOKING_CHECKED_IN or not self.check_out_date:
            return 0
        now = datetime.utcnow()
        if now <= self.check_out_date:
            return 0
        delta = now - self.check_out_date
        return round(delta.total_seconds() / 3600, 1)


class Folio(db.Model):
    """Unified bill per booking: room + bar + fees - payments."""
    __tablename__ = "folios"
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=False)
    room_charge = db.Column(db.Float, default=0.0)
    overstay_fee = db.Column(db.Float, default=0.0)
    bar_charge = db.Column(db.Float, default=0.0)
    laundry_charge = db.Column(db.Float, default=0.0)
    damage_fee = db.Column(db.Float, default=0.0)
    discount = db.Column(db.Float, default=0.0)
    total_paid = db.Column(db.Float, default=0.0)
    receipt_number = db.Column(db.String(32), unique=True, nullable=True)
    status = db.Column(db.String(20), default="open")  # open / settled / corporate_pending
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    payments = db.relationship("Payment", backref="folio", lazy=True)

    @property
    def total_due(self):
        return round(
            (self.room_charge or 0) + (self.overstay_fee or 0) + (self.bar_charge or 0)
            + (self.laundry_charge or 0) + (self.damage_fee or 0) - (self.discount or 0),
            2,
        )

    @property
    def balance(self):
        return round(self.total_due - (self.total_paid or 0), 2)


class Payment(db.Model):
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    folio_id = db.Column(db.Integer, db.ForeignKey("folios.id"), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    method = db.Column(db.String(24), default=PAY_CASH)
    reference = db.Column(db.String(64), default="")  # transaction ref for digital payments
    received_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class BarProduct(db.Model):
    __tablename__ = "bar_products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    category = db.Column(db.String(32), default="drink")  # drink/water/snack/meal
    cost_price = db.Column(db.Float, default=0.0)
    sell_price = db.Column(db.Float, nullable=False, default=0.0)
    stock_qty = db.Column(db.Integer, default=0)
    low_stock_threshold = db.Column(db.Integer, default=5)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    sales = db.relationship("BarSale", backref="product", lazy=True)


class BarSale(db.Model):
    __tablename__ = "bar_sales"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("bar_products.id"), nullable=False)
    qty = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    total = db.Column(db.Float, nullable=False, default=0.0)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"), nullable=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=True)
    payment_method = db.Column(db.String(24), default="")  # blank if charged to room folio
    charged_to_room = db.Column(db.Boolean, default=False)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class StockIntake(db.Model):
    """Log of incoming crates/cartons for bar inventory."""
    __tablename__ = "stock_intakes"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("bar_products.id"), nullable=False)
    qty = db.Column(db.Integer, nullable=False)
    cost_total = db.Column(db.Float, default=0.0)
    supplier = db.Column(db.String(128), default="")
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    product = db.relationship("BarProduct")


class MaintenanceLog(db.Model):
    __tablename__ = "maintenance_logs"
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"), nullable=False)
    issue = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), default="open")  # open/in_progress/fixed
    cost = db.Column(db.Float, default=0.0)
    reported_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime, nullable=True)


class Expense(db.Model):
    __tablename__ = "expenses"
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(64), nullable=False)  # Fuel/Electricity/Water/...
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(255), default="")
    receipt_photo_path = db.Column(db.String(255), default="")
    expense_date = db.Column(db.Date, default=datetime.utcnow)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ShiftReport(db.Model):
    __tablename__ = "shift_reports"
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    shift_start = db.Column(db.DateTime, nullable=False)
    shift_end = db.Column(db.DateTime, nullable=True)
    cash_total = db.Column(db.Float, default=0.0)
    momo_total = db.Column(db.Float, default=0.0)
    occupied_rooms_count = db.Column(db.Integer, default=0)
    unpaid_balance_total = db.Column(db.Float, default=0.0)
    bar_sales_total = db.Column(db.Float, default=0.0)
    expected_bottle_count = db.Column(db.Integer, nullable=True)
    actual_bottle_count = db.Column(db.Integer, nullable=True)
    variance_notes = db.Column(db.String(255), default="")
    signed_off_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    staff = db.relationship("User", foreign_keys=[staff_id])
    signed_off_by = db.relationship("User", foreign_keys=[signed_off_by_id])


class AuditLog(db.Model):
    """Immutable audit trail - no update/delete routes expose this table."""
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(64), nullable=False)
    details = db.Column(db.String(500), default="")
    ip_address = db.Column(db.String(64), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User")


def log_action(user, action, details=""):
    from flask import request
    entry = AuditLog(
        user_id=user.id if user else None,
        action=action,
        details=details,
        ip_address=request.remote_addr if request else "",
    )
    db.session.add(entry)
    db.session.commit()
