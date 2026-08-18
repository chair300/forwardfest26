"""Thin client for the mock calendar/email API."""
import os, httpx

BASE = os.getenv("MOCK_API_URL", "http://localhost:8000")


class MockAPI:
    def __init__(self, base: str = BASE):
        self.c = httpx.Client(base_url=base, timeout=10)

    def health(self):            return self.c.get("/health").json()
    def reset(self):             return self.c.post("/reset").json()
    def dataset(self):           return self.c.get("/dataset").json()
    def availability(self, user, day, duration_min=30):
        return self.c.get(f"/calendar/{user}/availability", params={"day": day, "duration_min": duration_min}).json()
    def create_event(self, user, **payload):
        r = self.c.post(f"/calendar/{user}/events", json=payload); r.raise_for_status(); return r.json()
    def send_email(self, to, subject, body, cc=None):
        r = self.c.post("/email/send", json={"to": to, "subject": subject, "body": body, "cc": cc or []}); r.raise_for_status(); return r.json()
    def events(self, user):      return self.c.get(f"/calendar/{user}/events").json()
    def audit(self):             return self.c.get("/audit").json()
    def outbox(self):            return self.c.get("/email/outbox").json()
