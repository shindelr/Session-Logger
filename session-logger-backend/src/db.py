"""Async database engine and session dependency."""

import os
from collections.abc import AsyncIterator

from dotenv import load_dotenv
from sqlalchemy import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel.ext.asyncio.session import AsyncSession

from local_db import LOCAL_HOSTS

load_dotenv()

def database_url() -> str:
    """DATABASE_URL, refusing a remote database unless APP_ENV is production."""
    url = os.environ["DATABASE_URL"]
    if make_url(url).host not in LOCAL_HOSTS and os.environ.get("APP_ENV") != "production":
        raise RuntimeError("DATABASE_URL is not local. Set APP_ENV=production to use it.")
    return url


# No pool: each serverless instance would otherwise hold idle connections against the Supabase pooler.
engine: AsyncEngine = create_async_engine(database_url(), poolclass=NullPool)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Yield one session per request."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session
