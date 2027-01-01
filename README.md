# TransitIQ

**Shipment exception intake and triage** · FastAPI · PostgreSQL · LangChain / LangGraph · React + TypeScript

A container is stuck at customs. Which document needs checking, and has someone already logged the follow-up? TransitIQ keeps the original report, analysis history and action list together. Repeating the analysis adds a history entry while preserving the existing action and its ID.

![Fictional shipment DEMO-42 with two analyses and one pending broker follow-up](docs/demo.png)

## Try the customs case

With Docker and Compose v2 installed, run from the repository root.

```sh
docker compose up --build
```

Open [the console](http://127.0.0.1:8765) or [interactive API docs](http://127.0.0.1:8765/docs). The app runs migrations before starting. The default demo needs no API key.

1. Record **DEMO-42** as a manual report from Busan to Hamburg with carrier **Example Lines**. Enter “Customs hold pending invoice review” as the description.
2. Select **Analyze →** in the ledger. Intake has already run the agent. Look for a high-severity customs hold, missing clearance ETA and one pending broker follow-up.
3. Select **Run analysis**. Check for two runs and one action. Run `docker compose restart app` and refresh the case after startup. Both runs should remain.

Use `docker compose down` to stop. The named volume retains tickets and checkpoints. Use a new shipment ID for each new case.

## How a ticket moves through the system

```mermaid
flowchart LR
    UI[React console] --> API[FastAPI]
    API -->|Commit original report| Ledger[(Postgres ledger)]
    API -->|Run or retry| Agent[LangChain agent]
    Ledger -->|Load ticket| Agent
    Agent <-->|Tool calls| Model[Local demo or opt-in OpenRouter]
    Agent <-->|State per shipment| Saver[(LangGraph Postgres checkpoints)]
    API -->|Read analysis| Saver
```

- **Intake** uses Pydantic validation and a unique shipment ID. Duplicate submissions return HTTP 409. Invalid fields return 422. The ledger lists the newest reports first.
- **Recovery** starts with a committed ticket. If model execution fails, inspect `GET /exceptions/{shipment_id}/analysis` and retry with `POST /exceptions/{shipment_id}/analyze`. Successful runs clear the error.
- **Persistence** uses Alembic for the ledger. LangGraph owns its checkpoint tables and uses one thread per shipment. Replaying an action completion preserves its timestamp.

## Scope and safety

This unauthenticated V1 console is for local use with fictional data. Compose binds to loopback. No email, carrier booking or operational notification is sent. Action items are records for human review. Analysis runs synchronously. Concurrent edits to one thread are outside the demo scope.

The offline model uses a keyword rule for “customs” and falls back to manual review. The agent, tools and checkpoint storage run locally. This demonstrates workflow behavior without measuring LLM accuracy. For an optional native OpenRouter run, set `TRANSITIQ_MODEL=openrouter` and `OPENROUTER_API_KEY` in the API process environment. This sends ticket data to an external provider. Compose deliberately omits these settings.

## Verify from source

Use Python 3.13, uv, Node 22 and a fresh disposable PostgreSQL database. Export `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` and `DB_NAME` for that database. The smoke test creates a synthetic case and starts the API twice. Leave port 8765 free.

```sh
uv sync --locked
uv run alembic upgrade head
uv run alembic check
uv run pytest -q -m 'not live'
(cd frontend && npm ci && npm run build)
uv run python tests/smoke.py
uv run transitiq-api
```

[Smoke test](tests/smoke.py) · [Agent factory](src/transitiq/workflow/agent.py) · [State reducers](src/transitiq/workflow/state.py) · [Database migrations](alembic/versions)
