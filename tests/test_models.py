import pytest
from werkzeug.security import generate_password_hash

from app.models import Category, Event, EventStatus, Registration, Role, User


def make_event(**overrides):
    data = dict(title="T", description="D", category=Category.SOCIAL,
                date="2030-01-01 10:00", location="L", capacity=3,
                organizer_id=1)
    data.update(overrides)
    return Event(**data)


def test_user_check_password():
    user = User(name="A", email="a@test.com", role=Role.STUDENT,
                password_hash=generate_password_hash("password123"))
    assert user.check_password("password123") is True
    assert user.check_password("wrong-pass") is False


def test_user_role_helpers():
    student = User(name="A", email="a@test.com", password_hash="x",
                   role=Role.STUDENT)
    organizer = User(name="B", email="b@test.com", password_hash="x",
                     role=Role.ORGANIZER)
    assert student.is_student() and not student.is_organizer()
    assert organizer.is_organizer() and not organizer.is_student()


@pytest.mark.parametrize("count, remaining, full", [
    (0, 3, False), (2, 1, False), (3, 0, True), (4, -1, True),
])
def test_event_seats(count, remaining, full):
    event = make_event(registration_count=count)
    assert event.registered_count() == count
    assert event.remaining_seats() == remaining
    assert event.is_full() is full


@pytest.mark.parametrize("status, active", [
    (EventStatus.ACTIVE, True),
    (EventStatus.CANCELED, False),
    (EventStatus.COMPLETED, False),
])
def test_event_is_active(status, active):
    assert make_event(status=status).is_active() is active


def test_event_cancel():
    event = make_event()
    event.cancel()
    assert event.status == EventStatus.CANCELED


def test_registration_belongs_to():
    registration = Registration(user_id=1, event_id=2)
    assert registration.belongs_to(1) is True
    assert registration.belongs_to(2) is False


def test_enums_reject_unknown_values():
    with pytest.raises(ValueError):
        Role("ADMIN")
    with pytest.raises(ValueError):
        EventStatus("CANCELLED")
    with pytest.raises(ValueError):
        Category("Academic")
