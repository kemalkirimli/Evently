from datetime import date, timedelta

import pytest

from app.errors import EventNotActiveError, ValidationError
from app.models import Category, Event, EventStatus, Role
from app.services.event_service import EventService


def day_in(days):
    return (date.today() + timedelta(days=days)).isoformat()


def valid_data(**overrides):
    data = {"title": "Yeni", "category": "SOCIAL", "description": "d",
            "date": day_in(10) + "T18:00", "location": "L",
            "capacity": "5"}
    data.update(overrides)
    return data


@pytest.fixture
def event_service(events, regs):
    return EventService(events, regs)


def test_listing_filters_by_category(client, seeded):
    html = client.get("/", query_string={"category": "SPORTS"}).get_data(
        as_text=True)
    assert "Futbol Turnuvasi" in html
    assert "Python Workshop" not in html


def test_listing_filters_by_date(client, seeded):
    html = client.get("/", query_string={"date": day_in(7)}).get_data(
        as_text=True)
    assert "Futbol Turnuvasi" in html
    assert "Python Workshop" not in html


def test_canceled_event_disappears_from_listing(client, seeded, events):
    assert "Python Workshop" in client.get("/").get_data(as_text=True)
    events.set_status(seeded.python_event, EventStatus.CANCELED)
    assert "Python Workshop" not in client.get("/").get_data(as_text=True)


def test_other_organizer_cannot_edit_event(client, seeded, events, login_as):
    login_as(seeded.organizer2, Role.ORGANIZER)
    url = f"/organizer/events/{seeded.python_event}/edit"
    response = client.post(url, data=valid_data(title="Hacked"))
    assert response.status_code == 403
    assert events.find_by_id(seeded.python_event).title == "Python Workshop"


def test_other_organizer_cannot_cancel_event(
        client, seeded, events, login_as):
    login_as(seeded.organizer2, Role.ORGANIZER)
    url = f"/organizer/events/{seeded.python_event}/cancel"
    assert client.post(url).status_code == 403
    assert events.find_by_id(seeded.python_event).is_active()


@pytest.mark.parametrize("field, value", [
    ("capacity", "100001"),
    ("date", day_in(10)),
    ("date", day_in(10) + "T10:00+03:00"),
    ("category", "NOPE"),
])
def test_create_event_rejects_edge_cases(
        event_service, seeded, field, value):
    with pytest.raises(ValidationError) as caught:
        event_service.create_event(
            seeded.organizer1, valid_data(**{field: value}))
    assert field in caught.value.errors


def test_elapsed_event_is_completed_and_not_editable(
        event_service, events, seeded):
    past_id = events.insert(Event(
        title="Eski", description="d", category=Category.SOCIAL,
        date="2020-01-01 10:00", location="L", capacity=5,
        organizer_id=seeded.organizer1))
    with pytest.raises(EventNotActiveError):
        event_service.update_event(seeded.organizer1, past_id, valid_data())
    assert events.find_by_id(past_id).status == EventStatus.COMPLETED


def test_cancel_event_twice_is_harmless(event_service, events, seeded):
    event_service.cancel_event(seeded.organizer1, seeded.python_event)
    event_service.cancel_event(seeded.organizer1, seeded.python_event)
    status = events.find_by_id(seeded.python_event).status
    assert status == EventStatus.CANCELED


def flashed(client):
    with client.session_transaction() as sess:
        return sess.get("_flashes", [])


def test_edit_of_canceled_event_redirects_with_message(
        client, seeded, events, login_as):
    events.set_status(seeded.python_event, EventStatus.CANCELED)
    login_as(seeded.organizer1, Role.ORGANIZER)
    url = f"/organizer/events/{seeded.python_event}/edit"
    for response in (client.get(url), client.post(url, data=valid_data())):
        assert response.status_code == 302
        assert response.location.endswith("/organizer/dashboard")
    assert ("error", "Only active events can be edited.") in flashed(client)
    assert events.find_by_id(seeded.python_event).title == "Python Workshop"


def test_cancel_of_completed_event_shows_error(
        client, seeded, events, login_as):
    past_id = events.insert(Event(
        title="Eski", description="d", category=Category.SOCIAL,
        date="2020-01-01 10:00", location="L", capacity=5,
        organizer_id=seeded.organizer1))
    login_as(seeded.organizer1, Role.ORGANIZER)
    response = client.post(f"/organizer/events/{past_id}/cancel")
    assert response.status_code == 302
    assert ("error", "Event is canceled or completed") in flashed(client)
    assert events.find_by_id(past_id).status == EventStatus.COMPLETED
