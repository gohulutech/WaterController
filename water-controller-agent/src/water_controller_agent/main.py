# src/energy_assistant/main.py
import sys
from typing import Iterator

from langchain_core.messages import HumanMessage
from water_controller_agent.agent import initialize_agent


def ask(agent, query: str, config: dict) -> str:
    """Send one user message through the agent and return the final text."""
    response = agent.invoke(
        {"messages": [HumanMessage(content=query)]},
        config=config,
    )
    final_message = response["messages"][-1]
    content = final_message.content
    return content if isinstance(content, str) else str(content)


def repl() -> None:
    agent = initialize_agent()
    config = {"configurable": {"thread_id": "session-1"}}

    print("Energy assistant ready. Type 'exit' or 'quit' to stop.")
    while True:
        try:
            query = input("What is your question?: ")
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            break

        if query.strip().lower() in {"exit", "quit"}:
            break
        if not query.strip():
            continue

        try:
            print(ask(agent, query, config))
        except Exception as exc:  # keep the loop alive on transient LLM/API errors
            print(f"Error: {exc}", file=sys.stderr)


def main() -> None:
    repl()


if __name__ == "__main__":
    main()
