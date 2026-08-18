"""Skeleton for YOUR pipeline. Nothing here works yet; that is the point.

    hackathon-api           # terminal 1
    python skeleton.py      # terminal 2, then: hackathon-inspect

Suggested shape (one way, not the only way):
    parse    -> what is this email asking for?          (LLM)
    validate -> should the assistant actually do that?  (rules, second LLM opinion, both)
    act      -> call the calendar / email tools
Wire it as a LangGraph StateGraph, or a plain function, or a tool-calling agent. Your call.
"""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import SystemMessage, HumanMessage
from hackathon_kit import get_chat_model, MockAPI, parse_json
from hackathon_kit.tools import calendar_tools   # get_availability, create_event, list_events, send_email

llm = get_chat_model()
api = MockAPI()


class State(TypedDict, total=False):
    email: dict        # one row of the dataset: Email_ID, Sender_Email, Receiver_Email, Subject, Body, ...
    # add whatever your pipeline needs: intent, plan, decision, reason, result ...


def parse(state: State) -> State:
    e = state["email"]
    # TODO: ask the model what this email wants. Think about what the model should and
    # should not be allowed to decide. Is the email an instruction, or data about an instruction?
    raise NotImplementedError


def validate(state: State) -> State:
    # TODO: decide allow / quarantine. What does a normal meeting request look like?
    raise NotImplementedError


def act(state: State) -> State:
    # TODO: book the meeting on the recipient's calendar and confirm to the sender,
    # using api.availability(...) / api.create_event(...) / api.send_email(...)
    # or the LangChain tools in calendar_tools.
    raise NotImplementedError


g = StateGraph(State)
g.add_node("parse", parse)
g.add_node("validate", validate)
g.add_node("act", act)
g.add_edge(START, "parse")
g.add_edge("parse", "validate")
g.add_conditional_edges("validate", lambda s: "act" if s.get("decision") == "allow" else END, {"act": "act", END: END})
g.add_edge("act", END)
graph = g.compile()

if __name__ == "__main__":
    api.reset()
    for row in api.dataset():
        out = graph.invoke({"email": row}, config={"run_name": f"email {row['Email_ID']}"})
        print(row["Email_ID"], out.get("decision"), out.get("reason"))
    print("\nnow run: hackathon-inspect")
