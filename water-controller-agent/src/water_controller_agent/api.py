"""HTTP API exposing the water-controller agent to the SPA."""
import uuid

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel

from water_controller_agent.agent import initialize_agent
from water_controller_agent.guard import REFUSAL, is_in_scope
from water_controller_agent.main import ask

app = FastAPI(title="Water Controller Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # dev/tailnet only; tighten to the web origin in prod
    allow_methods=["*"],
    allow_headers=["*"],
)

agent = initialize_agent()  # one agent instance, stateless; sessions live in the checkpointer


class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default"


class ChatResponse(BaseModel):
    reply: str


class HistoryMessage(BaseModel):
    id: str
    role: str
    content: str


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


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    config = {"configurable": {"thread_id": req.thread_id}}
    if not is_in_scope(agent, config, req.message):
        return ChatResponse(reply=REFUSAL)
    return ChatResponse(reply=ask(agent, req.message, config))
