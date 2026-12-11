# Session-Logger
A web application built with React, Flask, and MySQL to crowdsource data\
about surf spots in Newport, OR.

## Local development
Requires Docker and Node.

```sh
./dev.sh
```

Starts the Supabase local stack, then the Flask backend and Vite frontend in one container.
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

## Architecture
The backend is moving from Flask to FastAPI, organized by layer. Flask still serves the app until the move is done.

```
React          routers              services            models + db.py
VIEW     ->    CONTROLLER     ->    orchestration  ->   MODEL  -> Postgres
               validate, return          |
                                         +-> clients -> NDBC, CO-OPS
```

React is the view, so the backend returns only JSON. Services and clients are extra layers that keep the controllers thin.

Planned layout of `session-logger-backend/src/`:

| Path | Role | Status |
|---|---|---|
| `main.py` | FastAPI app, registers routers | Started |
| `db.py` | Async engine and session dependency | Done |
| `models/` | SQLModel tables and input validation | Done |
| `seed/` | Starter stations and spots | Done |
| `services/` | Log a session: fetch conditions, build the record, save it | Planned |
| `clients/` | Fetch and parse NDBC and CO-OPS data | Planned |
| `routers/` | Validate requests, call a service, return JSON | Planned |
| `units.py` | Unit conversion | Planned |
