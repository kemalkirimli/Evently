import pytest
from flask import render_template_string

from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService


@pytest.fixture
def page(app):
    # Ana sayfa henuz base.html kullanmiyor, navbar'i test etmek icin bos bir sayfa
    app.add_url_rule(
        "/_navbar", "navbar_page",
        lambda: render_template_string("{% extends 'base.html' %}"),
    )
    return "/_navbar"


def create_user(app, role, email):
    service = AuthService(UserRepository(app.extensions["evently_db"]))
    return service.register_user("Test Kullanici", email, "password123", role)


def log_in(client, user):
    with client.session_transaction() as sess:
        sess["user_id"] = user.user_id
        sess["role"] = user.role.value


def test_guest_sees_login_and_register(client, page):
    html = client.get(page).get_data(as_text=True)

    assert "Giriş" in html
    assert "Kayıt" in html
    assert "Çıkış" not in html


def test_student_sees_name_and_logout(app, client, page):
    log_in(client, create_user(app, "STUDENT", "student@test.com"))
    html = client.get(page).get_data(as_text=True)

    assert "Test Kullanici" in html
    assert "Çıkış" in html
    assert "Giriş" not in html


def test_dashboard_link_matches_role(app, client, page):
    app.add_url_rule("/dashboard", "dashboard.student", lambda: "")
    app.add_url_rule("/organizer/dashboard", "dashboard.organizer", lambda: "")

    log_in(client, create_user(app, "STUDENT", "student@test.com"))
    html = client.get(page).get_data(as_text=True)
    assert "Kayıtlarım" in html
    assert "Panelim" not in html

    log_in(client, create_user(app, "ORGANIZER", "organizer@test.com"))
    html = client.get(page).get_data(as_text=True)
    assert "Panelim" in html
    assert "Kayıtlarım" not in html


def test_dashboard_link_hidden_until_route_exists(app, client, page):
    log_in(client, create_user(app, "STUDENT", "student@test.com"))
    html = client.get(page).get_data(as_text=True)

    assert "Kayıtlarım" not in html


def test_logout_returns_to_guest_menu(app, client, page):
    log_in(client, create_user(app, "ORGANIZER", "organizer@test.com"))

    response = client.post("/logout")
    assert response.status_code == 302

    html = client.get(page).get_data(as_text=True)
    assert "Giriş" in html
    assert "Çıkış" not in html
