import os
from collections.abc import AsyncIterator

import asyncpg
import pytest_asyncio
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

SERVER = "postgres:postgres@127.0.0.1:54322"
TEST_DB = "session_logger_test"

# Set before db.py is imported so tests never touch the dev database.
os.environ["DATABASE_URL"] = f"postgresql+asyncpg://{SERVER}/{TEST_DB}"


async def ensure_test_db() -> None:
    """Create the test database if missing."""
    conn = await asyncpg.connect(f"postgresql://{SERVER}/postgres")
    try:
        if not await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", TEST_DB):
            await conn.execute(f"CREATE DATABASE {TEST_DB}")
    finally:
        await conn.close()


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """Session on freshly created tables."""
    import models  # noqa: F401  (registers tables)
    from db import engine

    await ensure_test_db()
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
        await conn.run_sync(SQLModel.metadata.create_all)
    async with AsyncSession(engine) as session:
        yield session
    await engine.dispose()
