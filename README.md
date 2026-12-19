# Session-Logger
A web application built with React, FastAPI, and Postgres to crowdsource data\
about surf spots in Newport, OR.

## Local development
Requires Docker and Node. Copy `session-logger-frontend/.env.example` to `.env.local` in the same folder and fill in the key.

```sh
./dev.sh
```

Starts the Supabase local stack, then the FastAPI backend and Vite frontend in one container.
- App: http://localhost:5173
- API: http://localhost:5001
- Supabase Studio: http://localhost:54323

Supabase keeps running after you stop the app. Stop it with `npx supabase stop`.

## DB updates
With `npx supabase start` running, migrate your local tables and seed the starter stations and spots:
```sh
./db.sh
```
Run it on a new database, after pulling a migration, and after editing `session-logger-backend/src/seed/seed.json`. `dev.sh` does not do this for you.

After changing a model, run this from `session-logger-backend/`:
```sh
uv run alembic revision --autogenerate -m "describe the change"
```
Review the generated file, then run `./db.sh` from the repo root to apply it. Commit it with the model change.

Alembic treats a renamed column as a drop and an add, which loses its data. Edit the file to use `op.alter_column(..., new_column_name=...)` instead.

## Tests
Everything, from the repo root, with `npx supabase start` running:
```sh
./test.sh
```
It runs every suite, then prints pass and fail counts for each.

Backend only, from `session-logger-backend/`, with `npx supabase start` running:
```sh
uv run pytest
```
Tests use a separate `session_logger_test` database.

Lint, from `session-logger-backend/`:
```sh
uv run ruff check --fix
```

From `session-logger-frontend/`:
```sh
npm test
npx playwright install chromium  # once
npm run test:e2e
```
`test:e2e` also needs `npx supabase start`. It recreates its own `session_logger_e2e` database on every run.

## Architecture
The FastAPI backend is organized by layer.

```
React          routers              services            models + db.py
VIEW     ->    CONTROLLER     ->    orchestration  ->   MODEL  -> Postgres
               validate, return          |
                                         +-> clients -> NDBC, CO-OPS
```

React is the view, so the backend returns only JSON. Services and clients are extra layers that keep the controllers thin.

Layout of `session-logger-backend/src/`:

| Path | Role |
|---|---|
| `main.py` | FastAPI app, registers routers |
| `db.py` | Async engine and session dependency |
| `models/` | SQLModel tables and input validation |
| `seed/` | Starter stations and spots |
| `services/` | Log a session: fetch conditions, build the record, save it |
| `clients/` | Fetch and parse NDBC and CO-OPS data |
| `routers/` | Validate requests, call a service, return JSON |
