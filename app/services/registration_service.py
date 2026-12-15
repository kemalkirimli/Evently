import sqlite3
from datetime import datetime

from ..db import Database
from ..errors import (
    CapacityFullError,
    DuplicateRegistrationError,
    EventNotActiveError,
    NotFoundError,
)
from ..models import Registration
from ..repositories.event_repository import EventRepository
from ..repositories.registration_repository import RegistrationRepository


class RegistrationService:
    """Apply registration rules atomically before changing capacity."""

    def __init__(
        self,
        db: Database,
        events: EventRepository,
        registrations: RegistrationRepository,
    ):
        self.db = db
        self.events = events
        self.registrations = registrations

    def register(self, user_id: int, event_id: int) -> Registration:
        """Register a student if the event is active and has a free seat."""
        # Keep the persisted event state aligned with the state machine before
        # the registration transaction checks ACTIVE status and the date.
        self.events.complete_past_events()
        try:
            with self.db.transaction() as conn:
                event = self.events.find_by_id(event_id, conn=conn)
                if event is None:
                    raise NotFoundError("Event not found.")
                event_date = datetime.fromisoformat(event.date)
                if not event.is_active() or event_date < datetime.now():
                    raise EventNotActiveError()

                if self.registrations.exists(
                    user_id,
                    event_id,
                    conn=conn,
                ):
                    raise DuplicateRegistrationError()

                registration_count = self.registrations.count_by_event(
                    event_id,
                    conn=conn,
                )
                if registration_count >= event.capacity:
                    raise CapacityFullError()

                registration_id = self.registrations.insert(
                    user_id,
                    event_id,
                    conn=conn,
                )
                registration = self.registrations.find_by_id(
                    registration_id,
                    conn=conn,
                )
        except sqlite3.IntegrityError as error:
            # BEGIN IMMEDIATE serializes writers; UNIQUE remains a final guard.
            if "registrations.user_id, registrations.event_id" in str(
                error
            ).lower():
                raise DuplicateRegistrationError() from error
            raise

        return registration

    def cancel(self, user_id: int, registration_id: int) -> None:
        """Cancel only the requesting student's own registration."""
        with self.db.transaction() as conn:
            registration = self.registrations.find_by_id(
                registration_id,
                conn=conn,
            )
            if registration is None or not registration.belongs_to(user_id):
                raise NotFoundError("Registration not found.")

            deleted = self.registrations.delete(registration_id, conn=conn)
            if not deleted:
                raise NotFoundError("Registration not found.")
