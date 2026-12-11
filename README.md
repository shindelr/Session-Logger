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
Run from `session-logger-backend/`, with `npx supabase start` running.

Create or update your local tables. `dev.sh` does not do this for you:
```sh
uv run alembic upgrade head
```

After changing a model:
```sh
uv run alembic revision --autogenerate -m "describe the change"
```
Review the generated file, then run `uv run alembic upgrade head` to apply it. Commit it with the model change.

Alembic treats a renamed column as a drop and an add, which loses its data. Edit the file to use `op.alter_column(..., new_column_name=...)` instead.
