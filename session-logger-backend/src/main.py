"""FastAPI entry point."""

import asyncio
import logging
import time
import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress

import httpx
from fastapi import FastAPI, Request, Response

from logging_config import configure_logging, request_id
from routers import locations, sessions
from services.backfill import backfill_loop

configure_logging()
access_log = logging.getLogger("access")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Share one HTTP client and run the backfill worker."""
    async with httpx.AsyncClient(timeout=10) as http:
        app.state.http = http
        backfill = asyncio.create_task(backfill_loop(http), name="backfill")
        try:
            yield
        finally:  # stop before the HTTP client closes
            backfill.cancel()
            with suppress(asyncio.CancelledError):
                await backfill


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
