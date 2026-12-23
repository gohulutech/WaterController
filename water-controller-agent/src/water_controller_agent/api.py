"""HTTP API exposing the water-controller agent to the SPA."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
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


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    config = {"configurable": {"thread_id": req.thread_id}}
    if not is_in_scope(agent, config, req.message):
        return ChatResponse(reply=REFUSAL)
    return ChatResponse(reply=ask(agent, req.message, config))
