# Dev image: Flask backend (5001) + Vite frontend (5173) in one container.
FROM node:22-slim

# wget: data_proc shells out to it for NDBC data. unixodbc: pyodbc import, drop when pyodbc goes.
RUN apt-get update \
    && apt-get install -y --no-install-recommends wget ca-certificates unixodbc \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app/session-logger-backend
COPY session-logger-backend/pyproject.toml session-logger-backend/uv.lock session-logger-backend/.python-version ./
RUN uv sync --frozen

WORKDIR /app/session-logger-frontend
COPY session-logger-frontend/package.json session-logger-frontend/package-lock.json ./
RUN npm ci

WORKDIR /app
COPY . .

EXPOSE 5001 5173
CMD ["sh", "-c", "(cd session-logger-backend/src && uv run python server.py) & cd session-logger-frontend && exec npm run dev"]
