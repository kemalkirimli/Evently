from dataclasses import dataclass
from enum import Enum
from typing import Optional

from werkzeug.security import check_password_hash


class Role(str, Enum):
    STUDENT = "STUDENT"
    ORGANIZER = "ORGANIZER"


class EventStatus(str, Enum):
    ACTIVE = "ACTIVE"
    CANCELED = "CANCELED"
    COMPLETED = "COMPLETED"


class Category(str, Enum):
    ACADEMIC = "ACADEMIC"
    CAREER = "CAREER"
    SOCIAL = "SOCIAL"
    SPORTS = "SPORTS"
    ARTS_CULTURE = "ARTS_CULTURE"
    TECHNOLOGY = "TECHNOLOGY"


@dataclass
class User:
    name: str
    email: str
    password_hash: str
    role: Role
    user_id: Optional[int] = None
    created_at: Optional[int] = None

    @classmethod
    def from_row(cls, row):
        return cls(
            user_id=row["user_id"],
            name=row["name"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=Role(row["role"]),
            created_at=row["created_at"],
        )

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_student(self):
        return self.role == Role.STUDENT

    def is_organizer(self):
        return self.role == Role.ORGANIZER


@dataclass
class Event:
    title: str
    description: str
    category: Category
    date: str
    location: str
    capacity: int
    organizer_id: int
    status: EventStatus = EventStatus.ACTIVE
    event_id: Optional[int] = None
    registration_count: int = 0
    organizer_name: Optional[str] = None
    registration_id: Optional[int] = None

    @classmethod
    def from_row(cls, row):
        keys = row.keys()
        return cls(
            event_id=row["event_id"],
            title=row["title"],
            description=row["description"],
            category=Category(row["category"]),
            date=row["date"],
            location=row["location"],
            capacity=row["capacity"],
            status=EventStatus(row["status"]),
            organizer_id=row["organizer_id"],
            registration_count=row["registration_count"]
            if "registration_count" in keys
            else 0,
            organizer_name=row["organizer_name"]
            if "organizer_name" in keys
            else None,
            registration_id=row["registration_id"]
            if "registration_id" in keys
            else None,
        )

    def registered_count(self):
        return self.registration_count

    def remaining_seats(self):
        return self.capacity - self.registered_count()

    def is_full(self):
        return self.remaining_seats() <= 0

    def is_active(self):
        return self.status == EventStatus.ACTIVE

    def cancel(self):
        self.status = EventStatus.CANCELED


@dataclass
class Registration:
    user_id: int
    event_id: int
    registration_id: Optional[int] = None
    registration_time: Optional[str] = None

    @classmethod
    def from_row(cls, row):
        return cls(
            registration_id=row["registration_id"],
            user_id=row["user_id"],
            event_id=row["event_id"],
            registration_time=row["registration_time"],
        )

    def belongs_to(self, user_id):
        return self.user_id == user_id
