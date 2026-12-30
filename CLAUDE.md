# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Session Logger: React + FastAPI + Postgres (Supabase) app for crowdsourcing surf session data at Newport, OR spots. A user logs a session (spot, date, time in/out, rating, notes); the backend fetches NDBC buoy and NOAA CO-OPS tide readings for that window and stores them with the session.

## Commands

Frontend (`session-logger-frontend/`, npm):
- `npm run dev` — Vite dev server (`--host`, exposed on LAN)
- `npm run build` — `tsc` then `vite build` to `dist/`
- `npm run lint` — ESLint, `--max-warnings 0`

Backend (`session-logger-backend/`, Python 3.12, deps in `pyproject.toml`/`uv.lock`). Use uv, not pip:
- `uv sync`
- `uv add <pkg>` / `uv add --dev <pkg>`
- `cd src && uv run uvicorn main:app --port 5001` — must run from `src/`; imports are flat (`from models import ...`).
- `uv run pytest` — needs the Supabase stack running. Uses a separate `session_logger_test` database.

## Conventions

- Frontend follows Bulletproof React guidelines (feature-based structure, strict typing, colocated components/hooks/api per feature).
- Backend dependency management uses uv. Don't use pip directly.
- Small PRs. Failing happy-path tests are the first commit, and Robin reviews them before the PR is opened. Red CI is fine until the implementation is pushed to the same PR. No tests-only PR needed.
- Prefer concise code.
- No raw SQL, in tests too. Use SQLModel or SQLAlchemy Core.
- Don't hardcode data in tests that has to be maintained in two places.
- Short docstrings on tests. Run commands go in the root README, not in docstrings.
- Don't end every reply by asking what to do next.

## Architecture

Backend `session-logger-backend/src/`, organized by layer:
- [main.py](session-logger-backend/src/main.py): FastAPI app. Lifespan opens one shared `httpx.AsyncClient`.
- `routers/`: `GET /locations` (dropdown options), `POST /sessions` (validates `SurfSessionCreate`, returns 201).
- `services/log_session.py`: converts the form's local times to UTC using the spot's timezone (`timezonefinder`), fetches all of the spot's stations concurrently, saves the session with every reading. A failed station sets `needs_backfill`.
- `services/backfill.py`: refetches flagged sessions ended 30 min to 45 days ago. `python -m services.backfill` runs once; `.github/workflows/backfill.yml` runs it hourly (`:07`) against the `DATABASE_URL` secret.
- `clients/`: NDBC and CO-OPS clients. Contract in `clients/__init__.py`: `await client(station_id, start, end)` returns `list[Reading]` (UTC, metric) or raises `StationUnavailable`. `registry.py` maps `Station.api` to a client; URLs and fields in `apis.json`.
- `models/`: SQLModel tables (`locations`, `stations`, `sessions`, `session_readings`) and input validation.
- `seed/seed.json`: source of truth for starter stations and spots.
- [db.py](session-logger-backend/src/db.py): async engine from `DATABASE_URL` (`.env` or shell).

Database: Postgres via Supabase local stack. Migrations with Alembic. Metric units and UTC in the database.

Frontend: React 19 + react-router + Tailwind + shadcn. Pages in `src/pages`, routes in `App.tsx`. Vite proxies `/api/*` → `localhost:5001` and strips `/api`. `InputForm.tsx` fills its dropdown from `/api/locations` and posts to `/api/sessions`.

## Local dev

- `./dev.sh` starts Supabase, then runs backend and frontend in one container with the right `DATABASE_URL`. Single Dockerfile only; no docker compose.
- `./db.sh` migrates and seeds the database. Run after a fresh Supabase start, a new migration, or a `seed.json` edit.
- Supabase Studio on :54323. `npx supabase stop` to stop.

CI in `.github/workflows/ci.yml`. Frontend and backend deploy to Vercel. `.github/workflows/migrate.yml` runs `alembic upgrade head` against the `DATABASE_URL` secret when a push to main changes `session-logger-backend/alembic/`. Vercel doesn't wait for it.
