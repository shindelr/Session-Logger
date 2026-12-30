import asyncio
from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import TEST_DB_URL, ensure_test_db
from sqlalchemy import Connection, MetaData, NullPool, Table, inspect, select
from sqlalchemy.ext.asyncio import create_async_engine

ALEMBIC_INI = Path(__file__).parents[1] / "alembic.ini"
APP_TABLES = {"stations", "locations", "sessions", "session_readings"}


async def run_on_test_db[T](fn: Callable[[Connection], T]) -> T:
    """Run a sync Core function on the test database."""
    # NullPool: each asyncio.run() has its own loop, so connections can't be reused.
    engine = create_async_engine(TEST_DB_URL, poolclass=NullPool)
    async with engine.begin() as conn:
        return await conn.run_sync(fn)


def reset_tables(conn: Connection) -> None:
    """Drop every public table, including alembic_version, and stub auth.users."""
    from models import create_auth_stub

    metadata = MetaData()
    metadata.reflect(conn)
    metadata.drop_all(conn)
    create_auth_stub(conn)


def list_tables(conn: Connection) -> set[str]:
    """Table names in the database."""
    return set(inspect(conn).get_table_names())


def tables_without_rls(conn: Connection) -> set[str]:
    """Tables in public with RLS off."""
    pg_tables = Table("pg_tables", MetaData(), schema="pg_catalog", autoload_with=conn)
    query = select(pg_tables.c.tablename).where(pg_tables.c.schemaname == "public", ~pg_tables.c.rowsecurity)
    return set(conn.scalars(query))


@pytest.fixture
def empty_db() -> None:
    """Start with no app tables, and auth.users stubbed."""
    asyncio.run(ensure_test_db())
    asyncio.run(run_on_test_db(reset_tables))


# Not async: Alembic's env.py calls asyncio.run(), which fails inside a running loop.
def test_upgrade_creates_tables(empty_db: None) -> None:
    """Upgrading an empty database creates the app tables."""
    from alembic.config import Config

    from alembic import command

    command.upgrade(Config(ALEMBIC_INI), "head")

    assert APP_TABLES <= asyncio.run(run_on_test_db(list_tables))


def test_downgrade_removes_tables(empty_db: None) -> None:
    """Downgrading to base removes the app tables."""
    from alembic.config import Config

    from alembic import command

    config = Config(ALEMBIC_INI)
    command.upgrade(config, "head")

    command.downgrade(config, "base")

    assert APP_TABLES.isdisjoint(asyncio.run(run_on_test_db(list_tables)))


def test_upgrade_enables_rls_on_every_table(empty_db: None) -> None:
    """Every table in public has RLS on after upgrading."""
    from alembic.config import Config

    from alembic import command

    command.upgrade(Config(ALEMBIC_INI), "head")

    assert asyncio.run(run_on_test_db(tables_without_rls)) == set()


def list_auth_tables(conn: Connection) -> set[str]:
    """Table names in the auth schema."""
    return set(inspect(conn).get_table_names(schema="auth"))


def test_empty_db_has_auth_users_stub(empty_db: None) -> None:
    """Migrations start from a database with Supabase's auth.users stubbed."""
    assert "users" in asyncio.run(run_on_test_db(list_auth_tables))


def test_models_match_migrations(empty_db: None) -> None:
    """Autogenerate finds no changes, so it leaves Supabase's auth schema alone."""
    from alembic.config import Config

    from alembic import command

    config = Config(ALEMBIC_INI)
    command.upgrade(config, "head")

    command.check(config)


def user_foreign_keys(conn: Connection) -> list[tuple[str | None, str, list[str], str | None]]:
    """Foreign keys on sessions.user_id, as (schema, table, columns, on delete)."""
    return [
        (fk["referred_schema"], fk["referred_table"], fk["referred_columns"], fk.get("options", {}).get("ondelete"))
        for fk in inspect(conn).get_foreign_keys("sessions")
        if fk["constrained_columns"] == ["user_id"]
    ]


def test_upgrade_links_sessions_to_auth_users(empty_db: None) -> None:
    """sessions.user_id references auth.users and is cleared when the user is deleted."""
    from alembic.config import Config

    from alembic import command

    command.upgrade(Config(ALEMBIC_INI), "head")

    assert asyncio.run(run_on_test_db(user_foreign_keys)) == [("auth", "users", ["id"], "SET NULL")]


# Last revision before locations had four station roles.
THREE_ROLE_REVISION = "eaf1b5350875"


def save_three_role_spot(conn: Connection) -> None:
    """A spot as stored before the wind role existed."""
    metadata = MetaData()
    metadata.reflect(conn, only=["stations", "locations"])
    stations, locations = metadata.tables["stations"], metadata.tables["locations"]
    station_row = {"organization": "NDBC", "api": "ndbc", "lat": 44.6, "long": -124.5}
    swell, temp, tide = (
        conn.execute(stations.insert().values(station_id=sid, **station_row).returning(stations.c.id)).scalar_one()
        for sid in ("swell", "temp", "tide")
    )
    conn.execute(
        locations.insert().values(
            spot_name="Spot", swell_and_wind_station_id=swell, temp_station_id=temp, tide_station_id=tide
        )
    )


def spot_station_ids(conn: Connection) -> dict[str, str]:
    """The spot's station per role, by station_id."""
    metadata = MetaData()
    metadata.reflect(conn, only=["stations", "locations"])
    stations, locations = metadata.tables["stations"], metadata.tables["locations"]
    role_columns = [c for c in locations.c if c.name.endswith("_station_id")]
    row = conn.execute(select(*role_columns)).one()._mapping
    names = dict(conn.execute(select(stations.c.id, stations.c.station_id)).tuples().all())
    return {column.name.removesuffix("_station_id"): names[row[column]] for column in role_columns}


def test_upgrade_gives_wind_the_swell_station(empty_db: None) -> None:
    """Existing spots keep their stations, and wind starts as the old swell and wind buoy."""
    from alembic.config import Config

    from alembic import command

    config = Config(ALEMBIC_INI)
    command.upgrade(config, THREE_ROLE_REVISION)
    asyncio.run(run_on_test_db(save_three_role_spot))

    command.upgrade(config, "head")

    assert asyncio.run(run_on_test_db(spot_station_ids)) == {
        "temp": "temp",
        "swell": "swell",
        "wind": "swell",
        "tide": "tide",
    }
