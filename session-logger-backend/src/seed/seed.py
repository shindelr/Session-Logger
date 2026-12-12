"""Seed stations and spots"""

import asyncio
import json
from pathlib import Path

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db import engine
from models import Location, Station

SEED_FILE = Path(__file__).with_name("seed.json")


async def seed(session: AsyncSession) -> None:
    """Add or update the stations and spots in seed.json."""
    data = json.loads(SEED_FILE.read_text())

    # merge() updates the row when the id exists and inserts when it is None.
    station_ids = dict((await session.exec(select(Station.station_id, Station.id))).all())
    for row in data["stations"]:
        row["id"] = station_ids.get(row["station_id"])
        station = await session.merge(Station.model_validate(row))
        await session.flush()
        station_ids[station.station_id] = station.id

    spot_ids = dict((await session.exec(select(Location.spot_name, Location.id))).all())
    for row in data["locations"]:
        row["id"] = spot_ids.get(row["spot_name"])
        for key in ("swell_and_wind_station", "temp_station", "tide_station"):
            row[f"{key}_id"] = station_ids[row.pop(key)]
        await session.merge(Location.model_validate(row))

    await session.commit()


async def main() -> None:
    """Seed the DATABASE_URL database."""
    async with AsyncSession(engine) as session:
        await seed(session)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
