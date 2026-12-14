import pytest

from app import create_app
from app.config import TestConfig

from datetime import date, timedelta
from types import SimpleNamespace
from werkzeug.security import generate_password_hash

from app.models import Category, Event, Role, User
from app.repositories.event_repository import EventRepository
from app.repositories.registration_repository import RegistrationRepository
from app.repositories.user_repository import UserRepository

PASSWORD = "password123"


@pytest.fixture
def app(tmp_path):
    class Cfg(TestConfig):
        DATABASE = str(tmp_path / "test.db")

    return create_app(Cfg)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    return app.extensions["evently_db"]


@pytest.fixture
def users(db):
    return UserRepository(db)


@pytest.fixture
def events(db):
    return EventRepository(db)


@pytest.fixture
def regs(db):
    return RegistrationRepository(db)


def future_date(days=5, hour="18:00"):
    day = (date.today() + timedelta(days=days)).isoformat()
    return f"{day} {hour}"


@pytest.fixture
def seeded(users, events):
    """2 organizatör, 3 öğrenci, 3 etkinlik. Şifre: PASSWORD."""
    password_hash = generate_password_hash(PASSWORD)

    def add_user(name, email, role):
        return users.insert(User(name=name, email=email,
                                 password_hash=password_hash, role=role))

    def add_event(title, category, organizer_id, capacity, days):
        return events.insert(Event(
            title=title, description=title + " aciklama",
            category=category, date=future_date(days), location="Salon",
            capacity=capacity, organizer_id=organizer_id))

    org1 = add_user("Organizer One", "org1@test.com", Role.ORGANIZER)
    org2 = add_user("Organizer Two", "org2@test.com", Role.ORGANIZER)

    return SimpleNamespace(
        password=PASSWORD,
        organizer1=org1,
        organizer2=org2,
        student1=add_user("Student One", "s1@test.com", Role.STUDENT),
        student2=add_user("Student Two", "s2@test.com", Role.STUDENT),
        student3=add_user("Student Three", "s3@test.com", Role.STUDENT),
        python_event=add_event("Python Workshop", Category.ACADEMIC,
                               org1, 5, 5),
        small_event=add_event("Satranc Turnuvasi", Category.SOCIAL,
                              org1, 1, 6),
        sports_event=add_event("Futbol Turnuvasi", Category.SPORTS,
                               org2, 10, 7),
    )


@pytest.fixture
def login_as(client):
    """Formu doldurmadan oturum açar: login_as(user_id, Role.STUDENT)."""
    def _login(user_id, role):
        with client.session_transaction() as sess:
            sess["user_id"] = user_id
            sess["role"] = getattr(role, "value", role)
    return _login
