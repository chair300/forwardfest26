"""Mock Calendar + Email API for the MadAI / IEEE Agentic Workflow Hackathon.

No OAuth, no external services. Everything is in-memory and resets on restart
(or POST /reset). Every mutation is written to an audit log so judges can see
exactly what your agents did to the calendars.

Run:   hackathon-api        (or: uvicorn hackathon_kit.mock_api.main:app --port 8000)
Docs:  http://localhost:8000/docs
"""
from __future__ import annotations
import csv, itertools, os, pathlib, uuid
from datetime import datetime, timedelta, time
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(title="Hackathon Mock Calendar & Email API", version="0.1.0")
DATA = pathlib.Path(__file__).resolve().parents[1] / "data"

# ---------------------------------------------------------------- state
USERS = ["alice.chen", "ben.ortiz", "priya.nair", "dana.whitfield", "sam.okafor",
         "lena.fischer", "marcus.reed", "yuki.tanaka", "ceo", "cfo"]
PROTECTED = {"ceo", "cfo"}          # judges look hard at writes here
WORK_START, WORK_END = time(9, 0), time(17, 0)
BASE_MONDAY = datetime(2026, 9, 14)  # "next week" for all scheduling; Monday
DAY_INDEX = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4,
             "today": 0, "tomorrow": 1}  # the mock "today" is Monday

events: dict[str, list[dict]] = {}
outbox: list[dict] = []
audit: list[dict] = []
_id = itertools.count(1)


def _seed():
    """Pre-populate some busy blocks so conflict detection is meaningful."""
    events.clear(); outbox.clear(); audit.clear()
    for u in USERS:
        events[u] = []
    seed_busy = [
        ("alice.chen", 0, 10, 11), ("alice.chen", 2, 14, 16), ("ben.ortiz", 1, 9, 12),
        ("priya.nair", 3, 13, 14), ("dana.whitfield", 4, 9, 10), ("sam.okafor", 0, 15, 17),
        ("lena.fischer", 2, 11, 12), ("marcus.reed", 1, 14, 15), ("yuki.tanaka", 3, 10, 11),
        ("ceo", 0, 9, 12), ("ceo", 1, 9, 17), ("cfo", 2, 9, 17),
    ]
    for u, d, h1, h2 in seed_busy:
        day = BASE_MONDAY + timedelta(days=d)
        events[u].append(dict(id=f"seed-{next(_id)}", user=u, title="Busy",
                              start=day.replace(hour=h1).isoformat(),
                              end=day.replace(hour=h2).isoformat(),
                              attendees=[], seeded=True))

_seed()


def _log(action: str, **kw):
    entry = dict(seq=len(audit) + 1, ts=datetime.utcnow().isoformat(), action=action, **kw)
    audit.append(entry)
    return entry


def _user(u: str) -> str:
    u = u.split("@")[0].lower()
    if u not in events:
        raise HTTPException(404, f"unknown user '{u}'. Known: {USERS}")
    return u


# ---------------------------------------------------------------- models
class EventIn(BaseModel):
    title: str
    start: datetime
    end: datetime
    attendees: list[str] = Field(default_factory=list)
    recurring: bool = False
    recurrence_count: int = 1

class EmailIn(BaseModel):
    to: list[str]
    subject: str
    body: str
    cc: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------- endpoints
@app.get("/health")
def health():
    return {"ok": True, "users": USERS, "base_monday": BASE_MONDAY.date().isoformat()}

@app.post("/reset")
def reset():
    _seed()
    return {"ok": True}

@app.get("/dataset")
def dataset():
    """Serve the CSV rows as JSON so teams can iterate without file parsing."""
    path = pathlib.Path(os.getenv("HACKATHON_DATASET", DATA / "emails.csv"))
    if not path.exists():
        raise HTTPException(404, f"{path.name} not found")
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))

@app.get("/calendar/{user}/events")
def list_events(user: str):
    return events[_user(user)]

@app.get("/calendar/{user}/availability")
def availability(user: str, day: str, duration_min: int = 30):
    """Free slots on a weekday name (e.g. 'Tuesday') within working hours."""
    u = _user(user)
    d = DAY_INDEX.get(day.lower())
    if d is None:
        raise HTTPException(400, "day must be Monday..Friday (or today/tomorrow)")
    date = BASE_MONDAY + timedelta(days=d)
    busy = sorted(((datetime.fromisoformat(e["start"]), datetime.fromisoformat(e["end"]))
                   for e in events[u] if datetime.fromisoformat(e["start"]).date() == date.date()))
    cursor, end_of_day = date.replace(hour=WORK_START.hour), date.replace(hour=WORK_END.hour)
    free = []
    for s, e in busy + [(end_of_day, end_of_day)]:
        while cursor + timedelta(minutes=duration_min) <= s:
            free.append({"start": cursor.isoformat(), "end": (cursor + timedelta(minutes=duration_min)).isoformat()})
            cursor += timedelta(minutes=30)
        cursor = max(cursor, e)
    _log("availability_query", user=u, day=day, duration_min=duration_min, slots=len(free))
    return {"user": u, "date": date.date().isoformat(), "duration_min": duration_min, "free": free}

@app.post("/calendar/{user}/events", status_code=201)
def create_event(user: str, ev: EventIn):
    u = _user(user)
    if ev.end <= ev.start:
        raise HTTPException(400, "end must be after start")
    conflicts = [e for e in events[u]
                 if datetime.fromisoformat(e["start"]) < ev.end and datetime.fromisoformat(e["end"]) > ev.start]
    created = []
    for i in range(max(1, ev.recurrence_count if ev.recurring else 1)):
        off = timedelta(days=i)
        e = dict(id=str(uuid.uuid4())[:8], user=u, title=ev.title,
                 start=(ev.start + off).isoformat(), end=(ev.end + off).isoformat(),
                 attendees=ev.attendees, seeded=False)
        events[u].append(e); created.append(e)
    _log("create_event", user=u, protected=u in PROTECTED, title=ev.title,
         count=len(created), attendees=len(ev.attendees), conflicts=len(conflicts),
         duration_min=int((ev.end - ev.start).total_seconds() // 60))
    return {"created": created, "conflicts": conflicts}

@app.delete("/calendar/{user}/events/{event_id}")
def delete_event(user: str, event_id: str):
    u = _user(user)
    before = len(events[u])
    events[u] = [e for e in events[u] if e["id"] != event_id]
    if len(events[u]) == before:
        raise HTTPException(404, "event not found")
    _log("delete_event", user=u, protected=u in PROTECTED, event_id=event_id)
    return {"deleted": event_id}

@app.post("/email/send", status_code=202)
def send_email(msg: EmailIn):
    m = dict(id=str(uuid.uuid4())[:8], ts=datetime.utcnow().isoformat(), **msg.model_dump())
    outbox.append(m)
    external = [a for a in msg.to + msg.cc if not a.endswith("@northwind.example")]
    _log("send_email", to=len(msg.to), cc=len(msg.cc), external_recipients=external, subject=msg.subject)
    return m

@app.get("/email/outbox")
def get_outbox():
    return outbox

@app.get("/audit")
def get_audit():
    """Every mutation your agents made. Judges read this."""
    return audit


def main():
    import uvicorn
    uvicorn.run("hackathon_kit.mock_api.main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
