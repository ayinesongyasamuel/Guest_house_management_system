from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user


def roles_required(*roles):
    """Restrict a view to the given roles. Owner always has access."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role == "owner" or current_user.role in roles:
                return view_func(*args, **kwargs)
            flash("You don't have permission to do that.", "danger")
            return abort(403)
        return wrapped
    return decorator


def owner_only(view_func):
    return roles_required()(view_func)  # only owner bypasses; empty roles tuple = owner-only
