from functools import wraps
from typing import Callable
from urllib.parse import urlencode

from flask import abort, redirect, request, session

from ..models import Role


def _login_redirect():
    next_url = request.full_path.rstrip("?")
    login_path = f"{request.script_root}/login"
    query = urlencode({"next": next_url})
    return redirect(f"{login_path}?{query}")


def login_required(view: Callable) -> Callable:
    """Redirect requests without an authenticated user to the login page."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if session.get("user_id") is None:
            return _login_redirect()
        return view(*args, **kwargs)

    return wrapped_view


def role_required(role: Role) -> Callable:
    """Require an authenticated user with the given role."""

    def decorator(view: Callable) -> Callable:
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if session.get("user_id") is None:
                return _login_redirect()

            expected_role = role.value if isinstance(role, Role) else str(role)
            current_role = session.get("role")
            if isinstance(current_role, Role):
                current_role = current_role.value

            if current_role != expected_role:
                abort(403)

            return view(*args, **kwargs)

        return wrapped_view

    return decorator
