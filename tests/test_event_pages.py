import re
from datetime import date, timedelta

import pytest

from app.models import Category, Event
from app.repositories.event_repository import EventRepository
from app.repositories.registration_repository import RegistrationRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService

NEXT_WEEK = (date.today() + timedelta(days=7)).isoformat()


@pytest.fixture
def db(app):
    return app.extensions["evently_db"]


@pytest.fixture
def organizer(db):
    return AuthService(UserRepository(db)).register_user(
        "Eda Polat", "eda@test.com", "password123", "ORGANIZER"
    )


@pytest.fixture
def student(db):
    return AuthService(UserRepository(db)).register_user(
        "Ali Veli", "ali@test.com", "password123", "STUDENT"
    )


def add_event(db, organizer, title="Python Atolyesi", capacity=30,
              description="Temel Python egitimi."):
    event = Event(
        title=title,
        description=description,
        category=Category.TECHNOLOGY,
        date=f"{NEXT_WEEK} 14:00",
        location="B Blok 101",
        capacity=capacity,
        organizer_id=organizer.user_id,
    )
    event.event_id = EventRepository(db).insert(event)
    return event


def log_in(client, user):
    with client.session_transaction() as sess:
        sess["user_id"] = user.user_id
        sess["role"] = user.role.value


def register_form(event):
    return f'action="/events/{event.event_id}/register"'


def test_listing_shows_event_card(db, organizer, client):
    add_event(db, organizer)
    html = client.get("/").get_data(as_text=True)

    assert "Python Atolyesi" in html
    assert "B Blok 101" in html
    assert "Eda Polat" in html
    assert "Teknoloji" in html
    assert f"{date.fromisoformat(NEXT_WEEK):%d.%m.%Y} 14:00" in html
    assert "30 / 30" in html


def test_each_category_card_has_its_own_drawing(db, organizer, client):
    for category in Category:
        event = add_event(db, organizer, title=category.value)
        event.category = category
        EventRepository(db).update(event)
    html = client.get("/").get_data(as_text=True)

    drawings = re.findall(r'<svg class="art".*?</svg>', html, flags=re.S)
    assert len(drawings) == len(Category)
    assert len(set(drawings)) == len(Category)
    assert all('aria-hidden="true"' in drawing for drawing in drawings)


def test_listing_keeps_search_values(client):
    html = client.get(
        f"/?q=python&category=SPORTS&date={NEXT_WEEK}"
    ).get_data(as_text=True)

    assert 'value="python"' in html
    assert 'value="SPORTS" selected' in html
    assert f'value="{NEXT_WEEK}"' in html


def test_listing_filters_by_keyword(db, organizer, client):
    add_event(db, organizer, title="Python Atolyesi")
    add_event(db, organizer, title="Futbol Turnuvasi")
    html = client.get("/?q=futbol").get_data(as_text=True)

    assert "Futbol Turnuvasi" in html
    assert "Python Atolyesi" not in html


def test_listing_without_results_shows_message(client):
    html = client.get("/?q=yok").get_data(as_text=True)

    assert "Aramana uyan etkinlik bulunamadı" in html
    assert "Filtreleri temizle" in html


def test_listing_has_one_primary_button(db, organizer, client):
    add_event(db, organizer)
    add_event(db, organizer, title="Kariyer Gunu")
    html = client.get("/").get_data(as_text=True)

    assert html.count("btn-primary") == 1


def test_detail_shows_event_info(db, organizer, client):
    event = add_event(db, organizer, description="Satir 1")
    html = client.get(f"/events/{event.event_id}").get_data(as_text=True)

    assert "Satir 1" in html
    assert "Eda Polat" in html
    assert "Toplam kapasite" in html
    assert "Aktif" in html


def test_detail_escapes_user_content(db, organizer, client):
    event = add_event(db, organizer, description="<script>alert(1)</script>")
    html = client.get(f"/events/{event.event_id}").get_data(as_text=True)

    assert "<script>alert(1)</script>" not in html


def test_missing_event_redirects_with_message(client):
    response = client.get("/events/999", follow_redirects=True)

    assert "Event not found." in response.get_data(as_text=True)


def test_guest_sees_login_link_on_detail(db, organizer, client):
    event = add_event(db, organizer)
    html = client.get(f"/events/{event.event_id}").get_data(as_text=True)

    assert "Kayıt olmak için giriş yap" in html
    assert f"next=/events/{event.event_id}" in html


def test_student_sees_register_button(
    db, organizer, student, client
):
    event = add_event(db, organizer)
    log_in(client, student)
    html = client.get(f"/events/{event.event_id}").get_data(as_text=True)

    assert register_form(event) in html


def test_registered_student_sees_message_instead_of_register_button(
    db, organizer, student, client
):
    event = add_event(db, organizer)
    RegistrationRepository(db).insert(student.user_id, event.event_id)
    log_in(client, student)

    html = client.get(f"/events/{event.event_id}").get_data(as_text=True)

    assert "Bu etkinliğe kayıtlısın." in html
    assert register_form(event) not in html


def test_organizer_does_not_see_register_button(
    db, organizer, client
):
    event = add_event(db, organizer)
    log_in(client, organizer)
    html = client.get(f"/events/{event.event_id}").get_data(as_text=True)

    assert register_form(event) not in html


def test_full_event_hides_register_button(
    db, organizer, student, client
):
    event = add_event(db, organizer, capacity=1)
    RegistrationRepository(db).insert(student.user_id, event.event_id)
    log_in(client, student)
    html = client.get(f"/events/{event.event_id}").get_data(as_text=True)

    assert "Dolu" in html
    assert "boş yer kalmadı" in html
    assert register_form(event) not in html
