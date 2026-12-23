from langchain_deepseek import ChatDeepSeek
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from water_controller_agent.tools import get_consumption


def initialize_agent():
    llm = ChatDeepSeek(model="deepseek-chat", temperature=0)

    agent = create_agent(
        model=llm,
        tools=[get_consumption],
        system_prompt="You are a helpful assistant.",
        checkpointer=InMemorySaver(),
    )
    return agent
