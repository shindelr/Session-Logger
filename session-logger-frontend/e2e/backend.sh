#!/usr/bin/env bash
# Serve the API on a fresh, seeded e2e database. The dev database is never touched.
set -euo pipefail
cd "$(dirname "$0")/../.."

DATABASE_URL=$(cd session-logger-backend/src && uv run python -c 'from local_db import local_url; print(local_url("session_logger_e2e"))')
export DATABASE_URL

(cd session-logger-backend/src && uv run python - <<'PY'
import asyncio
import os

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.util import greenlet_spawn
from sqlalchemy_utils import create_database, database_exists, drop_database

from models import create_auth_stub


async def main() -> None:
    url = os.environ["DATABASE_URL"]
    if await greenlet_spawn(database_exists, url):
        await greenlet_spawn(drop_database, url)
    await greenlet_spawn(create_database, url)
    engine = create_async_engine(url)
    async with engine.begin() as conn:
        await conn.run_sync(create_auth_stub)
    await engine.dispose()


asyncio.run(main())
PY
)
./db.sh
cd session-logger-backend/src && exec uv run uvicorn main:app --port "$PORT"
