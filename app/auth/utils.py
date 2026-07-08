import functools

from flask import session, g, redirect, url_for, request, flash, abort

from ..models import get_user_by_id

ROLE_HIERARCHY = {"usuario": 0, "moderador": 1, "admin": 2}


def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = get_user_by_id(user_id) if user_id else None


def current_user():
    return getattr(g, "user", None)


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            flash("Você precisa entrar para acessar esta página.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def roles_required(*roles):
    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            user = g.get("user")
            if user is None:
                flash("Você precisa entrar para acessar esta página.", "warning")
                return redirect(url_for("auth.login", next=request.path))
            if user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def has_min_role(user, role):
    if not user:
        return False
    return ROLE_HIERARCHY.get(user["role"], 0) >= ROLE_HIERARCHY.get(role, 99)


def owner_or_staff(grupo, user):
    if not user:
        return False
    if user["role"] in ("admin", "moderador"):
        return True
    return grupo["dono_id"] == user["id"]
