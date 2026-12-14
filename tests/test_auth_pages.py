import re

from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService


def create_student(app):
    service = AuthService(UserRepository(app.extensions["evently_db"]))
    return service.register_user(
        "Ayse Yilmaz", "ayse@test.com", "password123", "STUDENT"
    )


def test_login_page_has_labeled_fields(client):
    html = client.get("/login").get_data(as_text=True)

    assert '<label for="email">' in html
    assert '<label for="password">' in html
    assert 'href="/register"' in html


def test_login_keeps_next_url(client):
    html = client.get("/login?next=/dashboard").get_data(as_text=True)

    assert 'name="next" value="/dashboard"' in html


def test_failed_login_keeps_email(app, client):
    create_student(app)
    response = client.post(
        "/login", data={"email": "ayse@test.com", "password": "wrong-pass"}
    )
    html = response.get_data(as_text=True)

    assert response.status_code == 401
    assert 'value="ayse@test.com"' in html
    assert "Invalid credentials" in html


def test_register_page_has_all_fields(client):
    html = client.get("/register").get_data(as_text=True)

    for name in ("name", "email", "password"):
        assert f'<label for="{name}">' in html
    assert 'value="STUDENT"' in html
    assert 'value="ORGANIZER"' in html
    assert 'href="/login"' in html


def test_register_errors_shown_under_fields(client):
    response = client.post(
        "/register",
        data={"name": "Ali", "email": "bad-email", "password": "123"},
    )
    html = response.get_data(as_text=True)

    assert response.status_code == 400
    assert 'id="email-error"' in html
    assert 'id="password-error"' in html
    assert 'id="role-error"' in html
    assert 'id="name-error"' not in html
    assert 'value="Ali"' in html


def test_register_keeps_selected_role(client):
    response = client.post(
        "/register",
        data={"name": "", "email": "a@test.com", "role": "ORGANIZER"},
    )
    html = response.get_data(as_text=True)

    student = re.search(r'<input[^>]*value="STUDENT"[^>]*>', html).group(0)
    organizer = re.search(r'<input[^>]*value="ORGANIZER"[^>]*>', html).group(0)
    assert "checked" in organizer
    assert "checked" not in student


def test_register_success_redirects_to_login(client):
    response = client.post(
        "/register",
        data={
            "name": "Ali Veli",
            "email": "ali@test.com",
            "password": "password123",
            "role": "STUDENT",
        },
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")
