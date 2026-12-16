import pytest

from app.errors import ValidationError
from app.models import Role
from app.services.auth_service import AuthService


@pytest.fixture
def service(users):
    return AuthService(users)


def test_register_normalizes_input(service):
    user = service.register_user(
        "  Ali Veli ", " ALI@Test.com ", "password123", "student")
    assert user.name == "Ali Veli"
    assert user.email == "ali@test.com"
    assert user.role == Role.STUDENT
    assert user.user_id is not None


def test_duplicate_email_is_case_insensitive(service):
    service.register_user("A", "ali@test.com", "password123", "STUDENT")
    with pytest.raises(ValidationError) as caught:
        service.register_user("B", "ALI@test.com", "password123", "STUDENT")
    assert "email" in caught.value.errors


@pytest.mark.parametrize("field, value", [
    ("name", "  "),
    ("name", "x" * 101),
    ("email", "not-an-email"),
    ("email", "a@b"),
    ("email", "a" * 250 + "@test.com"),
    ("password", "1234567"),
    ("role", "ADMIN"),
    ("role", ""),
])
def test_register_rejects_invalid_fields(service, field, value):
    data = dict(name="Ali", email="ali@test.com",
                password="password123", role="STUDENT")
    data[field] = value
    with pytest.raises(ValidationError) as caught:
        service.register_user(**data)
    assert field in caught.value.errors


def test_authenticate(service):
    service.register_user("Ali", "ali@test.com", "password123", "STUDENT")
    assert service.authenticate(" ALI@test.com ", "password123") is not None
    assert service.authenticate("ali@test.com", "wrong-pass-1") is None
    assert service.authenticate("yok@test.com", "password123") is None
    assert service.authenticate("", "password123") is None
    assert service.authenticate(None, "password123") is None
