from datetime import UTC, datetime

import pytest
from sqlmodel.ext.asyncio.session import AsyncSession


async def save_agate_beach(db_session: AsyncSession) -> int:
    """Save a location with its three stations."""
    from models import Location, Station

    swell_and_wind = Station(
        station_id="46050", organization="NDBC", api="ndbc", lat=44.679, long=-124.535
    )
    temp = Station(station_id="46097", organization="OOI", api="ndbc", lat=44.639, long=-124.304)
    tide = Station(
        station_id="9435380",
        organization="NOAA CO-OPS",
        api="coops",
        lat=44.625446,
        long=-124.044945,
    )
    db_session.add_all([swell_and_wind, temp, tide])
    await db_session.flush()
    assert swell_and_wind.id and temp.id and tide.id

    location = Location(
        spot_name="Agate Beach",
        lat=44.674131,
        long=-124.063319,
        swell_and_wind_station_id=swell_and_wind.id,
        temp_station_id=temp.id,
        tide_station_id=tide.id,
    )
    db_session.add(location)
    await db_session.flush()
    assert location.id is not None
    location_id = location.id
    await db_session.commit()
    db_session.expunge_all()  # force later reads to hit the database
    return location_id


@pytest.mark.asyncio
async def test_location_links_to_its_three_stations(db_session: AsyncSession) -> None:
    from models import Location, Station

    location = await db_session.get_one(Location, await save_agate_beach(db_session))

    swell = await db_session.get_one(Station, location.swell_and_wind_station_id)
    temp = await db_session.get_one(Station, location.temp_station_id)
    tide = await db_session.get_one(Station, location.tide_station_id)
    assert [s.station_id for s in (swell, temp, tide)] == ["46050", "46097", "9435380"]
    assert (swell.organization, swell.lat, swell.long) == ("NDBC", 44.679, -124.535)
    assert [s.api for s in (swell, temp, tide)] == ["ndbc", "ndbc", "coops"]


@pytest.mark.asyncio
async def test_session_saves(db_session: AsyncSession) -> None:
    from models import SurfSession

    surf = SurfSession(
        location_id=await save_agate_beach(db_session),
        started_at=datetime(2026, 12, 10, 22, 0, tzinfo=UTC),
        ended_at=datetime(2026, 12, 10, 23, 30, tzinfo=UTC),
        rating=4,
    )
    expected = surf.model_dump(exclude={"id"})
    db_session.add(surf)
    await db_session.flush()
    surf_id = surf.id
    await db_session.commit()
    db_session.expunge_all()

    saved = await db_session.get_one(SurfSession, surf_id)

    assert saved.model_dump(exclude={"id"}) == expected


@pytest.mark.asyncio
async def test_db_session_has_auth_users_stub(db_session: AsyncSession) -> None:
    """Test tables include a stub of Supabase's auth.users."""
    from sqlalchemy import inspect

    conn = await db_session.connection()
    tables = await conn.run_sync(
        lambda sync_conn: inspect(sync_conn).get_table_names(schema="auth")
    )

    assert "users" in tables


@pytest.mark.asyncio
async def test_deleting_user_keeps_their_sessions_anonymized(db_session: AsyncSession) -> None:
    """A deleted user's sessions stay, with user_id cleared."""
    from uuid import uuid4

    from sqlalchemy import delete, insert

    from models import SurfSession, auth_users

    user_id = uuid4()
    await (await db_session.connection()).execute(insert(auth_users).values(id=user_id))
    surf = SurfSession(
        location_id=await save_agate_beach(db_session),
        started_at=datetime(2026, 12, 10, 22, 0, tzinfo=UTC),
        ended_at=datetime(2026, 12, 10, 23, 30, tzinfo=UTC),
        rating=4,
        user_id=user_id,
    )
    db_session.add(surf)
    await db_session.flush()
    surf_id = surf.id

    await (await db_session.connection()).execute(delete(auth_users).where(auth_users.c.id == user_id))
    await db_session.commit()
    db_session.expunge_all()

    assert (await db_session.get_one(SurfSession, surf_id)).user_id is None
