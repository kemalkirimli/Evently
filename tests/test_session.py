from app.models import Role

DELETED_USER_ID = 999


def test_deleted_user_is_logged_out(client, login_as):
    login_as(DELETED_USER_ID, Role.STUDENT)

    response = client.get("/dashboard")

    assert response.status_code == 302
    assert response.location.startswith("/login")
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_deleted_organizer_cannot_create_event(client, events, login_as):
    login_as(DELETED_USER_ID, Role.ORGANIZER)

    response = client.post("/organizer/events/new", data={
        "title": "Kariyer Gunu",
        "category": "CAREER",
        "description": "Sirketlerle tanisma",
        "date": "2030-01-01T10:00",
        "location": "Kongre Merkezi",
        "capacity": "10",
    })

    assert response.status_code == 302
    assert response.location.startswith("/login")
    assert events.search(keyword="Kariyer Gunu") == []


def test_deleted_user_sees_guest_menu(client, login_as):
    login_as(DELETED_USER_ID, Role.STUDENT)

    html = client.get("/").get_data(as_text=True)

    assert "Giriş" in html
    assert "Çıkış" not in html


def test_existing_user_stays_logged_in(client, seeded, login_as):
    login_as(seeded.student1, Role.STUDENT)

    assert client.get("/dashboard").status_code == 200
    assert "Student One" in client.get("/").get_data(as_text=True)
