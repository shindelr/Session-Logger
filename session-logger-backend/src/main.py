"""FastAPI entry point."""

import logging
import time
import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, Response

from logging_config import configure_logging, request_id
from routers import locations, sessions

configure_logging()
access_log = logging.getLogger("access")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Share one HTTP client across requests."""
    async with httpx.AsyncClient(timeout=10) as http:
        app.state.http = http
        yield


app = FastAPI(title="Session Logger", lifespan=lifespan)
app.include_router(locations.router)
app.include_router(sessions.router)


@app.middleware("http")
async def log_request(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    """Log each request with an ID, status and duration."""
    request_id.set(uuid.uuid4().hex)
    start, status = time.perf_counter(), 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        duration_ms = round((time.perf_counter() - start) * 1000)
        access_log.info("request", extra={"method": request.method, "path": request.url.path, "status": status, "duration_ms": duration_ms})


@app.get("/health")
async def health() -> dict[str, str]:
    """Liveness check."""
    return {"status": "ok"}
