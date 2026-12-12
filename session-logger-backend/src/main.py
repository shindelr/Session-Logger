"""FastAPI entry point."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from routers import locations, sessions


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Share one HTTP client across requests."""
    async with httpx.AsyncClient(timeout=10) as http:
        app.state.http = http
        yield


app = FastAPI(title="Session Logger", lifespan=lifespan)
app.include_router(locations.router)
app.include_router(sessions.router)


@app.get("/health")
async def health() -> dict[str, str]:
    """Liveness check."""
    return {"status": "ok"}
