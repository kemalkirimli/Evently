import re

import pytest

from app import create_app, load_secret_key
from app.config import TestConfig
from app.models import Role

LOGIN_DATA = {"email": "s1@test.com", "password": "password123"}


@pytest.fixture
def app(tmp_path):
    class CsrfConfig(TestConfig):
        DATABASE = str(tmp_path / "test.db")
        WTF_CSRF_ENABLED = True

    return create_app(CsrfConfig)


def get_token(client, url):
    html = client.get(url).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


@pytest.mark.parametrize("user, role, url", [
    (None, None, "/login"),
    (None, None, "/register"),
    ("student1", Role.STUDENT, "/events/{event_id}"),
    ("student1", Role.STUDENT, "/dashboard"),
    ("organizer1", Role.ORGANIZER, "/organizer/dashboard"),
    ("organizer1", Role.ORGANIZER, "/organizer/events/new"),
    ("organizer1", Role.ORGANIZER, "/organizer/events/{event_id}/edit"),
])
def test_every_post_form_has_token(
    client, seeded, regs, login_as, user, role, url
):
    regs.insert(seeded.student1, seeded.small_event)
    if user:
        login_as(getattr(seeded, user), role)
    html = client.get(
        url.format(event_id=seeded.python_event)
    ).get_data(as_text=True)

    forms = re.findall(
        r'<form[^>]*method="post".*?</form>', html, flags=re.DOTALL
    )
    assert forms
    assert all('name="csrf_token"' in form for form in forms)


@pytest.mark.parametrize("data", [{}, {"csrf_token": "forged"}])
def test_post_without_valid_token_changes_nothing(
    client, seeded, events, login_as, data
):
    login_as(seeded.organizer1, Role.ORGANIZER)
    response = client.post(
        f"/organizer/events/{seeded.python_event}/cancel",
        data=data,
        headers={"Referer": "https://evil.example/"},
        follow_redirects=True,
    )

    assert "Your session has expired" in response.get_data(as_text=True)
    assert events.find_by_id(seeded.python_event).is_active()


def test_post_with_token_is_accepted(client, seeded, events, login_as):
    login_as(seeded.organizer1, Role.ORGANIZER)
    token = get_token(client, "/organizer/dashboard")
    client.post(
        f"/organizer/events/{seeded.python_event}/cancel",
        data={"csrf_token": token},
    )

    assert not events.find_by_id(seeded.python_event).is_active()


def test_login_works_with_token_and_sets_safe_cookie(client, seeded):
    token = get_token(client, "/login")
    response = client.post(
        "/login", data={**LOGIN_DATA, "csrf_token": token}
    )

    assert response.location == "/dashboard"
    cookie = response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie


def test_secret_key_is_random_and_kept_between_runs(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()

    key = load_secret_key(first)

    assert len(key) == 64
    assert load_secret_key(first) == key
    assert load_secret_key(second) != key
