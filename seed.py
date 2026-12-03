"""
Optional: populate the database with sample rooms, staff, and bar products
so you can explore the system before going live.

Run with:  python seed.py
Safe to run once; re-running will skip items that already exist.
"""
from app import create_app, db
from app.models import Room, BarProduct, User, BusinessSettings, ALL_ROLES

app = create_app()

with app.app_context():
    settings = BusinessSettings.get()
    if not settings.guesthouse_name:
        settings.guesthouse_name = "Sunrise Guesthouse"
        db.session.commit()

    sample_rooms = [
        ("101", "Standard", 150, 70),
        ("102", "Standard", 150, 70),
        ("103", "Executive", 220, 100),
        ("201", "VIP", 350, 150),
        ("202", "Double", 260, 120),
    ]
    for number, category, overnight, short_stay in sample_rooms:
        if not Room.query.filter_by(number=number).first():
            db.session.add(Room(
                number=number, category=category,
                rate_overnight=overnight, rate_short_stay=short_stay,
                short_stay_duration_hours=3, extra_hour_fee=20,
                amenities="AC, TV, Hot water",
            ))

    sample_products = [
        ("Club Beer (bottle)", "drink", 8, 15, 48),
        ("Coca-Cola (can)", "drink", 3, 7, 60),
        ("Bottled Water (500ml)", "water", 1.5, 4, 100),
        ("Meat Pie", "snack", 4, 8, 20),
        ("Jollof Rice & Chicken", "meal", 15, 35, 15),
    ]
    for name, category, cost, sell, qty in sample_products:
        if not BarProduct.query.filter_by(name=name).first():
            db.session.add(BarProduct(
                name=name, category=category, cost_price=cost,
                sell_price=sell, stock_qty=qty, low_stock_threshold=10,
            ))

    sample_staff = [
        ("manager1", "Ama Manager", "manager"),
        ("reception1", "Kofi Receptionist", "receptionist"),
        ("bar1", "Yaw Bar Staff", "bar_staff"),
        ("clean1", "Esi Housekeeper", "housekeeper"),
    ]
    for username, full_name, role in sample_staff:
        if not User.query.filter_by(username=username).first() and role in ALL_ROLES:
            u = User(username=username, full_name=full_name, role=role)
            u.set_password("ChangeMe123")
            db.session.add(u)

    db.session.commit()
    print("Seed data loaded. Demo staff passwords are 'ChangeMe123' — change them after login.")
