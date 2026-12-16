import pytest

from app.errors import (
    CapacityFullError,
    DuplicateRegistrationError,
    EventlyError,
    EventNotActiveError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)


@pytest.mark.parametrize("error_class, status, message", [
    (DuplicateRegistrationError, 409, "Already registered"),
    (CapacityFullError, 409, "Event is at full capacity"),
    (EventNotActiveError, 409, "Event is canceled or completed"),
    (PermissionDeniedError, 403,
     "You do not have permission to perform this action."),
    (NotFoundError, 404, "Event or registration not found."),
])
def test_error_status_and_default_message(error_class, status, message):
    error = error_class()
    assert isinstance(error, EventlyError)
    assert error.http_status == status
    assert error.to_flash() == message


def test_custom_message_overrides_default():
    assert NotFoundError("Event not found.").to_flash() == "Event not found."


def test_validation_error_collects_field_messages():
    error = ValidationError({"title": "Title is required.",
                             "capacity": "Capacity must be at least 1."})
    assert error.http_status == 400
    assert error.errors["title"] == "Title is required."
    assert error.to_flash() == (
        "Title is required.; Capacity must be at least 1.")


def test_validation_error_keeps_a_copy():
    source = {"title": "x"}
    error = ValidationError(source)
    source["title"] = "changed"
    assert error.errors["title"] == "x"


def trigger(app, client, error, **kwargs):
    def view():
        raise error

    app.add_url_rule("/_boom", "boom", view)
    return client.get("/_boom", **kwargs)


def flashed(client):
    with client.session_transaction() as sess:
        return sess.get("_flashes", [])


def test_handler_flashes_message_and_redirects(app, client):
    response = trigger(app, client, CapacityFullError())
    assert response.status_code == 302
    assert response.location == "/"
    assert ("error", "Event is at full capacity") in flashed(client)


def test_handler_returns_to_same_site_referrer(app, client):
    response = trigger(app, client, CapacityFullError(),
                       headers={"Referer": "http://localhost/events/1"})
    assert response.location == "http://localhost/events/1"


@pytest.mark.parametrize("referrer", [
    "https://evil.example/phish",
    "//evil.example/phish",
    "javascript:alert(1)",
])
def test_handler_ignores_external_referrer(app, client, referrer):
    response = trigger(app, client, CapacityFullError(),
                       headers={"Referer": referrer})
    assert response.location == "/"
