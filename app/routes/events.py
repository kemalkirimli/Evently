from flask import Blueprint, current_app, render_template, request, session

from app.db import Database
from app.models import Category, Role
from app.repositories.event_repository import EventRepository
from app.repositories.registration_repository import RegistrationRepository
from app.services.event_service import EventService

bp = Blueprint("events", __name__)


def _database() -> Database:
    database = current_app.extensions.get("evently_db")
    if database is None:
        database = Database(current_app.config["DATABASE"])
    return database


def _event_service() -> EventService:
    return EventService(EventRepository(_database()))


@bp.get("/")
def index():
    """Render the public event listing with optional search filters."""
    keyword = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    event_date = request.args.get("date", "").strip()

    events = _event_service().list_events(
        keyword=keyword or None,
        category=category or None,
        date=event_date or None,
    )
    return render_template(
        "events/index.html",
        events=events,
        categories=Category,
        keyword=keyword,
        category=category,
        date=event_date,
    )


@bp.get("/events/<int:event_id>")
def detail(event_id: int):
    """Render the public detail page for an event."""
    event = _event_service().get_event(event_id)
    user_id = session.get("user_id")
    is_registered = (
        session.get("role") == Role.STUDENT.value
        and user_id is not None
        and RegistrationRepository(_database()).exists(user_id, event_id)
    )
    return render_template(
        "events/detail.html",
        event=event,
        is_registered=is_registered,
    )
