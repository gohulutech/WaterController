"""HTTP API exposing the water-controller agent to the SPA."""
import uuid

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import AIMessage, HumanMessage

from water_controller_agent.agent import initialize_agent
from water_controller_agent.guard import REFUSAL, is_in_scope
from water_controller_agent.main import ask
from water_controller_agent.models import (
    ChatRequest,
    ChatResponse,
    HistoryMessage,
    ThreadSummary,
)

app = FastAPI(title="Water Controller Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # dev/tailnet only; tighten to the web origin in prod
    allow_methods=["*"],
    allow_headers=["*"],
)

agent = initialize_agent()  # one agent instance, stateless; sessions live in the checkpointer


def _message_text(message) -> str:
    content = message.content
    if isinstance(content, str):
        return content
    parts = [p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text"]
    return "\n".join(parts)


@app.get("/threads/{thread_id}/messages", response_model=list[HistoryMessage])
def thread_messages(thread_id: str) -> list[HistoryMessage]:
    """Stored conversation for a thread, for rehydrating the UI on reload."""
    config = {"configurable": {"thread_id": thread_id}}
    try:
        state = agent.get_state(config)
    except Exception:
        return []
    messages = (state.values or {}).get("messages", []) if state else []

    out: list[HistoryMessage] = []
    for message in messages:
        if isinstance(message, HumanMessage):
            role = "user"
        elif isinstance(message, AIMessage):
            if getattr(message, "tool_calls", None):
                continue  # intermediate "I'll check..." turn that calls the tool
            role = "assistant"
        else:
            continue  # skip tool/system messages
        text = _message_text(message)
        if not text.strip():
            continue  # e.g. assistant tool-call turn with no text
        out.append(HistoryMessage(id=str(uuid.uuid4()), role=role, content=text))
    return out


@app.get("/threads", response_model=list[ThreadSummary])
def list_threads(limit: int = 50) -> list[ThreadSummary]:
    """Most recent threads stored by the checkpointer, with a title from the first user message."""
    checkpointer = agent.checkpointer
    if checkpointer is None:
        return []

    threads: dict[str, str | None] = {}
    for item in checkpointer.list(None):
        thread_id = item.config.get("configurable", {}).get("thread_id")
        if not thread_id or thread_id in threads:
            continue
        threads[thread_id] = item.checkpoint.get("ts")
        if len(threads) >= limit:
            break

    out: list[ThreadSummary] = []
    for thread_id, ts in threads.items():
        config = {"configurable": {"thread_id": thread_id}}
        try:
            messages = (agent.get_state(config).values or {}).get("messages", [])
        except Exception:
            messages = []
        title = next(
            (t for m in messages if isinstance(m, HumanMessage) and (t := _message_text(m).strip())),
            "Untitled",
        )
        out.append(ThreadSummary(id=thread_id, title=title[:80], updated_at=ts))
    return out


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    config = {"configurable": {"thread_id": req.thread_id}}
    if not is_in_scope(agent, config, req.message):
        return ChatResponse(reply=REFUSAL)
    return ChatResponse(reply=ask(agent, req.message, config))
