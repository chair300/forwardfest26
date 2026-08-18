"""Check the pieces are reachable: API up, dataset loads, model answers."""
from langchain_core.messages import HumanMessage
from .api_client import MockAPI
from .llm import get_chat_model


def main():
    api = MockAPI()
    h = api.health(); rows = api.dataset()
    assert h["ok"] and len(rows) > 50, "API or dataset problem"
    llm = get_chat_model()
    reply = llm.invoke([HumanMessage("Reply with the single word: ready")])
    print(f"[smoke] API up, {len(rows)} emails loaded, model={llm._llm_type} replied: {str(reply.content)[:60]!r}")


if __name__ == "__main__":
    main()
