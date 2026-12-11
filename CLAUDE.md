# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Session Logger: React + Flask + Azure SQL app for crowdsourcing surf session data at Newport, OR spots. A user logs a session (spot, date, time in/out, rating); the backend pulls matching NDBC buoy met/wave data and NOAA tide data for that window and stores everything together.

## Commands

Frontend (`session-logger-frontend/`, npm):
- `npm run dev` — Vite dev server (`--host`, exposed on LAN)
- `npm run build` — `tsc` then `vite build` to `dist/`
- `npm run lint` — ESLint, `--max-warnings 0`

Backend (`session-logger-backend/`, Python 3.12, deps in `pyproject.toml`/`uv.lock`). Use uv, not pip:
- `uv sync`
- `uv add <pkg>` / `uv add --dev <pkg>`
- `cd src && uv run python server.py` — Flask on port 5001. Must run from `src/`; imports are flat (`from data_proc import ...`).

No test suite exists yet in either half.

## Conventions

- Frontend follows Bulletproof React guidelines (feature-based structure, strict typing, colocated components/hooks/api per feature).
- Backend dependency management uses uv. Don't use pip directly.
- Small PRs. Write failing happy-path tests first, and Robin reviews them before the implementation.
- Prefer concise code.
- No raw SQL, in tests too. Use SQLModel or SQLAlchemy Core.
- Don't hardcode data in tests that has to be maintained in two places.
- Short docstrings on tests. Run commands go in the root README, not in docstrings.
- Don't end every reply by asking what to do next.

## Architecture

Request flow for the one real endpoint, `POST /session_form_submission` ([server.py](session-logger-backend/src/server.py)):
1. Form data from [InputForm.tsx](session-logger-frontend/src/components/InputForm.tsx) arrives; date is converted to US/Pacific.
2. [logger_db.py](session-logger-backend/src/logger_db.py) `LoggerDB` connects via pyodbc using `AZURE_CONN_STR` from `.env`, then looks up the spot's met buoy and tide station IDs (`Location` → `Station` join).
3. [data_proc.py](session-logger-backend/src/data_proc.py) `BuoyData`:
   - Met/wave: shells out to `wget -qO- <NDBC realtime2 .txt> | awk ...` to filter rows to the session window (NDBC times are UTC), builds a DataFrame, averages, converts units via `UnitConverter` (pint).
   - Tide: queries NOAA CO-OPS `api.tidesandcurrents.noaa.gov` datagetter.
4. Results merged into the form dict and inserted via the `dbo.session_data` stored procedure.

Database: SQL Server (Azure SQL). Schema in [SeshLogDDL.sql](session-logger-backend/database/SeshLogDDL.sql), insert proc in [PROC_sesh_form_submission.sql](session-logger-backend/database/PROC_sesh_form_submission.sql), seed rows in `database/queries/starter rows/`. Requires the ODBC driver for SQL Server locally.

Frontend: React 18 + react-router + Bootstrap (not shadcn). Pages in `src/pages`, routes in `App.tsx`. Vite proxies `/api/*` → `localhost:5001`, but `InputForm.tsx` currently posts to a hardcoded LAN IP instead.

`spectral.py` is unfinished wavespectra exploration (wavespectra not in requirements). `misc/archive/` holds deprecated code.

## Local dev

- `docker build -t session-logger . && docker run --rm -p 5001:5001 -p 5173:5173 --env-file session-logger-backend/.env session-logger` runs backend and frontend in one container. Single Dockerfile only; no docker compose.
- Supabase local stack: `npx supabase start` / `npx supabase stop` (config in `supabase/config.jsonc`, Studio on :54323).

No CI/CD or deployment currently. Azure workflows were removed; migrating DB to Supabase Postgres.
