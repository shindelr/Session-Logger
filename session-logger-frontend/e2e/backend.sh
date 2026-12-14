#!/usr/bin/env bash
# Serve the API on a fresh, seeded e2e database, with a test user from local Supabase Auth.
# That user is the only thing written to the dev database.
set -euo pipefail
cd "$(dirname "$0")/../.."

DATABASE_URL=$(cd session-logger-backend/src && uv run python -c 'from local_db import local_url; print(local_url("session_logger_e2e"))')
export DATABASE_URL

supabase_status=$(npx --yes supabase status -o json)
setting() { node -p "JSON.parse(process.argv[1]).$1" "$supabase_status"; }
SUPABASE_URL=$(setting API_URL)
SUPABASE_PUBLISHABLE_KEY=$(setting PUBLISHABLE_KEY)
export SUPABASE_URL SUPABASE_PUBLISHABLE_KEY
secret_key=$(setting SECRET_KEY) # not exported, so the API never gets it

(cd session-logger-backend/src && SUPABASE_SECRET_KEY=$secret_key uv run python - <<'PY'
import asyncio
import json
import os

import httpx
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.util import greenlet_spawn
from sqlalchemy_utils import create_database, database_exists, drop_database

from models import auth_users, create_auth_stub


async def test_user_id() -> str:
    """Create the test user if missing, then get their ID."""
    user = json.loads(os.environ["TEST_USER"])
    async with httpx.AsyncClient(base_url=f"{os.environ['SUPABASE_URL']}/auth/v1") as http:
        admin = {"apikey": os.environ["SUPABASE_SECRET_KEY"]}
        created = await http.post("/admin/users", headers=admin, json={**user, "email_confirm": True})
        if created.is_error and created.json().get("error_code") != "email_exists":
            created.raise_for_status()

        public = {"apikey": os.environ["SUPABASE_PUBLISHABLE_KEY"]}
        login = await http.post("/token", params={"grant_type": "password"}, headers=public, json=user)
        login.raise_for_status()
        return login.json()["user"]["id"]


async def main() -> None:
    url = os.environ["DATABASE_URL"]
    if await greenlet_spawn(database_exists, url):
        await greenlet_spawn(drop_database, url)
    await greenlet_spawn(create_database, url)
    engine = create_async_engine(url)
    async with engine.begin() as conn:
        await conn.run_sync(create_auth_stub)
        # Auth writes to the postgres database, so the e2e stub needs its own copy of the user.
        await conn.execute(auth_users.insert().values(id=await test_user_id()))
    await engine.dispose()


asyncio.run(main())
PY
)
./db.sh
cd session-logger-backend/src && exec uv run uvicorn main:app --port "$PORT"
