"""Async database engine and session dependency."""

import os
from collections.abc import AsyncIterator

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlmodel.ext.asyncio.session import AsyncSession

load_dotenv()

engine: AsyncEngine = create_async_engine(os.environ["DATABASE_URL"])


async def get_session() -> AsyncIterator[AsyncSession]:
    """Yield one session per request."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session
