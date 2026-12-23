from pydantic import BaseModel, Field
from typing import Optional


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