# water-controller-agent

LangChain/LangGraph agent that answers questions about water consumption data from the
water-controller API, exposed as a small FastAPI service (`/chat`, `/threads`).

## Local development

```bash
cp .env.example .env   # then fill in DEEPSEEK_API_KEY etc.
uv sync                # includes dev dependencies (pytest)
uv run pytest          # run tests
```

Run the API:

```bash
uv run uvicorn water_controller_agent.api:app --host 0.0.0.0 --port 8000
```

or the CLI REPL: `uv run python src/water_controller_agent/main.py`.

## Endpoints

- `POST /chat` — `{ "message": str, "thread_id": str }` → `{ "reply": str }`
- `GET /threads` — most recent conversations with a title
- `GET /threads/{thread_id}/messages` — stored conversation for a thread

## Deployment

The server (Raspberry Pi, self-hosted Actions runner) builds the Docker image from
`water-controller-agent/` and runs it with Docker Compose. Threads are stored in a SQLite
checkpointer on the `agent-data` volume, so they survive container restarts/redeploys.

One-time setup on the server:

```bash
sudo mkdir -p /opt/water-controller-agent
sudo nano /opt/water-controller-agent/.env   # see .env.example; set DEEPSEEK_API_KEY, LANGSMITH_API_KEY, ...
sudo chmod 600 /opt/water-controller-agent/.env
```

Then push to `main` (path `water-controller-agent/**`) or run the **Deploy Agent** workflow
manually. It copies `/opt/water-controller-agent/.env` into the build context, then runs:

```bash
docker compose -f water-controller-agent/docker-compose.yml up -d --build
```

The container uses host networking and listens on port 8000, so the API is reachable on the
tailnet at `http://<server-tailnet-ip>:8000` (e.g. `http://100.83.236.44:8000`). Set
`VITE_AGENT_URL` in the web app's `.env.production` on the server to that URL so the
assistant modal points at the deployed agent.

To redeploy by hand on the server:

```bash
cd <repo>/water-controller-agent
cp /opt/water-controller-agent/.env .env
docker compose up -d --build
```
