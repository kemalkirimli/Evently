import sqlite3
from datetime import date, timedelta

import pytest

from app.models import Category, Event, EventStatus, Role, User


def future(days=5):
    return (date.today() + timedelta(days=days)).isoformat() + " 18:00"


def make_user(users, email="a@test.com", role=Role.STUDENT):
    user = User(name="Test", email=email, password_hash="x", role=role)
    return users.insert(user)


def make_event(events, organizer_id, **overrides):
    data = dict(title="Workshop", description="Aciklama",
                category=Category.ACADEMIC, date=future(),
                location="Salon", capacity=2, organizer_id=organizer_id)
    data.update(overrides)
    return events.insert(Event(**data))


# --- Altyapı ---

def test_app_uses_temporary_database(app):
    assert app.config["DATABASE"].endswith("test.db")


def test_seeded_fixture(seeded, users, events):
    assert users.find_by_email("org1@test.com").user_id == seeded.organizer1
    assert len(events.search()) == 3
    assert events.find_by_id(seeded.small_event).capacity == 1


# --- UserRepository ---

def test_user_find_by_id(users):
    user_id = make_user(users)
    assert users.find_by_id(user_id).email == "a@test.com"
    assert users.find_by_id(999) is None


def test_user_find_by_email(users):
    user_id = make_user(users)
    assert users.find_by_email("a@test.com").user_id == user_id
    assert users.find_by_email("yok@test.com") is None


def test_duplicate_email_rejected(users):
    make_user(users)
    with pytest.raises(sqlite3.IntegrityError):
        make_user(users)


# --- EventRepository ---

def test_event_insert_and_find_by_id(users, events):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    event = events.find_by_id(make_event(events, org, title="Python"))
    assert event.title == "Python"
    assert event.is_active() is True
    assert events.find_by_id(999) is None


def test_capacity_zero_rejected(users, events):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    with pytest.raises(sqlite3.IntegrityError):
        make_event(events, org, capacity=0)


def test_unknown_organizer_rejected(events):
    with pytest.raises(sqlite3.IntegrityError):
        make_event(events, 999)


def test_find_by_organizer_returns_only_own_events(users, events):
    org1 = make_user(users, "o1@test.com", Role.ORGANIZER)
    org2 = make_user(users, "o2@test.com", Role.ORGANIZER)
    make_event(events, org1, title="A")
    make_event(events, org2, title="B")
    assert [e.title for e in events.find_by_organizer(org1)] == ["A"]


def test_event_update(users, events):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    event_id = make_event(events, org)
    event = events.find_by_id(event_id)
    event.title = "Yeni Baslik"
    event.capacity = 5
    assert events.update(event) is True
    updated = events.find_by_id(event_id)
    assert (updated.title, updated.capacity) == ("Yeni Baslik", 5)


def test_update_with_capacity_zero_rejected(users, events):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    event = events.find_by_id(make_event(events, org))
    event.capacity = 0
    with pytest.raises(sqlite3.IntegrityError):
        events.update(event)


def test_set_status(users, events):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    event_id = make_event(events, org)
    assert events.set_status(event_id, EventStatus.CANCELED) is True
    assert events.find_by_id(event_id).is_active() is False


def test_set_status_unknown_event_returns_false(events):
    assert events.set_status(999, EventStatus.CANCELED) is False


def test_search_keyword_and_category(users, events):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    make_event(events, org, title="Python Workshop")
    make_event(events, org, title="Futbol", category=Category.SPORTS)
    assert [e.title for e in events.search(keyword="python")] == [
        "Python Workshop"]
    assert [e.title for e in events.search(category="SPORTS")] == ["Futbol"]
    assert events.search(keyword="yokboyle") == []


def test_search_by_date(users, events):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    make_event(events, org, title="Yarin", date=future(1))
    make_event(events, org, title="Haftaya", date=future(7))
    day = future(7)[:10]
    assert [e.title for e in events.search(date=day)] == ["Haftaya"]


def test_past_and_canceled_events_hidden(users, events):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    make_event(events, org, title="Eski", date="2020-01-01 10:00")
    canceled = make_event(events, org, title="Iptal")
    events.set_status(canceled, EventStatus.CANCELED)
    assert events.search() == []


def test_sql_injection_attempt_is_harmless(users, events):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    make_event(events, org)
    assert events.search(keyword="'; DROP TABLE users; --") == []
    assert users.find_by_email("o@test.com") is not None


# --- RegistrationRepository ---

def test_duplicate_registration_rejected(users, events, regs):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    student = make_user(users)
    event = make_event(events, org)
    regs.insert(student, event)
    with pytest.raises(sqlite3.IntegrityError):
        regs.insert(student, event)


def test_same_student_two_events_allowed(users, events, regs):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    student = make_user(users)
    regs.insert(student, make_event(events, org, title="A"))
    regs.insert(student, make_event(events, org, title="B"))
    assert len(regs.find_by_student(student)) == 2


def test_unknown_event_registration_rejected(users, regs):
    student = make_user(users)
    with pytest.raises(sqlite3.IntegrityError):
        regs.insert(student, 999)


def test_exists_and_count_by_event(users, events, regs):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    student = make_user(users)
    event = make_event(events, org)
    assert regs.exists(student, event) is False
    assert regs.count_by_event(event) == 0
    regs.insert(student, event)
    assert regs.exists(student, event) is True
    assert regs.count_by_event(event) == 1


def test_registration_find_by_id_and_ownership(users, events, regs):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    student = make_user(users)
    other = make_user(users, "b@test.com")
    registration_id = regs.insert(student, make_event(events, org))
    registration = regs.find_by_id(registration_id)
    assert registration.belongs_to(student) is True
    assert registration.belongs_to(other) is False
    assert regs.find_by_id(999) is None


def test_remaining_seats_follow_registrations(users, events, regs):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    student = make_user(users)
    event = make_event(events, org, capacity=2)
    registration_id = regs.insert(student, event)
    assert events.find_by_id(event).remaining_seats() == 1
    assert regs.delete(registration_id) is True
    assert events.find_by_id(event).remaining_seats() == 2


def test_delete_unknown_registration_returns_false(regs):
    assert regs.delete(999) is False


def test_find_participants(users, events, regs):
    org = make_user(users, "o@test.com", Role.ORGANIZER)
    student = make_user(users)
    event = make_event(events, org)
    regs.insert(student, event)
    participants = regs.find_participants(event)
    assert len(participants) == 1
    assert participants[0]["email"] == "a@test.com"
    assert participants[0]["registration_time"] is not None
