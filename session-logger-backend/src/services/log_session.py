"""Log a surf session with its conditions."""

import asyncio
import logging
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from clients import Client, StationUnavailable
from models import (
    Location,
    Reading,
    SessionReading,
    Station,
    SurfSession,
    SurfSessionCreate,
)
from services.location_timezone import location_timezone

logger = logging.getLogger(__name__)


async def fetch_readings(
    stations: Sequence[Station], start: datetime, end: datetime, clients: Mapping[str, Client]
) -> tuple[dict[int, list[Reading]], bool]:
    """Readings by station ID, and whether every station answered."""

    async def fetch(station: Station) -> list[Reading] | None:
        try:
            return await clients[station.api](station.station_id, start, end)
        except StationUnavailable as e:
            reason = str(e.__cause__ or e)  # the HTTP or parse error, when there is one
            logger.warning("station unavailable", extra={"station_id": station.station_id, "api": station.api, "reason": reason})
            return None

    results = await asyncio.gather(*(fetch(station) for station in stations))
    readings = {station.id: rows for station, rows in zip(stations, results) if station.id is not None and rows is not None}
    return readings, None not in results


def session_readings(session_id: int, readings: dict[int, list[Reading]]) -> list[SessionReading]:
    """Table rows for a session."""
    return [
        SessionReading.model_validate(row, update={"session_id": session_id, "station_id": station_pk})
        for station_pk, rows in readings.items()
        for row in rows
    ]


async def log_session(
    form: SurfSessionCreate, db_session: AsyncSession, clients: Mapping[str, Client], user_id: UUID | None = None
) -> SurfSession:
    """Fetch readings for the session window and save them with the session."""
    location = await db_session.get_one(Location, form.location_id)
    timezone = location_timezone(location)
    start = datetime.combine(form.date, form.time_in, timezone).astimezone(UTC)
    end_date = form.date + timedelta(days=1) if form.time_out < form.time_in else form.date  # past midnight
    end = datetime.combine(end_date, form.time_out, timezone).astimezone(UTC)

    surf = SurfSession.model_validate(form, update={"started_at": start, "ended_at": end, "user_id": user_id})
    station_ids = (location.swell_and_wind_station_id, location.temp_station_id, location.tide_station_id)
    stations = (await db_session.exec(select(Station).where(col(Station.id).in_(station_ids)))).all()
    readings, complete = await fetch_readings(stations, start, end, clients)
    surf.needs_backfill = not complete

    db_session.add(surf)
    await db_session.flush()  # sets surf.id
    assert surf.id is not None
    db_session.add_all(session_readings(surf.id, readings))
    await db_session.commit()
    return surf
