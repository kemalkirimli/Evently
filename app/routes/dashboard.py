from flask import Blueprint, current_app, render_template, session

from app.auth.decorators import login_required, role_required
from app.db import Database
from app.models import Role
from app.repositories.event_repository import EventRepository
from app.repositories.registration_repository import RegistrationRepository

bp = Blueprint("dashboard", __name__)


def _database() -> Database:
    """Return the database instance configured for the current app."""
    database = current_app.extensions.get("evently_db")
    if database is None:
        database = Database(current_app.config["DATABASE"])
    return database


@bp.get("/dashboard")
@login_required
@role_required(Role.STUDENT)
def student():
    """Show all events the logged-in student is registered for."""
    database = _database()
    EventRepository(database).complete_past_events()
    registrations = RegistrationRepository(database)
    events = registrations.find_by_student(session["user_id"])
    return render_template("dashboard/student.html", events=events)


@bp.get("/organizer/dashboard")
@login_required
@role_required(Role.ORGANIZER)
def organizer():
    """Show the organizer's events and their participant details."""
    database = _database()
    event_repository = EventRepository(database)
    event_repository.complete_past_events()
    events = event_repository.find_by_organizer(session["user_id"])
    registrations = RegistrationRepository(database)
    participants_by_event = {
        event.event_id: registrations.find_participants(event.event_id)
        for event in events
    }
    return render_template(
        "dashboard/organizer.html",
        events=events,
        participants_by_event=participants_by_event,
    )
