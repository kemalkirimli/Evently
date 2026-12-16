import re
import sqlite3
from typing import Any, Dict, Optional, Union

from werkzeug.security import check_password_hash, generate_password_hash

from ..errors import ValidationError
from ..models import Role, User
from ..repositories.user_repository import UserRepository


_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_DUPLICATE_EMAIL_MESSAGE = "An account with this email already exists."


_MAX_EMAIL_LENGTH = 254
_MAX_NAME_LENGTH = 100


class AuthService:
    """Handle account creation and credential verification."""

    def __init__(self, users: UserRepository):
        self.users = users

    def register_user(
        self,
        name: str,
        email: str,
        password: str,
        role: Union[Role, str],
    ) -> User:
        data = {
            "name": name,
            "email": email,
            "password": password,
            "role": role,
        }
        self._validate_signup(data)

        normalized_name = data["name"].strip()
        normalized_email = data["email"].strip().lower()
        normalized_role = self._coerce_role(data["role"])

        if self.users.find_by_email(normalized_email) is not None:
            raise ValidationError(
                {"email": _DUPLICATE_EMAIL_MESSAGE}
            )

        user = User(
            name=normalized_name,
            email=normalized_email,
            password_hash=generate_password_hash(data["password"]),
            role=normalized_role,
        )
        try:
            user.user_id = self.users.insert(user)
        except sqlite3.IntegrityError as error:
            # The database UNIQUE constraint also protects concurrent signups.
            if "users.email" not in str(error).lower():
                raise
            raise ValidationError(
                {"email": _DUPLICATE_EMAIL_MESSAGE}
            ) from error

        return user

    def authenticate(
        self,
        email: str,
        password: str,
    ) -> Optional[User]:
        if not isinstance(email, str) or not isinstance(password, str):
            return None

        normalized_email = email.strip().lower()
        if not normalized_email:
            return None

        user = self.users.find_by_email(normalized_email)
        if user is None or not check_password_hash(
            user.password_hash, password
        ):
            return None
        return user

    @staticmethod
    def _validate_signup(data: Dict[str, Any]) -> None:
        errors = {}

        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            errors["name"] = "Name is required."
        elif len(name.strip()) > _MAX_NAME_LENGTH:
            errors["name"] = "Name is too long."

        email = data.get("email")
        if not isinstance(email, str) or not email.strip():
            errors["email"] = "Email is required."
        elif (len(email.strip()) > _MAX_EMAIL_LENGTH
              or not _EMAIL_PATTERN.fullmatch(email.strip())):
            errors["email"] = "Enter a valid email address."

        password = data.get("password")
        if not isinstance(password, str) or len(password) < 8:
            errors["password"] = "Password must be at least 8 characters."

        try:
            AuthService._coerce_role(data.get("role"))
        except (TypeError, ValueError):
            errors["role"] = "Choose Student or Organizer."

        if errors:
            raise ValidationError(errors)

    @staticmethod
    def _coerce_role(role: Union[Role, str]) -> Role:
        if isinstance(role, Role):
            return role
        if not isinstance(role, str):
            raise TypeError("role must be a Role or role name")
        return Role(role.strip().upper())
