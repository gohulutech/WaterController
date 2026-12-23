from types import SimpleNamespace

from langchain_core.messages import AIMessage, HumanMessage

import water_controller_agent.guard as guard


class FakeAgent:
    def __init__(self, messages=None):
        self._messages = messages or []

    def get_state(self, config):
        return SimpleNamespace(values={"messages": self._messages})


def test_keyword_fast_path_allows_water_questions():
    for message in [
        "How much water did we use?",
        "Show me the total liters for last week",
        "consumo de agua por dispositivo",
        "litros del medidor",
    ]:
        assert guard.is_in_scope(FakeAgent(), {}, message) is True


def test_keyword_fast_path_ignores_unrelated_messages():
    for message in ["What is the capital of France?", "Write me a poem", "hola"]:
        assert guard.is_in_scope(FakeAgent(), {}, message) is False


def test_follow_up_without_keyword_uses_classifier_when_history_exists(monkeypatch):
    agent = FakeAgent(
        [
            HumanMessage(content="How much water did we use in the last 7 days?"),
            AIMessage(content="You used 416.77 liters."),
        ]
    )
    calls = []

    def fake_classify(message, history):
        calls.append((message, list(history)))
        return True

    monkeypatch.setattr(guard, "_classify", fake_classify)

    assert guard.is_in_scope(agent, {}, "Compared with the first week of november") is True
    assert calls == [
        (
            "Compared with the first week of november",
            [
                "How much water did we use in the last 7 days?",
                "You used 416.77 liters.",
            ],
        )
    ]


def test_follow_up_classifier_deny_is_respected(monkeypatch):
    agent = FakeAgent(
        [
            HumanMessage(content="How much water did we use?"),
            AIMessage(content="You used 10 liters."),
        ]
    )
    monkeypatch.setattr(guard, "_classify", lambda message, history: False)

    assert guard.is_in_scope(agent, {}, "and what is the capital of Germany?") is False


def test_no_keyword_and_no_history_skips_classifier(monkeypatch):
    def fail_classify(message, history):
        raise AssertionError("classifier should not be called")

    monkeypatch.setattr(guard, "_classify", fail_classify)

    assert guard.is_in_scope(FakeAgent([]), {}, "Compared with the first week of november") is False


def test_history_texts_filters_out_tool_and_system_messages():
    from langchain_core.messages import SystemMessage, ToolMessage

    agent = FakeAgent(
        [
            SystemMessage(content="You are the Water Consumption Assistant."),
            HumanMessage(content="How much water?"),
            ToolMessage(content="{}", tool_call_id="1"),
            AIMessage(content="You used 10 liters."),
        ]
    )

    assert guard._history_texts(agent, {}) == ["How much water?", "You used 10 liters."]


def test_history_texts_survives_state_errors():
    class BrokenAgent:
        def get_state(self, config):
            raise RuntimeError("boom")

    assert guard._history_texts(BrokenAgent(), {}) == []
