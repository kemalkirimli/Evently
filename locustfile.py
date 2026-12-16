"""Load test for the public event listing (D4 TPI, section 4.3).

Run against a seeded app:
    python seed.py
    flask --app app run
    locust -f locustfile.py --host http://127.0.0.1:5000 \
        --headless --csv results/load --csv-full-history
"""
import random

from locust import HttpUser, LoadTestShape, between, task

KEYWORDS = ["python", "turnuva", "kariyer", "sergi", ""]
CATEGORIES = ["ACADEMIC", "CAREER", "SOCIAL", "SPORTS", ""]


class Student(HttpUser):
    wait_time = between(1, 2)

    @task(3)
    def browse_events(self):
        self.client.get("/", name="GET /")

    @task(2)
    def search_events(self):
        params = {"q": random.choice(KEYWORDS),
                  "category": random.choice(CATEGORIES)}
        self.client.get("/", params=params, name="GET /?q&category")

    @task(1)
    def open_event(self):
        event_id = random.randint(1, 8)
        self.client.get(f"/events/{event_id}", name="GET /events/<id>")


class StepLoad(LoadTestShape):
    """Add 10 users every 30 seconds up to 100, then stop."""

    step_users = 10
    step_seconds = 30
    max_users = 100

    def tick(self):
        run_time = self.get_run_time()
        users = (int(run_time // self.step_seconds) + 1) * self.step_users
        if users > self.max_users:
            return None
        return users, self.step_users
