from abc import ABC, abstractmethod
from typing import Mapping, Optional
from urllib.parse import urlsplit

from flask import flash, redirect, render_template, request, url_for
from flask_wtf.csrf import CSRFError


class EventlyError(Exception, ABC):
    """Base class for errors raised by Evently's business logic."""

    http_status = 500
    default_message = "An unexpected application error occurred."

    def __init__(self, message: Optional[str] = None):
        self.message = self.default_message if message is None else message
        super().__init__(self.message)

    @abstractmethod
    def to_flash(self) -> str:
        """Return the message that should be shown to the user."""
        return self.message


class ValidationError(EventlyError):
    http_status = 400
    default_message = "Please check the submitted information."

    def __init__(
        self,
        errors: Mapping[str, str],
        message: Optional[str] = None,
    ):
        self.errors = dict(errors)
        if message is None:
            message = "; ".join(str(error) for error in self.errors.values())
        if not message:
            message = self.default_message
        super().__init__(message)

    def to_flash(self) -> str:
        return self.message


class DuplicateRegistrationError(EventlyError):
    http_status = 409
    default_message = "Already registered"

    def to_flash(self) -> str:
        return self.message


class CapacityFullError(EventlyError):
    http_status = 409
    default_message = "Event is at full capacity"

    def to_flash(self) -> str:
        return self.message


class EventNotActiveError(EventlyError):
    http_status = 409
    default_message = "Event is canceled or completed"

    def to_flash(self) -> str:
        return self.message


class PermissionDeniedError(EventlyError):
    http_status = 403
    default_message = "You do not have permission to perform this action."

    def to_flash(self) -> str:
        return self.message


class NotFoundError(EventlyError):
    http_status = 404
    default_message = "Event or registration not found."

    def to_flash(self) -> str:
        return self.message


def _safe_redirect_target() -> str:
    referrer = request.referrer
    if not referrer:
        return url_for("events.index")

    referrer_parts = urlsplit(referrer)
    current_parts = urlsplit(request.host_url)
    if referrer_parts.scheme not in ("", current_parts.scheme):
        return url_for("events.index")
    if referrer_parts.netloc not in ("", current_parts.netloc):
        return url_for("events.index")
    return referrer


def handle_evently_error(error: EventlyError):
    """Flash a domain error and return the user to a safe page."""
    flash(error.to_flash(), "error")
    return redirect(_safe_redirect_target())


def handle_csrf_error(error: CSRFError):
    """Ask the user to retry when a form's security token is not valid."""
    flash("Your session has expired. Please try again.", "error")
    return redirect(_safe_redirect_target())


def handle_forbidden(error):
    """Show a readable page when the user lacks permission."""
    return render_template(
        "error.html",
        heading="Bu sayfaya erişimin yok",
        message="Bu işlem için yetkin bulunmuyor.",
    ), 403


def handle_not_found(error):
    """Show a readable page for an unknown address."""
    return render_template(
        "error.html",
        heading="Sayfa bulunamadı",
        message="Aradığın sayfa taşınmış veya hiç var olmamış olabilir.",
    ), 404


def register_error_handlers(app) -> None:
    """Register handlers for domain exceptions and common HTTP errors."""
    app.register_error_handler(EventlyError, handle_evently_error)
    app.register_error_handler(CSRFError, handle_csrf_error)
    app.register_error_handler(403, handle_forbidden)
    app.register_error_handler(404, handle_not_found)
