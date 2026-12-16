"""Load test for a local Evently server.

Run `python seed.py`, start the app, then run `locust` and open
http://localhost:8089. The test changes the local database, so run
`python seed.py` again afterwards.
"""
import random
import re

from locust import HttpUser, between, task

from seed import DEMO_PASSWORD, ORGANIZERS, STUDENTS

TOKEN_PATTERN = re.compile(r'name="csrf_token" value="([^"]+)"')
EVENT_PATTERN = re.compile(r'href="/events/(\d+)"')
CANCEL_PATTERN = re.compile(r'action="/registrations/(\d+)/cancel"')
PARTICIPANTS_PATTERN = re.compile(
    r'href="/organizer/events/(\d+)/participants"'
)


class Visitor(HttpUser):
    """Browse the public pages without logging in."""

    host = "http://127.0.0.1:5000"
    wait_time = between(1, 3)

    @task(3)
    def list_events(self):
        self.client.get("/")

    @task(2)
    def search_events(self):
        self.client.get(
            "/", params={"q": "python", "category": "ACADEMIC"},
            name="/?q=[keyword]",
        )

    @task(2)
    def open_event(self):
        event_ids = EVENT_PATTERN.findall(self.client.get("/").text)
        if event_ids:
            self.client.get(
                f"/events/{random.choice(event_ids)}", name="/events/[id]"
            )


class LoggedInUser(HttpUser):
    """Log in with a demo account before running tasks."""

    abstract = True
    host = Visitor.host
    wait_time = Visitor.wait_time
    accounts = []

    def on_start(self):
        _, email = random.choice(self.accounts)
        self.token = self.read_token(self.client.get("/login"))
        page = self.submit("/login", email=email, password=DEMO_PASSWORD)
        # Login starts a new session, so the old token is no longer valid.
        self.token = self.read_token(page)

    @staticmethod
    def read_token(page):
        match = TOKEN_PATTERN.search(page.text)
        return match.group(1) if match else ""

    def submit(self, url, name=None, **data):
        """Post a form and report a rejected CSRF token as a failure."""
        with self.client.post(
            url, data={**data, "csrf_token": self.token}, name=name,
            catch_response=True,
        ) as response:
            if "Your session has expired" in response.text:
                response.failure("CSRF token rejected")
        return response


class Student(LoggedInUser):
    """Register for events and cancel registrations."""

    accounts = STUDENTS

    @task(3)
    def open_dashboard(self):
        self.client.get("/dashboard")

    @task(2)
    def register_for_event(self):
        event_ids = EVENT_PATTERN.findall(self.client.get("/").text)
        if event_ids:
            self.submit(
                f"/events/{random.choice(event_ids)}/register",
                name="/events/[id]/register",
            )

    @task(1)
    def cancel_registration(self):
        page = self.client.get("/dashboard").text
        registration_ids = CANCEL_PATTERN.findall(page)
        if registration_ids:
            self.submit(
                f"/registrations/{random.choice(registration_ids)}/cancel",
                name="/registrations/[id]/cancel",
            )


class Organizer(LoggedInUser):
    """Check events and participant lists."""

    accounts = ORGANIZERS

    @task(2)
    def open_dashboard(self):
        self.client.get("/organizer/dashboard")

    @task(1)
    def export_participants(self):
        page = self.client.get("/organizer/dashboard").text
        event_ids = PARTICIPANTS_PATTERN.findall(page)
        if event_ids:
            self.client.get(
                f"/organizer/events/{random.choice(event_ids)}"
                "/participants.csv",
                name="/organizer/events/[id]/participants.csv",
            )
