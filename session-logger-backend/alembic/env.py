"""Run migrations against DATABASE_URL."""

import asyncio
from logging.config import fileConfig

from sqlalchemy import Connection, Table
from sqlalchemy.sql.schema import SchemaItem
from sqlmodel import SQLModel

import models  # noqa: F401  (registers tables)
from alembic import context
from db import engine

if context.config.config_file_name:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)


def include_object(obj: SchemaItem, name: str | None, type_: str, reflected: bool, compare_to: SchemaItem | None) -> bool:
    """Leave Supabase's auth schema to Supabase."""
    return not (isinstance(obj, Table) and obj.schema == "auth")


def run_migrations(conn: Connection) -> None:
    """Run migrations in one transaction."""
    context.configure(connection=conn, target_metadata=SQLModel.metadata, include_object=include_object)
    with context.begin_transaction():
        context.run_migrations()


async def main() -> None:
    """Connect with the app's async engine."""
    async with engine.connect() as conn:
        await conn.run_sync(run_migrations)
    await engine.dispose()


asyncio.run(main())
