import re
from datetime import date, timedelta

import pytest

from app.models import EventStatus, Role

NEXT_WEEK = (date.today() + timedelta(days=7)).isoformat()
NEW_EVENT_URL = "/organizer/events/new"


def edit_url(event_id):
    return f"/organizer/events/{event_id}/edit"


def form_data(**changes):
    return {
        "title": "Kariyer Gunu",
        "category": "CAREER",
        "description": "Sirketlerle tanisma",
        "date": f"{NEXT_WEEK}T10:00",
        "location": "Kongre Merkezi",
        "capacity": "100",
        **changes,
    }


@pytest.fixture
def organizer_client(client, seeded, login_as):
    login_as(seeded.organizer1, Role.ORGANIZER)
    return client


def test_create_page_has_labeled_fields(organizer_client):
    response = organizer_client.get(NEW_EVENT_URL)
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    for name in form_data():
        assert f'<label for="{name}">' in html
        assert f'id="{name}" name="{name}"' in html
    assert "Sanat ve Kültür" in html
    assert "field-error" not in html


def test_create_saves_event_for_organizer(organizer_client, seeded, events):
    response = organizer_client.post(NEW_EVENT_URL, data=form_data())

    assert response.status_code == 302
    assert response.location.endswith("/organizer/dashboard")
    event = events.search(keyword="Kariyer Gunu")[0]
    assert event.organizer_id == seeded.organizer1
    assert event.date == f"{NEXT_WEEK} 10:00"
    assert event.capacity == 100


def test_empty_form_shows_error_under_each_field(organizer_client):
    response = organizer_client.post(NEW_EVENT_URL, data={})
    html = response.get_data(as_text=True)

    assert response.status_code == 400
    for name in form_data():
        assert f'id="{name}-error"' in html
        assert f'aria-describedby="{name}-error"' in html


def test_invalid_form_keeps_submitted_values(organizer_client):
    response = organizer_client.post(
        NEW_EVENT_URL, data=form_data(capacity="0")
    )
    html = response.get_data(as_text=True)

    assert response.status_code == 400
    assert 'id="capacity-error"' in html
    assert 'id="title-error"' not in html
    assert 'value="Kariyer Gunu"' in html
    assert 'value="CAREER" selected' in html
    assert "Sirketlerle tanisma</textarea>" in html
    assert f'value="{NEXT_WEEK}T10:00"' in html


def test_too_large_capacity_shows_error(organizer_client):
    response = organizer_client.post(
        NEW_EVENT_URL, data=form_data(capacity="9" * 25)
    )

    assert response.status_code == 400
    assert 'id="capacity-error"' in response.get_data(as_text=True)


def test_edit_page_is_prefilled(organizer_client, seeded, events):
    event = events.find_by_id(seeded.python_event)
    html = organizer_client.get(
        edit_url(event.event_id)
    ).get_data(as_text=True)

    assert "Etkinliği düzenle" in html
    assert 'value="Python Workshop"' in html
    assert 'value="ACADEMIC" selected' in html
    assert "Python Workshop aciklama</textarea>" in html
    assert f'value="{event.date.replace(" ", "T")}"' in html
    assert 'value="Salon"' in html
    assert 'value="5"' in html


def test_edit_without_changes_keeps_multiline_description(
    organizer_client, seeded, events
):
    description = "Satir 1\n  Satir 2"
    url = edit_url(seeded.python_event)
    organizer_client.post(url, data=form_data(description=description))
    html = organizer_client.get(url).get_data(as_text=True)

    content = re.search(r"<textarea[^>]*>\n(.*?)</textarea>", html, re.S)
    assert content.group(1) == description


def test_edit_rejects_capacity_below_registrations(
    organizer_client, seeded, regs
):
    regs.insert(seeded.student1, seeded.python_event)
    regs.insert(seeded.student2, seeded.python_event)
    response = organizer_client.post(
        edit_url(seeded.python_event), data=form_data(capacity="1")
    )

    assert response.status_code == 400
    assert 'id="capacity-error"' in response.get_data(as_text=True)


def test_form_escapes_user_content(organizer_client):
    attack = '"></textarea><script>alert(1)</script>'
    html = organizer_client.post(
        NEW_EVENT_URL, data=form_data(title=attack, description=attack,
                                      capacity="0")
    ).get_data(as_text=True)

    assert "<script>alert(1)</script>" not in html


def test_other_organizer_cannot_open_edit_page(organizer_client, seeded):
    response = organizer_client.get(edit_url(seeded.sports_event))

    assert response.status_code == 403


def test_student_cannot_open_create_page(client, seeded, login_as):
    login_as(seeded.student1, Role.STUDENT)

    assert client.get(NEW_EVENT_URL).status_code == 403


def test_cancel_from_dashboard_cancels_event(
    organizer_client, seeded, events
):
    response = organizer_client.post(
        f"/organizer/events/{seeded.python_event}/cancel",
        follow_redirects=True,
    )

    assert "İptal edildi" in response.get_data(as_text=True)
    event = events.find_by_id(seeded.python_event)
    assert event.status == EventStatus.CANCELED
