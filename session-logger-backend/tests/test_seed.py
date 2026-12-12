import json
from pathlib import Path
from typing import Any

import pytest
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from models import Location, Station

SEED_DATA = json.loads((Path(__file__).parents[1] / "src" / "seed" / "seed.json").read_text())


async def read_db(session: AsyncSession) -> dict[str, list[dict[str, Any]]]:
    """Saved stations and spots, in the shape of seed.json."""
    session.expunge_all()  # force reads to hit the database
    stations = (await session.exec(select(Station).order_by(col(Station.id)))).all()
    locations = (await session.exec(select(Location).order_by(col(Location.id)))).all()
    station_ids = {station.id: station.station_id for station in stations}
    return {
        "stations": [station.model_dump(exclude={"id"}) for station in stations],
        "locations": [
            {
                "spot_name": spot.spot_name,
                "lat": spot.lat,
                "long": spot.long,
                "swell_and_wind_station": station_ids[spot.swell_and_wind_station_id],
                "temp_station": station_ids[spot.temp_station_id],
                "tide_station": station_ids[spot.tide_station_id],
            }
            for spot in locations
        ],
    }


@pytest.mark.asyncio
async def test_seed_saves_stations_and_spots(db_session: AsyncSession) -> None:
    """The database matches seed.json, including each spot's stations."""
    from seed.seed import seed

    await seed(db_session)

    assert await read_db(db_session) == SEED_DATA


@pytest.mark.asyncio
async def test_seed_twice_creates_no_duplicates(db_session: AsyncSession) -> None:
    """Running the seed again adds no rows."""
    from seed.seed import seed

    await seed(db_session)
    await seed(db_session)

    assert await read_db(db_session) == SEED_DATA


@pytest.mark.asyncio
async def test_seed_updates_changed_spot(db_session: AsyncSession) -> None:
    """Reseeding restores a spot that differs from seed.json."""
    from seed.seed import seed

    await seed(db_session)
    spot = (await db_session.exec(select(Location))).first()
    assert spot
    spot.lat = 0
    spot.tide_station_id = spot.temp_station_id
    await db_session.commit()
    assert await read_db(db_session) != SEED_DATA

    await seed(db_session)

    assert await read_db(db_session) == SEED_DATA


def test_every_seeded_station_has_a_client() -> None:
    """A station whose api has no client would fail mid-request and lose the session."""
    from clients.registry import CLIENTS

    assert {station["api"] for station in SEED_DATA["stations"]} <= CLIENTS.keys()
