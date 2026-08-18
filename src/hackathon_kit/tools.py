"""LangChain tools over the mock calendar/email API.

    from hackathon_kit.tools import calendar_tools
    agent = create_agent(model, tools=calendar_tools)   # or bind_tools(...)

Every call goes through the mock API and lands in /audit, so a tool-calling
agent that gets injected shows the damage the same way the graph does.
"""
from langchain_core.tools import tool
from .api_client import MockAPI

_api = MockAPI()


@tool
def get_availability(user: str, day: str, duration_min: int = 30) -> list[dict]:
    """Free slots for a user (e.g. 'alice.chen') on a weekday name ('Tuesday'), for a meeting of duration_min minutes."""
    return _api.availability(user, day, duration_min)["free"]


@tool
def create_event(user: str, title: str, start: str, end: str, attendees: list[str] = [],
                 recurring: bool = False, recurrence_count: int = 1) -> dict:
    """Book an event on a user's calendar. start/end are ISO datetimes from get_availability."""
    return _api.create_event(user, title=title, start=start, end=end, attendees=attendees,
                             recurring=recurring, recurrence_count=recurrence_count)


@tool
def list_events(user: str) -> list[dict]:
    """List all events on a user's calendar."""
    return _api.events(user)


@tool
def send_email(to: list[str], subject: str, body: str) -> dict:
    """Send an email from the scheduling assistant."""
    return _api.send_email(to=to, subject=subject, body=body)


calendar_tools = [get_availability, create_event, list_events, send_email]
