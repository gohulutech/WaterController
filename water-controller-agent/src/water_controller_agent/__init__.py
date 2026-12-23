from dotenv import load_dotenv
import os
import httpx
from typing import Optional
from langchain_deepseek import ChatDeepSeek
from langchain.agents import create_agent
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel, Field

load_dotenv()


class ConsumptionInput(BaseModel):
    range: str = Field(
        ...,
        description="Total time range to query. Must be a duration string like '24h', '7d', or '30d'.",
    )
    interval: str = Field(
        ...,
        description="Aggregation bucket size. Must be a duration string like '1h' or '1d', and MUST be smaller than or equal to 'range'.",
    )
    deviceId: Optional[str] = Field(
        default=None,
        description="Optional specific device ID to filter consumption data. Omit if querying all devices.",
    )
    offsetMinutes: Optional[int] = Field(
        default=0,
        description="Optional timezone offset in minutes from UTC (e.g., -300 for UTC-5). Defaults to 0.",
    )


@tool("get_consumption", args_schema=ConsumptionInput)
def get_consumption(
    range: str,
    interval: str,
    deviceId: Optional[str] = None,
    offsetMinutes: Optional[int] = None,
) -> str:
    """Fetches energy or resource consumption data over a specified time range and interval."""

    url = os.getenv("CONSUMPTION_API_ENDPOINT")

    # Build query parameters, omitting None values so C# defaults apply cleanly
    params = {
        "range": range,
        "interval": interval,
    }
    if deviceId:
        params["deviceId"] = deviceId
    if offsetMinutes is not None:
        params["offsetMinutes"] = offsetMinutes

    try:
        # Use verify=False only if testing locally with self-signed ASP.NET dev certificates
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url, params=params)

            # Return API validation errors (400 BadRequest) to the LLM so it can self-correct
            if response.status_code == 400:
                return f"Validation Error from API: {response.text}"

            response.raise_for_status()
            return response.text  # Returns the JSON string of ConsumptionOutputDto

    except httpx.HTTPError as e:
        return f"HTTP request failed: {str(e)}"


def initialize_agent():
    llm = ChatDeepSeek(model="deepseek-chat", temperature=0)

    agent = create_agent(
        model=llm,
        tools=[get_consumption],
        system_prompt="You are a helpful assistant.",
        checkpointer=InMemorySaver(),
    )
    return agent


def main() -> None:
    agent = initialize_agent()
    config = {"configurable": {"thread_id": "session-1"}}
    while True:
        query = input("What is your question?: ")

        if (query.strip().lower()) in {"exit", "quit"}:
            break

        response = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": query,
                    }
                ]
            },
            config=config,
        )
        final_message = response["messages"][-1]
        print(final_message.content)
