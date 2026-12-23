from typing import Optional

import httpx
from langchain_core.tools import tool

from water_controller_agent.config import get_consumption_endpoint
from water_controller_agent.models import ConsumptionInput


@tool("get_consumption", args_schema=ConsumptionInput)
def get_consumption(
    interval: str,
    range: Optional[str] = None,
    fromDate: Optional[str] = None,
    toDate: Optional[str] = None,
    deviceId: Optional[str] = None,
    offsetMinutes: Optional[int] = None,
) -> str:
    """Fetches water consumption data over a time range, either relative (range) or between two dates (fromDate/toDate)."""

    url = get_consumption_endpoint()

    uses_dates = fromDate is not None or toDate is not None

    if uses_dates and range:
        return "Validation Error: use either 'range' or 'fromDate'/'toDate', not both."
    if uses_dates and not fromDate:
        return "Validation Error: 'fromDate' is required when using an explicit date range."

    # Build query parameters, omitting None values so C# defaults apply cleanly
    params: dict[str, str | int] = {"interval": interval}

    if uses_dates:
        params["from"] = fromDate  # type: ignore[assignment]
        if toDate is not None:
            params["to"] = toDate
    else:
        if not range:
            return "Validation Error: provide either 'range' (e.g. '7d') or 'fromDate'/'toDate'."
        params["range"] = range
        if offsetMinutes is not None:
            params["offsetMinutes"] = offsetMinutes

    if deviceId:
        params["deviceId"] = deviceId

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
