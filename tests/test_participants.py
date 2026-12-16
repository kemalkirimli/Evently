import csv
import io

import pytest

from app.models import Role, User


def participants_url(event_id):
    return f"/organizer/events/{event_id}/participants"


@pytest.fixture
def organizer_client(client, seeded, login_as):
    login_as(seeded.organizer1, Role.ORGANIZER)
    return client


def read_csv(client, event_id):
    response = client.get(participants_url(event_id) + ".csv")
    assert response.status_code == 200
    text = response.data.decode("utf-8-sig")
    return list(csv.reader(io.StringIO(text)))


def test_page_lists_people_and_csv_link(organizer_client, seeded, regs):
    regs.insert(
        seeded.student1, seeded.python_event, ts="2026-05-01 09:30:00"
    )
    url = participants_url(seeded.python_event)
    html = organizer_client.get(url).get_data(as_text=True)

    assert "Student One" in html
    assert "s1@test.com" in html
    assert "01.05.2026 09:30" in html
    assert f'href="{url}.csv"' in html


def test_page_without_participants_shows_message(organizer_client, seeded):
    html = organizer_client.get(
        participants_url(seeded.python_event)
    ).get_data(as_text=True)

    assert "henüz kayıt olan yok" in html
    assert "CSV indir" not in html


def test_csv_has_header_and_one_row_per_participant(
    organizer_client, seeded, regs
):
    regs.insert(seeded.student1, seeded.python_event, ts="2026-05-01 09:30:00")
    regs.insert(seeded.student2, seeded.python_event, ts="2026-05-02 10:00:00")
    regs.insert(seeded.student3, seeded.sports_event)

    assert read_csv(organizer_client, seeded.python_event) == [
        ["name", "email", "registration_time"],
        ["Student One", "s1@test.com", "2026-05-01 09:30:00"],
        ["Student Two", "s2@test.com", "2026-05-02 10:00:00"],
    ]


def test_csv_is_downloaded_as_file(organizer_client, seeded):
    response = organizer_client.get(
        participants_url(seeded.python_event) + ".csv"
    )

    assert response.mimetype == "text/csv"
    assert response.headers["Content-Disposition"].startswith("attachment")


def test_csv_starts_with_bom_for_excel(organizer_client, seeded):
    response = organizer_client.get(
        participants_url(seeded.python_event) + ".csv"
    )

    assert response.data.startswith(b"\xef\xbb\xbfname")


@pytest.mark.parametrize("prefix", ["=", "+", "-", "@"])
def test_csv_escapes_formulas(organizer_client, seeded, users, regs, prefix):
    student = users.insert(User(
        name=f"{prefix}1+1", email=f"{prefix}x@test.com", password_hash="x",
        role=Role.STUDENT,
    ))
    regs.insert(student, seeded.python_event)

    row = read_csv(organizer_client, seeded.python_event)[1]

    assert row[:2] == [f"'{prefix}1+1", f"'{prefix}x@test.com"]


@pytest.mark.parametrize("suffix", ["", ".csv"])
def test_other_organizer_and_student_are_forbidden(
    client, seeded, login_as, suffix
):
    url = participants_url(seeded.python_event) + suffix

    login_as(seeded.organizer2, Role.ORGANIZER)
    assert client.get(url).status_code == 403

    login_as(seeded.student1, Role.STUDENT)
    assert client.get(url).status_code == 403


@pytest.mark.parametrize("suffix", ["", ".csv"])
def test_guest_is_redirected_to_login(client, seeded, suffix):
    response = client.get(participants_url(seeded.python_event) + suffix)

    assert response.status_code == 302
    assert response.location.startswith("/login")
