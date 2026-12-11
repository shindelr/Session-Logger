"""FastAPI entry point."""

from fastapi import FastAPI

app = FastAPI(title="Session Logger")


@app.get("/health")
async def health() -> dict[str, str]:
    """Liveness check."""
    return {"status": "ok"}
