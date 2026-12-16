import csv
import io
from datetime import datetime
from typing import Mapping, Optional, Union

from ..errors import (
    EventNotActiveError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from ..models import Category, Event, EventStatus
from ..repositories.event_repository import EventRepository
from ..repositories.registration_repository import RegistrationRepository

# Very large numbers do not fit in SQLite and crash the insert
MAX_CAPACITY = 100_000


class EventService:
    """Handle event discovery and organizer event management."""

    def __init__(
        self,
        events: EventRepository,
        registrations: Optional[RegistrationRepository] = None,
    ):
        self.events = events
        # Keep the one-argument constructor used by the public event routes
        # compatible while sharing the repository required by management.
        self.registrations = registrations or RegistrationRepository(events.db)

    def list_events(
        self,
        keyword: Optional[str] = None,
        category: Optional[Union[Category, str]] = None,
        date: Optional[str] = None,
    ) -> list[Event]:
        """Return upcoming active events matching the requested filters."""
        self.events.complete_past_events()
        normalized_keyword = self._normalize_text_filter(keyword)
        normalized_date = self._normalize_text_filter(date)
        normalized_category = self._normalize_category(category)

        # EventRepository applies the ACTIVE and upcoming-date constraints,
        # the parameterized filters, and ascending date ordering in SQL.
        return self.events.search(
            keyword=normalized_keyword,
            category=normalized_category,
            date=normalized_date,
        )

    def get_event(self, event_id: int) -> Event:
        """Return one event or raise the shared domain not-found error."""
        with self.events.db.transaction() as conn:
            self.events.complete_past_events(conn=conn)
            event = self.events.find_by_id(event_id, conn=conn)
        if event is None:
            raise NotFoundError("Event not found.")
        return event

    def get_owned_event(self, organizer_id: int, event_id: int) -> Event:
        """Return an event only when it belongs to the requesting organizer."""
        event = self.get_event(event_id)
        self._assert_owner(event, organizer_id)
        return event

    def get_editable_event(self, organizer_id: int, event_id: int) -> Event:
        """Return an owned event only while it is in the active state."""
        event = self.get_owned_event(organizer_id, event_id)
        self._assert_editable(event)
        return event

    def create_event(self, organizer_id: int, data: Mapping) -> Event:
        """Validate and save an event owned by the given organizer."""
        values = self._validate(data)
        event = Event(
            title=values["title"],
            category=values["category"],
            description=values["description"],
            date=values["date"],
            location=values["location"],
            capacity=values["capacity"],
            organizer_id=organizer_id,
            status=EventStatus.ACTIVE,
        )

        with self.events.db.transaction() as conn:
            event.event_id = self.events.insert(event, conn=conn)
        return event

    def update_event(
        self,
        organizer_id: int,
        event_id: int,
        data: Mapping,
    ) -> Event:
        """Update an owned event; capacity must cover its signups."""
        inactive_error = None
        with self.events.db.transaction() as conn:
            self.events.complete_past_events(conn=conn)
            event = self.events.find_by_id(event_id, conn=conn)
            if event is None:
                raise NotFoundError("Event not found.")
            self._assert_owner(event, organizer_id)

            if not event.is_active():
                # Defer raising until after COMMIT so an elapsed ACTIVE event
                # remains persisted as COMPLETED.
                inactive_error = EventNotActiveError(
                    "Only active events can be edited."
                )
            else:
                values = self._validate(data)
                registration_count = self.registrations.count_by_event(
                    event_id,
                    conn=conn,
                )
                if values["capacity"] < registration_count:
                    raise ValidationError({
                        "capacity": (
                            "Capacity cannot be lower than registered "
                            "participants."
                        )
                    })

                event.title = values["title"]
                event.category = values["category"]
                event.description = values["description"]
                event.date = values["date"]
                event.location = values["location"]
                event.capacity = values["capacity"]
                if not self.events.update(event, conn=conn):
                    raise NotFoundError("Event not found.")

        if inactive_error is not None:
            raise inactive_error

        return self.get_event(event_id)

    def cancel_event(self, organizer_id: int, event_id: int) -> None:
        """Cancel an owned active event so it can no longer accept signups."""
        inactive_error = None
        with self.events.db.transaction() as conn:
            self.events.complete_past_events(conn=conn)
            event = self.events.find_by_id(event_id, conn=conn)
            if event is None:
                raise NotFoundError("Event not found.")
            self._assert_owner(event, organizer_id)

            if event.status == EventStatus.CANCELED:
                return
            if event.status != EventStatus.ACTIVE:
                # Commit the date-based transition before reporting that a
                # completed event can no longer be canceled.
                inactive_error = EventNotActiveError()
            else:
                if not self.events.set_status(
                    event_id,
                    EventStatus.CANCELED,
                    conn=conn,
                ):
                    raise NotFoundError("Event not found.")

        if inactive_error is not None:
            raise inactive_error

    def get_participants(self, organizer_id: int, event_id: int) -> list[dict]:
        """Return participant details only to the event's organizer."""
        self.get_owned_event(organizer_id, event_id)
        return self.registrations.find_participants(event_id)

    def export_participants_csv(self, organizer_id: int, event_id: int) -> str:
        """Build a CSV containing an owned event's participant details."""
        participants = self.get_participants(organizer_id, event_id)
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(("name", "email", "registration_time"))
        writer.writerows(
            (
                self._escape_formula(participant["name"]),
                self._escape_formula(participant["email"]),
                participant["registration_time"],
            )
            for participant in participants
        )
        return output.getvalue()

    @staticmethod
    def _escape_formula(value: str) -> str:
        # Spreadsheet apps run cells that start with these as formulas.
        if value.startswith(("=", "+", "-", "@")):
            return f"'{value}"
        return value

    @staticmethod
    def _normalize_text_filter(value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None

    @staticmethod
    def _normalize_category(
        category: Optional[Union[Category, str]],
    ) -> Optional[Union[Category, str]]:
        if isinstance(category, str):
            normalized = category.strip().upper()
            return normalized or None
        return category

    @staticmethod
    def _assert_owner(event: Event, organizer_id: int) -> None:
        if event.organizer_id != organizer_id:
            raise PermissionDeniedError(
                "You do not have permission to manage this event."
            )

    @staticmethod
    def _assert_editable(event: Event) -> None:
        if not event.is_active():
            raise EventNotActiveError("Only active events can be edited.")

    @staticmethod
    def _validate(data: Mapping) -> dict:
        """Normalize submitted event values and report field-level errors."""
        errors = {}
        if not isinstance(data, Mapping):
            raise ValidationError({"event": "Event details are required."})

        values = {}
        for field in ("title", "description", "date", "location"):
            raw_value = data.get(field)
            if not isinstance(raw_value, str) or not raw_value.strip():
                errors[field] = f"{field.capitalize()} is required."
            else:
                values[field] = raw_value.strip()

        raw_category = data.get("category")
        if isinstance(raw_category, Category):
            values["category"] = raw_category
        elif isinstance(raw_category, str) and raw_category.strip():
            try:
                values["category"] = Category(raw_category.strip().upper())
            except ValueError:
                errors["category"] = "Choose a valid category."
        else:
            errors["category"] = "Category is required."

        raw_capacity = data.get("capacity")
        try:
            if isinstance(raw_capacity, bool):
                raise ValueError
            if isinstance(raw_capacity, int):
                capacity = raw_capacity
            elif isinstance(raw_capacity, str):
                capacity = int(raw_capacity.strip())
            else:
                raise ValueError
        except (TypeError, ValueError):
            errors["capacity"] = "Capacity must be a positive integer."
        else:
            if capacity < 1:
                errors["capacity"] = "Capacity must be at least 1."
            elif capacity > MAX_CAPACITY:
                errors["capacity"] = (
                    f"Capacity cannot be more than {MAX_CAPACITY}."
                )
            else:
                values["capacity"] = capacity

        if "date" in values:
            normalized_date = values["date"].replace("T", " ", 1)
            try:
                # The organizer form uses datetime-local; a date without a
                # time is ambiguous for expiry and registration checks.
                if len(normalized_date) == 10:
                    raise ValueError
                parsed_datetime = datetime.fromisoformat(normalized_date)
                if parsed_datetime.tzinfo is not None:
                    raise ValueError
            except ValueError:
                errors["date"] = "Enter a valid date and time."
            else:
                if parsed_datetime <= datetime.now():
                    errors["date"] = "Event date must be in the future."
                values["date"] = parsed_datetime.strftime(
                    "%Y-%m-%d %H:%M"
                )

        if errors:
            raise ValidationError(errors)
        return values
