"""Log a surf session with its conditions."""

from collections.abc import Mapping
from datetime import UTC, datetime

from clients import Client, StationUnavailable
from models import Location, Reading, SessionReading, Station, SurfSession, SurfSessionCreate
from services.location_timezone import location_timezone
from sqlmodel.ext.asyncio.session import AsyncSession


async def log_session(
    form: SurfSessionCreate, db_session: AsyncSession, clients: Mapping[str, Client]
) -> SurfSession:
    """Fetch readings for the session window and save them with the session."""
    location = await db_session.get_one(Location, form.location_id)
    timezone = location_timezone(location)
    start = datetime.combine(form.date, form.time_in, timezone).astimezone(UTC)
    end = datetime.combine(form.date, form.time_out, timezone).astimezone(UTC)

    surf = SurfSession.model_validate(form, update={"started_at": start, "ended_at": end})
    readings: dict[int, list[Reading]] = {}
    for station_pk in (
        location.swell_and_wind_station_id,
        location.temp_station_id,
        location.tide_station_id,
    ):
        station = await db_session.get_one(Station, station_pk)
        try:
            readings[station_pk] = await clients[station.api](station.station_id, start, end)
        except StationUnavailable:
            surf.needs_backfill = True

    db_session.add(surf)
    await db_session.flush()  # sets surf.id
    db_session.add_all(
        SessionReading.model_validate(row, update={"session_id": surf.id, "station_id": station_pk})
        for station_pk, rows in readings.items()
        for row in rows
    )
    await db_session.commit()
    return surf
