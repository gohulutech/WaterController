"""Environment configuration for the energy assistant."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env once, relative to the repo root (src/energy_assistant/config.py -> ../../.env)
_REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_REPO_ROOT / ".env")


def get_checkpointer_path() -> Path:
    """Path to the SQLite file holding conversation checkpoints."""
    return Path(os.getenv("CHECKPOINTER_PATH", str(_REPO_ROOT / "checkpoints.sqlite")))


def get_consumption_endpoint() -> str:
    """Return the consumption API base URL, failing early if it is missing."""
    url = os.getenv("CONSUMPTION_API_ENDPOINT")
    if not url:
        raise RuntimeError(
            "CONSUMPTION_API_ENDPOINT is not set. Add it to .env or export it in your shell."
        )
    return url
