from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.auth.decorators import login_required, role_required
from app.db import Database
from app.errors import (
    EventNotActiveError,
    PermissionDeniedError,
    ValidationError,
)
from app.models import Category, Role
from app.repositories.event_repository import EventRepository
from app.repositories.registration_repository import RegistrationRepository
from app.services.event_service import EventService

bp = Blueprint("events", __name__)
_EVENT_FORM_FIELDS = (
    "title",
    "category",
    "description",
    "date",
    "location",
    "capacity",
)


def _database() -> Database:
    database = current_app.extensions.get("evently_db")
    if database is None:
        database = Database(current_app.config["DATABASE"])
    return database


def _event_service() -> EventService:
    database = _database()
    return EventService(
        EventRepository(database),
        RegistrationRepository(database),
    )


def _event_form_data() -> dict:
    """Read the event form's fields while preserving submitted values."""
    return {
        field: request.form.get(field, "") for field in _EVENT_FORM_FIELDS
    }


def _event_form_values(event=None) -> dict:
    if event is None:
        return {field: "" for field in _EVENT_FORM_FIELDS}
    return {
        "title": event.title,
        "category": event.category.value,
        "description": event.description,
        "date": event.date.replace(" ", "T", 1),
        "location": event.location,
        "capacity": str(event.capacity),
    }


def _render_event_form(event=None, form_data=None, errors=None):
    """Render the shared organizer form using the auth form context pattern."""
    return render_template(
        "organizer/event_form.html",
        event=event,
        categories=Category,
        form_data=form_data or _event_form_values(event),
        errors=errors or {},
    )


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


@bp.route("/organizer/events/new", methods=["GET", "POST"])
@login_required
@role_required(Role.ORGANIZER)
def create():
    """Show the create form or create an event for the logged-in organizer."""
    service = _event_service()
    if request.method == "GET":
        return _render_event_form()

    form_data = _event_form_data()
    try:
        service.create_event(session["user_id"], form_data)
    except ValidationError as error:
        return _render_event_form(
            form_data=form_data,
            errors=error.errors,
        ), error.http_status

    flash("Event created successfully.", "success")
    return redirect(url_for("dashboard.organizer"))


@bp.route("/organizer/events/<int:event_id>/edit", methods=["GET", "POST"])
@login_required
@role_required(Role.ORGANIZER)
def edit(event_id: int):
    """Show or submit the edit form for an event owned by this organizer."""
    service = _event_service()
    try:
        event = service.get_editable_event(session["user_id"], event_id)
    except PermissionDeniedError as error:
        abort(error.http_status)
    except EventNotActiveError as error:
        flash(error.to_flash(), "error")
        return redirect(url_for("dashboard.organizer"))

    if request.method == "GET":
        return _render_event_form(event=event)

    form_data = _event_form_data()
    try:
        service.update_event(session["user_id"], event_id, form_data)
    except ValidationError as error:
        return _render_event_form(
            event=event,
            form_data=form_data,
            errors=error.errors,
        ), error.http_status
    except PermissionDeniedError as error:
        abort(error.http_status)
    except EventNotActiveError as error:
        flash(error.to_flash(), "error")
        return redirect(url_for("dashboard.organizer"))

    flash("Event updated successfully.", "success")
    return redirect(url_for("dashboard.organizer"))


@bp.post("/organizer/events/<int:event_id>/cancel")
@login_required
@role_required(Role.ORGANIZER)
def cancel(event_id: int):
    """Cancel an event owned by the logged-in organizer."""
    try:
        _event_service().cancel_event(session["user_id"], event_id)
    except PermissionDeniedError as error:
        abort(error.http_status)
    except EventNotActiveError as error:
        flash(error.to_flash(), "error")
        return redirect(url_for("dashboard.organizer"))

    flash("Event canceled successfully.", "success")
    return redirect(url_for("dashboard.organizer"))


@bp.get("/organizer/events/<int:event_id>/participants")
@login_required
@role_required(Role.ORGANIZER)
def participants(event_id: int):
    """Show the participant list to the organizer who owns the event."""
    service = _event_service()
    organizer_id = session["user_id"]
    try:
        event = service.get_owned_event(organizer_id, event_id)
        participant_rows = service.get_participants(organizer_id, event_id)
    except PermissionDeniedError as error:
        abort(error.http_status)

    response = current_app.make_response(render_template(
        "organizer/participants.html",
        event=event,
        participants=participant_rows,
    ))
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/organizer/events/<int:event_id>/participants.csv")
@login_required
@role_required(Role.ORGANIZER)
def participants_csv(event_id: int):
    """Download an owned event's participant list as a CSV attachment."""
    try:
        csv_content = _event_service().export_participants_csv(
            session["user_id"], event_id
        )
    except PermissionDeniedError as error:
        abort(error.http_status)

    # Excel needs the BOM to read Turkish characters as UTF-8.
    return Response(
        "\ufeff" + csv_content,
        mimetype="text/csv",
        headers={
            "Content-Disposition": (
                f'attachment; filename="event-{event_id}-participants.csv"'
            ),
            "Cache-Control": "no-store",
        },
    )
