import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from flask_migrate import Migrate

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
migrate = Migrate()


def create_app(config_object="app.config.Config"):
    app = Flask(__name__)
    app.config.from_object(config_object)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)

    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.rooms import rooms_bp
    from app.routes.bookings import bookings_bp
    from app.routes.guests import guests_bp
    from app.routes.bar import bar_bp
    from app.routes.expenses import expenses_bp
    from app.routes.shift import shift_bp
    from app.routes.reports import reports_bp
    from app.routes.settings import settings_bp
    from app.routes.uploads import uploads_bp
    from app.routes.help import help_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(rooms_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(guests_bp)
    app.register_blueprint(bar_bp)
    app.register_blueprint(expenses_bp)
    app.register_blueprint(shift_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(uploads_bp)
    app.register_blueprint(help_bp)

    from app.utils import register_template_helpers
    register_template_helpers(app)

    with app.app_context():
        db.create_all()
        from app.utils import ensure_bootstrap_admin
        ensure_bootstrap_admin()

    return app
