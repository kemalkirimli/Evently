from flask import Blueprint, current_app, flash, redirect, session, url_for

from app.auth.decorators import login_required, role_required
from app.db import Database
from app.models import Role
from app.repositories.event_repository import EventRepository
from app.repositories.registration_repository import RegistrationRepository
from app.services.registration_service import RegistrationService

bp = Blueprint("registrations", __name__)


def _registration_service() -> RegistrationService:
    database = current_app.extensions.get("evently_db")
    if database is None:
        database = Database(current_app.config["DATABASE"])
    return RegistrationService(
        db=database,
        events=EventRepository(database),
        registrations=RegistrationRepository(database),
    )


def _student_dashboard_url() -> str:
    endpoint = "dashboard.student"
    if endpoint in current_app.view_functions:
        return url_for(endpoint)
    return "/dashboard"


@bp.post("/events/<int:event_id>/register")
@login_required
@role_required(Role.STUDENT)
def register(event_id: int):
    """Register the logged-in student for an event."""
    _registration_service().register(
        user_id=session["user_id"],
        event_id=event_id,
    )
    flash("Registration successful.", "success")
    return redirect(url_for("events.detail", event_id=event_id))


@bp.post("/registrations/<int:registration_id>/cancel")
@login_required
@role_required(Role.STUDENT)
def cancel(registration_id: int):
    """Cancel the logged-in student's own registration."""
    _registration_service().cancel(
        user_id=session["user_id"],
        registration_id=registration_id,
    )
    flash("Registration canceled.", "success")
    return redirect(_student_dashboard_url())
