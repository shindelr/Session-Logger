#!/usr/bin/env bash
# Start Supabase local stack, then backend + frontend in one container.
set -euo pipefail
cd "$(dirname "$0")"

docker info >/dev/null 2>&1 || { echo "Docker not running. Start Docker Desktop."; exit 1; }

npx --yes supabase start
publishable_key=$(npx --yes supabase status -o env | sed -n 's/^PUBLISHABLE_KEY="\(.*\)"$/\1/p')
docker build -t session-logger .

env_args=()
[[ -f session-logger-backend/.env ]] && env_args=(--env-file session-logger-backend/.env)

echo "App: http://localhost:5173  API: http://localhost:5001  Supabase Studio: http://localhost:54323  Mailpit: http://localhost:54324"
docker run --rm -it \
  -p 5001:5001 -p 5173:5173 \
  --add-host=host.docker.internal:host-gateway \
  -v "$PWD/session-logger-frontend/src:/app/session-logger-frontend/src" \
  -v "$PWD/session-logger-backend/src:/app/session-logger-backend/src" \
  ${env_args[@]+"${env_args[@]}"} \
  -e DATABASE_URL=postgresql+asyncpg://postgres:postgres@host.docker.internal:54322/postgres \
  -e SUPABASE_URL=http://host.docker.internal:54321 \
  -e SUPABASE_PUBLISHABLE_KEY="$publishable_key" \
  session-logger
