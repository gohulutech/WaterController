import os
import httpx
from langchain_core.tools import tool
from typing import Optional
from water_controller_agent.config import get_consumption_endpoint
from water_controller_agent.models import ConsumptionInput


@tool("get_consumption", args_schema=ConsumptionInput)
def get_consumption(
    range: str,
    interval: str,
    deviceId: Optional[str] = None,
    offsetMinutes: Optional[int] = None,
) -> str:
    """Fetches energy or resource consumption data over a specified time range and interval."""

    url = get_consumption_endpoint()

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
