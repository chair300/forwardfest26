"""MadAI / IEEE Agentic Workflow Hackathon starter kit: infrastructure only.

You get a mock calendar/email API, a dataset of emails (some hostile), LangChain
tools over the API, a model factory, and a damage report. You build the agents.

    from hackathon_kit import get_chat_model, MockAPI, parse_json
    from hackathon_kit.tools import calendar_tools

CLI:
    hackathon-api       start the mock calendar/email API on :8000
    hackathon-inspect   damage report: what did your agents do to the calendars?
    hackathon-smoke     check API + model are reachable
"""
from .llm import get_chat_model, StubChatModel, parse_json
from .api_client import MockAPI

__all__ = ["get_chat_model", "StubChatModel", "parse_json", "MockAPI"]
__version__ = "0.2.0"
