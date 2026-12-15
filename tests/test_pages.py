import pytest

from app.models import EventStatus, Role


@pytest.fixture
def as_guest():
    pass


@pytest.fixture
def as_student(seeded, login_as):
    login_as(seeded.student1, Role.STUDENT)


@pytest.fixture
def as_organizer(seeded, login_as):
    login_as(seeded.organizer1, Role.ORGANIZER)


@pytest.mark.parametrize("visitor, url", [
    ("as_guest", "/"),
    ("as_guest", "/login"),
    ("as_guest", "/register"),
    ("as_guest", "/events/{event_id}"),
    ("as_student", "/"),
    ("as_student", "/events/{event_id}"),
    ("as_student", "/dashboard"),
    ("as_organizer", "/events/{event_id}"),
    ("as_organizer", "/organizer/dashboard"),
    ("as_organizer", "/organizer/events/new"),
    ("as_organizer", "/organizer/events/{event_id}/edit"),
])
def test_page_has_at_most_one_primary_button(
    request, client, seeded, visitor, url
):
    request.getfixturevalue(visitor)
    response = client.get(url.format(event_id=seeded.python_event))

    assert response.status_code == 200
    assert response.get_data(as_text=True).count("btn-primary") <= 1


def test_canceled_event_detail_shows_status(client, seeded, events):
    events.set_status(seeded.python_event, EventStatus.CANCELED)
    html = client.get(
        f"/events/{seeded.python_event}"
    ).get_data(as_text=True)

    assert "İptal edildi" in html
    assert "artık kayıt olunamaz" in html


def test_empty_student_dashboard_links_to_events(client, as_student):
    html = client.get("/dashboard").get_data(as_text=True)

    assert "Henüz bir etkinliğe kayıt olmadın." in html
    assert "Etkinliklere göz at" in html
