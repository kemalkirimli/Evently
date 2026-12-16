from datetime import date, timedelta

import pytest

from app.models import Category, Event, Role

ORGANIZER_PAGES = [
    ("get", "/organizer/dashboard"),
    ("get", "/organizer/events/new"),
    ("get", "/organizer/events/{event_id}/edit"),
    ("post", "/organizer/events/{event_id}/edit"),
    ("post", "/organizer/events/{event_id}/cancel"),
]
OWNED_PAGES = ORGANIZER_PAGES[2:]
STUDENT_PAGES = [
    ("get", "/dashboard"),
    ("post", "/events/{event_id}/register"),
]


def send(client, method, url, seeded):
    url = url.format(event_id=seeded.python_event)
    if method == "post":
        return client.post(url, data={"title": "Hacked"})
    return client.get(url)


@pytest.mark.parametrize("method, url", ORGANIZER_PAGES + STUDENT_PAGES)
def test_guest_is_redirected_to_login(client, seeded, method, url):
    response = send(client, method, url, seeded)
    assert response.status_code == 302
    assert "/login" in response.location


@pytest.mark.parametrize("method, url", ORGANIZER_PAGES)
def test_student_cannot_use_organizer_pages(
        client, seeded, login_as, method, url):
    login_as(seeded.student1, Role.STUDENT)
    assert send(client, method, url, seeded).status_code == 403


@pytest.mark.parametrize("method, url", STUDENT_PAGES)
def test_organizer_cannot_use_student_pages(
        client, seeded, login_as, method, url):
    login_as(seeded.organizer1, Role.ORGANIZER)
    assert send(client, method, url, seeded).status_code == 403


@pytest.mark.parametrize("method, url", OWNED_PAGES)
def test_other_organizer_gets_403_and_event_is_unchanged(
        client, seeded, events, login_as, method, url):
    login_as(seeded.organizer2, Role.ORGANIZER)
    assert send(client, method, url, seeded).status_code == 403
    event = events.find_by_id(seeded.python_event)
    assert event.title == "Python Workshop"
    assert event.is_active()


@pytest.mark.parametrize("target", [
    "https://evil.example/x", "//evil.example/x", "javascript:alert(1)",
    "/\\evil.example", "/\t/evil.example",
])
def test_login_ignores_external_next(client, seeded, target):
    response = client.post("/login", data={
        "email": "s1@test.com", "password": seeded.password,
        "next": target})
    assert response.status_code == 302
    assert "evil.example" not in response.location
    assert not response.location.startswith("javascript")


def test_login_error_does_not_reveal_whether_email_exists(client, seeded):
    unknown = client.post("/login", data={
        "email": "yok@test.com", "password": "password123"})
    wrong = client.post("/login", data={
        "email": "s1@test.com", "password": "wrong-pass-1"})
    assert unknown.status_code == wrong.status_code == 401
    assert "Invalid credentials" in unknown.get_data(as_text=True)
    assert "Invalid credentials" in wrong.get_data(as_text=True)


def test_register_stores_hash_not_password(client, users):
    client.post("/register", data={
        "name": "Ali Veli", "email": "ali@test.com",
        "password": "password123", "role": "STUDENT"})
    stored = users.find_by_email("ali@test.com")
    assert stored.password_hash != "password123"
    assert stored.check_password("password123")


def test_register_rejects_overlong_email(client, users):
    email = "a" * 250 + "@test.com"
    response = client.post("/register", data={
        "name": "Ali", "email": email,
        "password": "password123", "role": "STUDENT"})
    assert response.status_code == 400
    assert users.find_by_email(email) is None


def test_logout_requires_post_and_ends_session(client, seeded, login_as):
    login_as(seeded.student1, Role.STUDENT)
    assert client.get("/logout").status_code == 405
    assert client.get("/dashboard").status_code == 200
    client.post("/logout")
    assert client.get("/dashboard").status_code == 302


def test_request_body_size_is_limited(client):
    response = client.post("/login", data={
        "email": "a@test.com", "password": "x" * (2 * 1024 * 1024)})
    assert response.status_code == 413


def test_listing_escapes_event_titles(client, seeded, events):
    day = (date.today() + timedelta(days=3)).isoformat()
    events.insert(Event(
        title="<script>alert(1)</script>", description="d",
        category=Category.SOCIAL, date=f"{day} 10:00", location="L",
        capacity=5, organizer_id=seeded.organizer1))
    html = client.get("/").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_sql_injection_in_search_params(client, seeded, users):
    response = client.get("/", query_string={
        "q": "' OR 1=1 --",
        "category": "x' OR '1'='1",
        "date": "'; DROP TABLE events; --"})
    assert response.status_code == 200
    assert users.find_by_email("s1@test.com") is not None
    assert "Python Workshop" in client.get("/").get_data(as_text=True)
