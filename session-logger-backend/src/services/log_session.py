"""Log a surf session with its conditions."""

from collections.abc import Mapping
from datetime import datetime

from clients import Client, StationUnavailable
from models import (
    Location,
    Station,
    SurfSession,
    SurfSessionCreate,
    SwellAndWind,
    Temps,
    Tide,
)
from services.location_timezone import location_timezone
from sqlmodel.ext.asyncio.session import AsyncSession


async def log_session(
    form: SurfSessionCreate, db_session: AsyncSession, clients: Mapping[str, Client]
) -> SurfSession:
    """Fetch conditions for the session window and save the session."""
    location = await db_session.get_one(Location, form.location_id)
    timezone = location_timezone(location)
    start = datetime.combine(form.date, form.time_in, timezone)
    end = datetime.combine(form.date, form.time_out, timezone)

    surf = SurfSession.model_validate(form)
    for station_pk, group in (
        (location.swell_and_wind_station_id, SwellAndWind),
        (location.temp_station_id, Temps),
        (location.tide_station_id, Tide),
    ):
        station = await db_session.get_one(Station, station_pk)
        try:
            readings = await clients[station.api](station.station_id, start, end)
        except StationUnavailable:
            surf.needs_backfill = True
            continue
        surf.sqlmodel_update(readings.model_dump(include=set(group.model_fields)))

    db_session.add(surf)
    await db_session.commit()
    return surf
