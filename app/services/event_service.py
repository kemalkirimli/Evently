from typing import Optional, Union

from ..errors import NotFoundError
from ..models import Category, Event
from ..repositories.event_repository import EventRepository


class EventService:
    """Provide event discovery and lookup operations."""

    def __init__(self, events: EventRepository):
        self.events = events

    def list_events(
        self,
        keyword: Optional[str] = None,
        category: Optional[Union[Category, str]] = None,
        date: Optional[str] = None,
    ) -> list[Event]:
        """Return upcoming active events matching the requested filters."""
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
        event = self.events.find_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found.")
        return event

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
