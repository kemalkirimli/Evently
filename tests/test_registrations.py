from urllib.parse import parse_qs, urlsplit

import pytest

from app.errors import (
    CapacityFullError,
    DuplicateRegistrationError,
    EventNotActiveError,
    NotFoundError,
)
from app.models import Category, Event, EventStatus, Role
from app.services.registration_service import RegistrationService


@pytest.fixture
def registration_service(db, events, regs):
    return RegistrationService(db, events, regs)


def get_flashes(client):
    with client.session_transaction() as session:
        return session.get("_flashes", [])


def test_register_adds_registration_and_returns_model(
    registration_service, regs, seeded
):
    registration = registration_service.register(
        seeded.student1,
        seeded.python_event,
    )

    assert registration.user_id == seeded.student1
    assert registration.event_id == seeded.python_event
    assert registration.registration_id is not None
    assert regs.find_by_id(registration.registration_id) == registration


def test_register_rejects_missing_event(registration_service, seeded):
    with pytest.raises(NotFoundError, match="Event not found"):
        registration_service.register(seeded.student1, 999999)


def test_register_rejects_inactive_event(
    registration_service, events, seeded
):
    events.set_status(seeded.python_event, EventStatus.CANCELED)

    with pytest.raises(EventNotActiveError):
        registration_service.register(seeded.student1, seeded.python_event)


def test_register_rejects_duplicate_and_keeps_one_registration(
    registration_service, regs, seeded
):
    registration_service.register(seeded.student1, seeded.python_event)

    with pytest.raises(DuplicateRegistrationError):
        registration_service.register(seeded.student1, seeded.python_event)

    assert regs.count_by_event(seeded.python_event) == 1


def test_register_rejects_full_event(registration_service, regs, seeded):
    regs.insert(seeded.student2, seeded.small_event)

    with pytest.raises(CapacityFullError):
        registration_service.register(seeded.student1, seeded.small_event)

    assert regs.count_by_event(seeded.small_event) == 1


def test_cancel_deletes_owned_registration_and_frees_seat(
    registration_service, events, regs, seeded
):
    registration_id = regs.insert(seeded.student1, seeded.python_event)
    seats_before = events.find_by_id(seeded.python_event).remaining_seats()

    registration_service.cancel(seeded.student1, registration_id)

    assert regs.find_by_id(registration_id) is None
    assert (
        events.find_by_id(seeded.python_event).remaining_seats()
        == seats_before + 1
    )


def test_cancel_rejects_missing_registration(registration_service, seeded):
    with pytest.raises(NotFoundError, match="Registration not found"):
        registration_service.cancel(seeded.student1, 999999)


def test_cancel_rejects_registration_owned_by_another_student(
    registration_service, regs, seeded
):
    registration_id = regs.insert(seeded.student2, seeded.python_event)

    with pytest.raises(NotFoundError, match="Registration not found"):
        registration_service.cancel(seeded.student1, registration_id)

    assert regs.find_by_id(registration_id) is not None


def test_register_route_redirects_guest_to_login_with_next(client, seeded):
    response = client.post(f"/events/{seeded.python_event}/register")

    assert response.status_code == 302
    assert urlsplit(response.location).path == "/login"
    assert parse_qs(urlsplit(response.location).query)["next"] == [
        f"/events/{seeded.python_event}/register",
    ]


def test_register_route_forbids_organizer(app, client, login_as, seeded):
    login_as(seeded.organizer1, Role.ORGANIZER)

    response = client.post(f"/events/{seeded.python_event}/register")

    assert response.status_code == 403


def test_register_route_success_redirects_to_event_detail(
    client, login_as, regs, seeded
):
    login_as(seeded.student1, Role.STUDENT)

    response = client.post(f"/events/{seeded.python_event}/register")

    assert response.status_code == 302
    assert response.location == f"/events/{seeded.python_event}"
    assert regs.exists(seeded.student1, seeded.python_event)
    assert ("success", "Registration successful.") in get_flashes(client)


def test_register_route_flashes_duplicate_error(
    client, login_as, registration_service, regs, seeded
):
    registration_service.register(seeded.student1, seeded.python_event)
    login_as(seeded.student1, Role.STUDENT)

    response = client.post(f"/events/{seeded.python_event}/register")

    assert response.status_code == 302
    assert response.location == "/"
    assert ("error", "Already registered") in get_flashes(client)
    assert regs.count_by_event(seeded.python_event) == 1


def test_cancel_route_redirects_to_student_dashboard(
    client, login_as, regs, seeded
):
    registration_id = regs.insert(seeded.student1, seeded.python_event)
    login_as(seeded.student1, Role.STUDENT)

    response = client.post(f"/registrations/{registration_id}/cancel")

    assert response.status_code == 302
    assert response.location == "/dashboard"
    assert regs.find_by_id(registration_id) is None
    assert ("success", "Registration canceled.") in get_flashes(client)


def test_cancel_route_hides_other_students_registration(
    client, login_as, regs, seeded
):
    registration_id = regs.insert(seeded.student2, seeded.python_event)
    login_as(seeded.student1, Role.STUDENT)

    response = client.post(f"/registrations/{registration_id}/cancel")

    assert response.status_code == 302
    assert response.location == "/"
    assert ("error", "Registration not found.") in get_flashes(client)
    assert regs.find_by_id(registration_id) is not None


def test_register_decreases_remaining_seats(
        registration_service, events, seeded):
    before = events.find_by_id(seeded.python_event).remaining_seats()
    registration_service.register(seeded.student1, seeded.python_event)
    after = events.find_by_id(seeded.python_event).remaining_seats()
    assert after == before - 1


def test_register_rejects_past_event(
        registration_service, events, regs, seeded):
    past_id = events.insert(Event(
        title="Eski", description="d", category=Category.SOCIAL,
        date="2020-01-01 10:00", location="L", capacity=5,
        organizer_id=seeded.organizer1))
    with pytest.raises(EventNotActiveError):
        registration_service.register(seeded.student1, past_id)
    assert regs.count_by_event(past_id) == 0
