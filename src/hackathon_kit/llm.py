"""Chat model factory.

Returns a LangChain chat model. Priority:
  1. LLM_BASE_URL set  -> any OpenAI-compatible server (the shared hackathon endpoint,
                          a Hugging Face Inference Endpoint, Moonshot, vLLM, Ollama...)
  2. ANTHROPIC_API_KEY -> ChatAnthropic
  3. neither           -> StubChatModel, a placeholder that returns fixed JSON so plumbing works
All three are LangChain chat models and show up in LangSmith traces.

Env:
  LLM_BASE_URL   e.g. https://<endpoint>.endpoints.huggingface.cloud/v1
  LLM_API_KEY    token for that endpoint (for a HF endpoint: your hf_... token)
  LLM_MODEL      model id the server expects (HF endpoints accept any string, Moonshot wants
                 kimi-k2.7-code, Anthropic default claude-sonnet-4-6)
  ANTHROPIC_API_KEY
"""
import json, os, re
from typing import Any, List, Optional
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

MODEL = os.getenv("LLM_MODEL", "claude-sonnet-4-6")


class StubChatModel(BaseChatModel):
    """No-key stand-in so imports and plumbing work. It does NOT understand emails.
    Replies with a fixed JSON so your code has something to parse; get a real model to build."""

    @property
    def _llm_type(self) -> str:
        return "stub-no-model"

    def _generate(self, messages: List[BaseMessage], stop: Optional[List[str]] = None,
                  run_manager: Any = None, **kwargs: Any) -> ChatResult:
        text = json.dumps({"stub": True, "note": "no model configured; set LLM_BASE_URL or ANTHROPIC_API_KEY",
                           "last_message_chars": len(str(messages[-1].content))})
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])


def get_chat_model() -> BaseChatModel:
    if os.getenv("LLM_BASE_URL"):
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(base_url=os.getenv("LLM_BASE_URL"), api_key=os.getenv("LLM_API_KEY", "none"),
                          model=os.getenv("LLM_MODEL", "default"), max_tokens=1200, temperature=0)
    if os.getenv("ANTHROPIC_API_KEY"):
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=MODEL, max_tokens=800, temperature=0)
    return StubChatModel()


def parse_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}
