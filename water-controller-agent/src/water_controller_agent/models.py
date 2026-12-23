from typing import Optional

from pydantic import BaseModel, Field


class ConsumptionInput(BaseModel):
    range: Optional[str] = Field(
        default=None,
        description=(
            "Relative time range to query, measured back from now. A duration string like "
            "'24h', '7d', or '30d'. Use this OR fromDate/toDate, never both. "
            "Cannot target a specific calendar period (e.g. 'first week of November')."
        ),
    )
    interval: str = Field(
        ...,
        description="Aggregation bucket size. Must be a duration string like '1h' or '1d', and MUST be smaller than or equal to the range.",
    )
    fromDate: Optional[str] = Field(
        default=None,
        description=(
            "Start of an explicit date range, inclusive. ISO date or datetime, e.g. '2026-11-01' "
            "or '2026-11-01T06:00:00Z'. Strings without a timezone are UTC. "
            "Use with toDate for specific calendar periods (e.g. first week of November: "
            "fromDate='2026-11-01', toDate='2026-11-08')."
        ),
    )
    toDate: Optional[str] = Field(
        default=None,
        description=(
            "End of an explicit date range, EXCLUSIVE. ISO date or datetime, UTC if no timezone. "
            "To include Nov 7, pass '2026-11-08'. Omit to use the current time as the end."
        ),
    )
    deviceId: Optional[str] = Field(
        default=None,
        description="Optional specific device ID to filter consumption data. Omit if querying all devices.",
    )
    offsetMinutes: Optional[int] = Field(
        default=None,
        description=(
            "Optional timezone offset in minutes from UTC (e.g., -300 for UTC-5). Defaults to 0. "
            "Only applies to relative 'range' queries; explicit fromDate/toDate are absolute instants."
        ),
    )


# --- HTTP API models (api.py) ---
class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default"


class ChatResponse(BaseModel):
    reply: str


class HistoryMessage(BaseModel):
    id: str
    role: str
    content: str


class ThreadSummary(BaseModel):
    id: str
    title: str
    updated_at: str | None = None
