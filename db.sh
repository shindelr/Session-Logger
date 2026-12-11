#!/usr/bin/env bash
# Migrate the DATABASE_URL database to the latest schema, then seed it.
set -euo pipefail
cd "$(dirname "$0")/session-logger-backend"

uv run alembic upgrade head
cd src && uv run python -m seed.seed
echo "Database migrated and seeded."
