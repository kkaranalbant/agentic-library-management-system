# Agentic Library Management System

A FastAPI application for searching a library catalog, tracking a selected book across turns, and managing loans through natural language. It uses a local Ollama model, LangChain tools, and a LangGraph workflow backed by PostgreSQL. Borrowing and returning pause for approval in the API before the database changes.

## Quick start

Requires Python 3.14, PostgreSQL, and Ollama. The examples use PowerShell. On macOS or Linux, activate the environment with `source .venv/bin/activate` and use `cp` in place of `Copy-Item`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Set `JWT_SECRET_KEY` in `.env` to the generated value. Start PostgreSQL with the first command below, or set `DATABASE_URL` to a PostgreSQL database you already run. Use an empty database for a fresh install. Start Ollama if it is stopped, then pull the default model.

```powershell
docker compose up -d --wait db
ollama pull qwen3:4b
python -m alembic upgrade head
python -m app.setup_checkpoints
python -m app.create_test_data
python -m uvicorn app.library_api:app
```

Open [Swagger UI](http://127.0.0.1:8000/docs). The optional seed command loads 50 catalog titles, including Turkish books, and can be run again without duplicating entries in a sequential run.

<details>
<summary>Run the API in Docker</summary>

Keep Ollama on the host. Set the JWT secret in `.env`, then run the migrations and seed through the API container.

```powershell
docker compose up -d --wait db
docker compose --profile full build api
docker compose --profile full run --rm api python -m alembic upgrade head
docker compose --profile full run --rm api python -m app.setup_checkpoints
docker compose --profile full run --rm api python -m app.create_test_data
docker compose --profile full up -d api
```

The API container uses `http://host.docker.internal:11434` by default. Set `COMPOSE_OLLAMA_BASE_URL` if your Ollama endpoint differs. Compose publishes the API and database on localhost. The Compose database credentials are for local development.

</details>

## Try a loan in Swagger

1. Register at `POST /auth/register` with a username of 6 to 25 characters and a password of at least 12 characters. Click **Authorize** and enter the same credentials.
2. Create a conversation at `POST /conversations` and copy its ID.
3. Send `{"message":"Find available books by Frank Herbert."}` to `POST /conversations/{id}/messages`. Follow up in the same conversation with “Select Dune,” then “Borrow the selected book.”
4. When the response has `status: approval_required`, inspect the action, title, and ID. Send the returned `approval.id` to `POST /conversations/{id}/approval` as `{"approval_id":"<approval.id>","decision":"approve"}`. Use `reject` to decline.
5. Ask which books you have on loan. To return Dune, send the request in chat and approve the return separately.

| Endpoint | Behavior |
|---|---|
| `POST /auth/register`, `POST /auth/token`, `GET /auth/me` | Account creation, OAuth2 form login with a 30-minute JWT, current account |
| `POST /conversations`, `GET /conversations` | Create and list conversations belonging to the caller |
| `POST /conversations/{id}/messages` | Start a turn in a conversation |
| `GET /conversations/{id}/messages` | Read user-facing conversation history |
| `GET /conversations/{id}/status` | Recover the current state after closing the client or losing a response |
| `POST /conversations/{id}/approval` | Resume the pending loan proposal with an owner decision |
| `POST /conversations/{id}/retry` | Retry a failed turn when status is `retry_available` |
| `GET /health` | Application database connectivity |

Conversation endpoints return `404` for another account’s conversation. A stale approval, a concurrent writer on the same conversation, or a new message during a pending turn returns `409`. The completed loan response includes `loan_result.success` and the transaction outcome.

## How the agent works

```mermaid
flowchart TD
    Start["Authenticated message"] --> Model["ChatOllama with LangChain tools"]
    Model -->|"Catalog or selection"| Catalog["Catalog ToolNode"]
    Catalog --> Model
    Model -->|"Borrow or return"| Proposal["Resolve book and checkpoint proposal"]
    Proposal --> Review["Wait for owner decision"]
    Review -->|"Approve"| Loan["Loan ToolNode and PostgreSQL transaction"]
    Review -->|"Reject"| Reply["API response"]
    Loan --> Reply
    Model -->|"Final answer"| Reply
```

- **LangChain.** ChatOllama binds typed tools for catalog search, availability, the caller’s loans, and book selection. Search uses paginated PostgreSQL queries. The graph limits model calls per turn and trims the history sent to the model while retaining the conversation in PostgreSQL.
- **LangGraph.** An explicit `StateGraph` routes catalog calls and loan proposals. `ToolRuntime` injects user context and conversation state. Selection tools use `Command(update=...)` to save the selected book. The review node calls `interrupt()`, and a separate owner-authenticated request resumes that checkpoint with `Command(resume=...)`.
- **PostgreSQL.** Alembic manages application tables, and `PostgresSaver` persists graph state by conversation UUID. Row locks serialize writes to the same conversation and competing loans for the same copy. A loan event stores the outcome under a graph-generated operation ID in the same transaction as the book update so a replay can return the original outcome.
- **Trust boundary.** The bearer token determines the authenticated user. The API checks conversation ownership before reading or resuming graph state. Tool schemas exclude the authenticated user ID. The return operation independently checks that the borrower owns the loan.

| Component | Location |
|---|---|
| FastAPI entry point and routes | `app/library_api.py`, `app/router/` |
| Graph, state, and runtime context | `app/agent/` |
| Typed tools and loan transaction | `app/service/tool_service.py`, `app/service/book_service.py` |
| Models, repositories, migrations | `app/model/`, `app/repo/`, `migrations/` |

## Configuration and tests

| Variable | Value |
|---|---|
| `DATABASE_URL` | PostgreSQL URL. Application connections use psycopg. |
| `JWT_SECRET_KEY` | Random secret of at least 32 bytes. |
| `CHECKPOINT_DB_URI` | Optional psycopg connection URI. Defaults to the same database as the application. |
| `OLLAMA_BASE_URL` | Defaults to `http://localhost:11434`. |
| `OLLAMA_MODEL` | Defaults to `qwen3:4b`. Use a tool-capable model. |
| `TEST_DATABASE_URL` | Dedicated PostgreSQL test database. Integration tests apply migrations and write test records. |

```powershell
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
```

The graph tests use a scripted LangChain model interface. With `TEST_DATABASE_URL` set, integration tests also exercise registration, JWT login, ownership checks, durable approval across API restarts, failed-turn recovery, concurrent borrowing, and replay. GitHub Actions provisions PostgreSQL and runs both groups.

<details>
<summary>Upgrade a database from the earlier addon</summary>

Back up the database. If it already has the original `users` and `books` tables, verify that their columns and the `bookstatus` enum match `migrations/versions/0001_library.py`. If the `conversations` table exists, verify its schema too. Then stamp the baseline, apply the loan migration, and update the LangGraph checkpoint schema.

```powershell
python -m alembic stamp 0001_library
python -m alembic upgrade head
python -m app.setup_checkpoints
```

Use fresh conversations for turns that were left incomplete by the earlier graph. The new graph uses different node names for pending work.

</details>

## Scope

The project targets a local portfolio demo. It models one lendable copy per book record. Account registration is open on the local API. A public deployment would need TLS, rate limits, a registration policy, and an explicit retention policy for stored conversations.
