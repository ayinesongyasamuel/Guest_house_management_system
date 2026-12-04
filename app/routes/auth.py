from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User, ROLE_OWNER, ALL_ROLES, log_action
from app.decorators import roles_required

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and user.is_active_account and user.check_password(password):
            login_user(user)
            log_action(user, "login", f"{user.username} logged in")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard.index"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")
from app.notifications import send_email, send_sms
 
@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        user = User.query.filter_by(username=username).first()
        generic_msg = "If that account exists with a phone/email on file, a code has been sent."
 
        if user and (user.email or user.phone):
            code = user.generate_reset_code()
            db.session.commit()
            sent = False
            if user.email and send_email(user.email, "Password Reset Code",
                    f"Your reset code is: {code}\nExpires in 15 minutes."):
                sent = True
            if user.phone and send_sms(user.phone,
                    f"Your guesthouse app reset code is {code}. Expires in 15 min."):
                sent = True
            log_action(user, "password_reset_requested", f"Reset code sent to {user.username}")
            if not sent:
                flash("Could not send the code — check email/SMS setup.", "danger")
                return redirect(url_for("auth.forgot_password"))
 
        flash(generic_msg, "info")
        return redirect(url_for("auth.reset_password", username=username))
 
    return render_template("forgot_password.html")
 
 
@auth_bp.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    username = request.args.get("username", "") or request.form.get("username", "")
 
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        new_pw = request.form.get("new_password", "")
        confirm_pw = request.form.get("confirm_password", "")
        user = User.query.filter_by(username=username).first()
 
        if not user or not user.verify_reset_code(code):
            flash("Invalid or expired reset code.", "danger")
            return redirect(url_for("auth.reset_password", username=username))
        if len(new_pw) < 8:
            flash("New password must be at least 8 characters.", "danger")
            return redirect(url_for("auth.reset_password", username=username))
        if new_pw != confirm_pw:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("auth.reset_password", username=username))
 
        user.set_password(new_pw)
        user.clear_reset_code()
        db.session.commit()
        log_action(user, "password_reset", f"{user.username} reset their password")
        flash("Password reset. Please log in.", "success")
        return redirect(url_for("auth.login"))
 
    return render_template("reset_password.html", username=username)


@auth_bp.route("/logout")
@login_required
def logout():
    log_action(current_user, "logout", f"{current_user.username} logged out")
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/account/password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        current_pw = request.form.get("current_password", "")
        new_pw = request.form.get("new_password", "")
        confirm_pw = request.form.get("confirm_password", "")
        if not current_user.check_password(current_pw):
            flash("Current password is incorrect.", "danger")
        elif len(new_pw) < 8:
            flash("New password must be at least 8 characters.", "danger")
        elif new_pw != confirm_pw:
            flash("New passwords do not match.", "danger")
        else:
            current_user.set_password(new_pw)
            db.session.commit()
            log_action(current_user, "password_change", "Password changed")
            flash("Password updated successfully.", "success")
            return redirect(url_for("dashboard.index"))
    return render_template("change_password.html")


@auth_bp.route("/users")
@login_required
@roles_required()  # owner only
def user_list():
    users = User.query.order_by(User.created_at).all()
    return render_template("users.html", users=users, roles=ALL_ROLES)


@auth_bp.route("/users/create", methods=["POST"])
@login_required
@roles_required()  # owner only
def user_create():
    email = request.form.get("email", "").strip()
    phone = request.form.get("phone", "").strip()
    username = request.form.get("username", "").strip().lower()
    full_name = request.form.get("full_name", "").strip()
    role = request.form.get("role")
    password = request.form.get("password", "")
    if not username or not full_name or role not in ALL_ROLES or len(password) < 8:
        flash("Please fill all fields; password needs 8+ characters.", "danger")
        return redirect(url_for("auth.user_list"))
    if User.query.filter_by(username=username).first():
        flash("That username already exists.", "danger")
        return redirect(url_for("auth.user_list"))
    user = User(username=username, full_name=full_name, role=role, email=email or None, phone=phone or None)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    log_action(current_user, "user_create", f"Created user {username} ({role})")
    flash(f"Staff account '{username}' created.", "success")
    return redirect(url_for("auth.user_list"))


@auth_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required
@roles_required()  # owner only
def user_toggle(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot disable your own account.", "danger")
        return redirect(url_for("auth.user_list"))
    user.is_active_account = not user.is_active_account
    db.session.commit()
    log_action(current_user, "user_toggle", f"{'Enabled' if user.is_active_account else 'Disabled'} {user.username}")
    flash(f"{user.username} is now {'active' if user.is_active_account else 'disabled'}.", "info")
    return redirect(url_for("auth.user_list"))
