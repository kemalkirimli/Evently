import pytest
from flask import render_template, url_for

from app.models import EventStatus, Role, User


@pytest.fixture
def participant_routes(app):
    # #22 route'lari gelene kadar linkleri gormek icin gecici route'lar
    for action in ("participants", "participants_csv"):
        if f"events.{action}" not in app.view_functions:
            app.add_url_rule(
                f"/test/<int:event_id>/{action}", f"events.{action}",
                lambda event_id: "",
            )


def get_html(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_student_sees_only_own_registrations(client, seeded, regs, login_as):
    regs.insert(seeded.student1, seeded.python_event)
    regs.insert(seeded.student2, seeded.sports_event)
    login_as(seeded.student1, Role.STUDENT)
    html = get_html(client, "/dashboard")

    assert "Python Workshop" in html
    assert "Salon" in html
    assert "Aktif" in html
    assert "Futbol Turnuvasi" not in html


def test_student_cancels_registration_from_dashboard(
    client, seeded, regs, login_as
):
    regs.insert(seeded.student2, seeded.sports_event)
    registration_id = regs.insert(seeded.student1, seeded.python_event)
    login_as(seeded.student1, Role.STUDENT)
    cancel_url = f"/registrations/{registration_id}/cancel"
    assert f'action="{cancel_url}"' in get_html(client, "/dashboard")

    response = client.post(cancel_url, follow_redirects=True)

    assert response.status_code == 200
    assert "Henüz bir etkinliğe" in response.get_data(as_text=True)
    assert not regs.exists(seeded.student1, seeded.python_event)


def test_canceled_event_has_badge_and_no_cancel_button(
    client, seeded, regs, events, login_as
):
    regs.insert(seeded.student1, seeded.python_event)
    events.set_status(seeded.python_event, EventStatus.CANCELED)
    login_as(seeded.student1, Role.STUDENT)
    html = get_html(client, "/dashboard")

    assert "İptal edildi" in html
    assert "Kaydı iptal et" not in html


def test_organizer_sees_own_events_and_participants(
    client, seeded, regs, login_as
):
    regs.insert(seeded.student1, seeded.python_event)
    regs.insert(seeded.student2, seeded.sports_event)
    login_as(seeded.organizer1, Role.ORGANIZER)
    html = get_html(client, "/organizer/dashboard")

    assert "Python Workshop" in html
    assert "1 / 5" in html
    assert "s1@test.com" in html
    assert "Futbol Turnuvasi" not in html
    assert "s2@test.com" not in html


def test_organizer_without_events_sees_message(client, users, login_as):
    organizer = users.insert(User(
        name="Yeni", email="yeni@test.com", password_hash="x",
        role=Role.ORGANIZER,
    ))
    login_as(organizer, Role.ORGANIZER)

    html = get_html(client, "/organizer/dashboard")

    assert "Henüz bir etkinliğin yok" in html
    assert 'href="/organizer/events/new"' in html


def test_organizer_actions_only_for_active_events(
    client, seeded, events, login_as
):
    events.set_status(seeded.small_event, EventStatus.CANCELED)
    login_as(seeded.organizer1, Role.ORGANIZER)
    html = get_html(client, "/organizer/dashboard")

    active_url = f"/organizer/events/{seeded.python_event}"
    canceled_url = f"/organizer/events/{seeded.small_event}"
    assert f'href="{active_url}/edit"' in html
    assert f'action="{active_url}/cancel"' in html
    assert f'href="{canceled_url}/edit"' not in html
    assert f'action="{canceled_url}/cancel"' not in html


def test_organizer_dashboard_links_to_participants_page(
    app, client, seeded, login_as, participant_routes
):
    login_as(seeded.organizer1, Role.ORGANIZER)
    html = get_html(client, "/organizer/dashboard")

    with app.test_request_context():
        url = url_for("events.participants", event_id=seeded.python_event)
    assert f'href="{url}"' in html


def test_participants_page_lists_people_and_csv_link(
    app, seeded, events, regs, participant_routes
):
    regs.insert(
        seeded.student1, seeded.python_event, ts="2026-05-01 09:30:00"
    )
    with app.test_request_context():
        html = render_template(
            "organizer/participants.html",
            event=events.find_by_id(seeded.python_event),
            participants=regs.find_participants(seeded.python_event),
        )
        csv_url = url_for(
            "events.participants_csv", event_id=seeded.python_event
        )

    assert "Student One" in html
    assert "s1@test.com" in html
    assert "01.05.2026 09:30" in html
    assert f'href="{csv_url}"' in html


def test_participants_page_empty_state(app, seeded, events):
    with app.test_request_context():
        html = render_template(
            "organizer/participants.html",
            event=events.find_by_id(seeded.python_event),
            participants=[],
        )

    assert "henüz kayıt olan yok" in html
