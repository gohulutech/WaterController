# Dockerfile for the water-controller agent API.
# Build context is the water-controller-agent/ directory:
#   docker build -t water-controller-agent .
# Run:
#   docker run -d --name water-controller-agent --network host \
#     --env-file .env -e CHECKPOINTER_PATH=/data/checkpoints.sqlite \
#     -v agent-data:/data water-controller-agent

FROM ghcr.io/astral-sh/uv:0.12.9 AS uv

FROM python:3.13-slim AS runtime

COPY --from=uv /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first so this layer is cached across source changes.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-install-project --no-dev

COPY src ./src
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"

# Data dir for the SQLite checkpointer (mount a volume here).
RUN mkdir -p /data
ENV CHECKPOINTER_PATH=/data/checkpoints.sqlite

EXPOSE 8000
CMD ["uvicorn", "water_controller_agent.api:app", "--host", "0.0.0.0", "--port", "8000"]
