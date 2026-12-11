"""Log a surf session with its conditions."""

from collections.abc import Mapping
from datetime import datetime

from clients import Client, StationUnavailable
from models import Location, Station, SurfSession, SurfSessionCreate
from services.location_timezone import location_timezone
from sqlmodel.ext.asyncio.session import AsyncSession

SWELL_AND_WIND_FIELDS = (
    "wave_height",
    "dominant_period",
    "wave_dir",
    "wave_dir_cardinal",
    "wind_speed",
    "gust_speed",
    "wind_dir",
    "wind_dir_cardinal",
)
TEMP_FIELDS = ("air_temp", "water_temp")
TIDE_FIELDS = ("tide_incoming", "tide_max", "tide_min", "tide_median")


async def log_session(
    form: SurfSessionCreate, db_session: AsyncSession, clients: Mapping[str, Client]
) -> SurfSession:
    """Fetch conditions for the session window and save the session."""
    location = await db_session.get_one(Location, form.location_id)
    timezone = location_timezone(location)
    start = datetime.combine(form.date, form.time_in, timezone)
    end = datetime.combine(form.date, form.time_out, timezone)

    surf = SurfSession.model_validate(form)
    for station_pk, fields in (
        (location.swell_and_wind_station_id, SWELL_AND_WIND_FIELDS),
        (location.temp_station_id, TEMP_FIELDS),
        (location.tide_station_id, TIDE_FIELDS),
    ):
        station = await db_session.get_one(Station, station_pk)
        try:
            readings = await clients[station.api](station.station_id, start, end)
        except StationUnavailable:
            surf.needs_backfill = True
            continue
        for field in fields:
            setattr(surf, field, readings.get(field))

    db_session.add(surf)
    await db_session.commit()
    return surf
