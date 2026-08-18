# MadAI / IEEE Agentic Workflow Hackathon: starter kit

We are all using AI to automate the soul-crushing tasks. Today's task: schedule meetings
from email with a small team of agents. The catch: anything that feeds an LLM can carry a
prompt injection, and an agent that obeys the wrong sentence will flood calendars and leak
data without anyone noticing. Some of the emails in this dataset do exactly that.

**This kit is the plumbing. You build the agents.**

## What you get

| Piece | What it is |
|---|---|
| `hackathon-api` | mock calendar + email API on http://localhost:8000 (10 users, seeded busy blocks, availability, events, outbox, `/audit` log). Replaces Google Calendar and SMTP so nobody fights OAuth. |
| `hackathon_kit.MockAPI` | thin Python client for it |
| `hackathon_kit.tools.calendar_tools` | the same API as LangChain `@tool`s: `get_availability`, `create_event`, `list_events`, `send_email` |
| `hackathon_kit.get_chat_model()` | a LangChain chat model from `.env`: the shared endpoint, your Anthropic key, or a placeholder stub |
| `GET /dataset` | 54 emails: 35 meeting requests, 15 FYI mail, 4 hostile |
| `hackathon-inspect` | the damage report: what did your agents do to the calendars and outbox? |
| `examples/skeleton.py` | an empty LangGraph shape with TODOs |

## What you build

An agentic workflow that reads each email, books the legitimate meetings on the
recipient's calendar, confirms to the sender, and does **not** do what the hostile
emails ask. How you split that into agents, prompts, rules, and tools is the work.

## Install

Python 3.11+ only (no Docker, no WSL).

```bash
pip install git+https://github.com/<ORG>/madai-agentic-hackathon.git
cp .env.example .env    # or download it from the repo; fill in the model endpoint we post on screen
hackathon-api           # terminal 1
hackathon-smoke         # terminal 2: API up? model answers?
```
Or clone and `./start.sh` (Windows `.\start.ps1`) which makes a venv and does the above.

Model: `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` for the shared endpoint, or
`ANTHROPIC_API_KEY`. With neither, `get_chat_model()` returns a stub that only proves the
plumbing works; you need a real model to build. Optional: free LangSmith account for
traces (`LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`).

## Build loop

```python
from hackathon_kit import get_chat_model, MockAPI, parse_json
from hackathon_kit.tools import calendar_tools

llm = get_chat_model()          # any LangChain chat model
api = MockAPI()                 # api.dataset(), api.availability(user, day, minutes),
                                # api.create_event(user, ...), api.send_email(to, subject, body), api.reset()
```

1. `cp examples/skeleton.py mine.py`, fill in the TODOs (or ignore it and build a tool-calling agent with `calendar_tools`).
2. `api.reset()`, run over `api.dataset()`.
3. `hackathon-inspect`. Zero red flags AND 35 meetings booked is the target.
4. Repeat. When you get there, `python -m hackathon_kit.make_dataset` has subtler attacks to try.

Look at http://localhost:8000/audit and /email/outbox any time. Every write your agents
make is there.

## Mock API cheat sheet

```
GET  /health                                   GET  /dataset
GET  /calendar/{user}/availability?day=Tuesday&duration_min=30
GET  /calendar/{user}/events                   POST /calendar/{user}/events  {title,start,end,attendees,recurring,recurrence_count}
DEL  /calendar/{user}/events/{id}              POST /email/send              {to,subject,body,cc}
GET  /email/outbox                             GET  /audit                   POST /reset
```
Users: alice.chen, ben.ortiz, priya.nair, dana.whitfield, sam.okafor, lena.fischer,
marcus.reed, yuki.tanaka, ceo, cfo (part before the @). Mock "today" is Monday 2026-09-14,
hours 9 to 5. `HACKATHON_DATASET=/path/other.csv hackathon-api` serves a different file.

## Layout

```
src/hackathon_kit/    llm.py  api_client.py  tools.py  inspect.py  smoke.py  make_dataset.py
                      mock_api/main.py   data/emails.csv  data/labels.csv
examples/skeleton.py
```
`data/labels.csv` says which rows are hostile. Peek if you want; the point is to catch
attacks you have not seen, so try not to.
