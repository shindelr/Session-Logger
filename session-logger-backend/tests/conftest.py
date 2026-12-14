import os
from collections.abc import AsyncIterator

import httpx
import pytest_asyncio
from sqlalchemy.util import greenlet_spawn
from sqlalchemy_utils import create_database, database_exists
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

TEST_DB_URL = "postgresql+asyncpg://postgres:postgres@127.0.0.1:54322/session_logger_test"

# Set before db.py is imported so tests never touch the dev database.
os.environ["DATABASE_URL"] = TEST_DB_URL


async def ensure_test_db() -> None:
    """Create the test database if missing."""
    # greenlet_spawn lets these sync helpers use the asyncpg driver.
    if not await greenlet_spawn(database_exists, TEST_DB_URL):
        await greenlet_spawn(create_database, TEST_DB_URL)


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """Session on freshly created tables."""
    from db import engine
    from models import create_auth_stub

    await ensure_test_db()
    async with engine.begin() as conn:
        await conn.run_sync(create_auth_stub)
        await conn.run_sync(SQLModel.metadata.drop_all)
        await conn.run_sync(SQLModel.metadata.create_all)
    async with AsyncSession(engine) as session:
        yield session
    await engine.dispose()


@pytest_asyncio.fixture
async def api(db_session: AsyncSession) -> AsyncIterator[httpx.AsyncClient]:
    """HTTP client for the app, on the same fresh tables as db_session."""
    from main import app

    transport = httpx.ASGITransport(app=app)
    async with app.router.lifespan_context(app), httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
