#!/usr/bin/env bash
# Serve the API on a fresh, seeded e2e database. The dev database is never touched.
set -euo pipefail
cd "$(dirname "$0")/../.."

export DATABASE_URL=postgresql+asyncpg://postgres:postgres@127.0.0.1:54322/session_logger_e2e

(cd session-logger-backend && uv run python - <<'PY'
import asyncio
import os

from sqlalchemy.util import greenlet_spawn
from sqlalchemy_utils import create_database, database_exists, drop_database


async def main() -> None:
    url = os.environ["DATABASE_URL"]
    if await greenlet_spawn(database_exists, url):
        await greenlet_spawn(drop_database, url)
    await greenlet_spawn(create_database, url)


asyncio.run(main())
PY
)
./db.sh
cd session-logger-backend/src && exec uv run uvicorn main:app --port "$PORT"
