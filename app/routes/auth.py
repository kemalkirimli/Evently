from urllib.parse import urlsplit

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.auth.decorators import login_required
from app.db import Database
from app.errors import ValidationError
from app.models import Role
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService

bp = Blueprint("auth", __name__)


def _users() -> UserRepository:
    database = current_app.extensions.get("evently_db")
    if database is None:
        database = Database(current_app.config["DATABASE"])
    return UserRepository(database)


def _auth_service() -> AuthService:
    return AuthService(_users())


@bp.before_app_request
def load_current_user():
    """Load the logged-in user and drop sessions whose user is gone."""
    user_id = session.get("user_id")
    g.current_user = None if user_id is None else _users().find_by_id(user_id)
    # The account can disappear, e.g. when seed.py resets the database.
    if user_id is not None and g.current_user is None:
        session.clear()


@bp.app_context_processor
def inject_current_user():
    return {"current_user": g.get("current_user")}


def _safe_next_url(candidate):
    if not candidate or not candidate.startswith("/"):
        return None
    if candidate.startswith("//") or "\\" in candidate:
        return None

    parsed = urlsplit(candidate)
    if parsed.scheme or parsed.netloc:
        return None
    return candidate


def _dashboard_url(role: Role) -> str:
    if role == Role.ORGANIZER:
        endpoint = "dashboard.organizer"
        fallback = "/organizer/dashboard"
    else:
        endpoint = "dashboard.student"
        fallback = "/dashboard"

    if endpoint in current_app.view_functions:
        return url_for(endpoint)
    return fallback


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template(
            "auth/register.html",
            errors={},
            form_data={},
        )

    form_data = {
        "name": request.form.get("name", ""),
        "email": request.form.get("email", "").strip(),
        "role": request.form.get("role", ""),
    }
    try:
        _auth_service().register_user(
            name=form_data["name"],
            email=form_data["email"],
            password=request.form.get("password", ""),
            role=form_data["role"],
        )
    except ValidationError as error:
        flash(error.to_flash(), "error")
        return render_template(
            "auth/register.html",
            errors=error.errors,
            form_data=form_data,
        ), error.http_status

    flash("Account created successfully. Please log in.", "success")
    return redirect(url_for("auth.login"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    next_url = request.args.get("next", "")
    if request.method == "GET":
        return render_template(
            "auth/login.html",
            next_url=next_url,
            form_data={},
        )

    next_url = request.form.get("next") or next_url
    email = request.form.get("email", "").strip()
    user = _auth_service().authenticate(
        email=email,
        password=request.form.get("password", ""),
    )
    if user is None:
        flash("Invalid credentials", "error")
        return render_template(
            "auth/login.html",
            next_url=next_url,
            form_data={"email": email},
        ), 401

    session.clear()
    session["user_id"] = user.user_id
    session["role"] = user.role.value
    flash("Login successful.", "success")

    return redirect(_safe_next_url(next_url) or _dashboard_url(user.role))


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("events.index"))
