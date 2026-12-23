from types import SimpleNamespace

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

import water_controller_agent.api as api

GOOD_MESSAGES = [
    HumanMessage(content="How much water did we use in the last 7 days?"),
    AIMessage(content="", tool_calls=[{"name": "get_consumption", "args": {}, "id": "call-1"}]),
    ToolMessage(content='{"totalLiters": 10}', tool_call_id="call-1"),
    AIMessage(content="You used 10 liters."),
]


class FakeAgent:
    def __init__(self, messages):
        self.messages = messages

    def get_state(self, config):
        return SimpleNamespace(values={"messages": self.messages})


class FakeCheckpointer:
    def __init__(self, items):
        self._items = items

    def list(self, config):
        return iter(self._items)


def make_agent(**kwargs):
    agent = FakeAgent(GOOD_MESSAGES)
    agent.checkpointer = FakeCheckpointer(kwargs.get("checkpointer_items", []))
    return agent


def client_with(monkeypatch, agent, ask_result="stub reply", in_scope=True):
    monkeypatch.setattr(api, "agent", agent)
    monkeypatch.setattr(api, "ask", lambda agent, message, config: ask_result)
    monkeypatch.setattr(api, "is_in_scope", lambda agent, config, message: in_scope)
    return TestClient(api.app)


def test_chat_returns_agent_reply(monkeypatch):
    client = client_with(monkeypatch, make_agent(), ask_result="You used 10 liters.")

    response = client.post("/chat", json={"message": "How much water?", "thread_id": "t-1"})

    assert response.status_code == 200
    assert response.json() == {"reply": "You used 10 liters."}


def test_chat_out_of_scope_returns_refusal(monkeypatch):
    client = client_with(monkeypatch, make_agent(), in_scope=False)

    response = client.post("/chat", json={"message": "capital of France", "thread_id": "t-1"})

    assert response.status_code == 200
    assert response.json()["reply"] == api.REFUSAL


def test_thread_messages_filters_tool_and_tool_call_turns(monkeypatch):
    client = client_with(monkeypatch, make_agent())

    response = client.get("/threads/t-1/messages")

    assert response.status_code == 200
    body = response.json()
    assert [m["role"] for m in body] == ["user", "assistant"]
    assert body[0]["content"] == "How much water did we use in the last 7 days?"
    assert body[1]["content"] == "You used 10 liters."
    assert all(m["id"] for m in body)


def test_thread_messages_unknown_thread_returns_empty_array(monkeypatch):
    client = client_with(monkeypatch, FakeAgent([]))

    response = client.get("/threads/missing/messages")

    assert response.status_code == 200
    assert response.json() == []


def test_threads_lists_with_title_from_first_user_message(monkeypatch):
    agent = make_agent()
    agent.checkpointer = FakeCheckpointer(
        [
            SimpleNamespace(
                config={"configurable": {"thread_id": "t-1"}},
                checkpoint={"ts": "2026-12-23T18:00:00+00:00"},
            )
        ]
    )
    client = client_with(monkeypatch, agent)

    response = client.get("/threads")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": "t-1",
            "title": "How much water did we use in the last 7 days?",
            "updated_at": "2026-12-23T18:00:00+00:00",
        }
    ]


def test_threads_empty_when_no_checkpointer(monkeypatch):
    agent = make_agent()
    agent.checkpointer = None
    client = client_with(monkeypatch, agent)

    assert client.get("/threads").json() == []
