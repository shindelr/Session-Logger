import json
from datetime import UTC, date, datetime, time
from typing import Any

import pytest
import pytest_asyncio
from models import Conditions, Location, SurfSession, SurfSessionCreate
from seed.seed import SEED_FILE, seed
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

SPOT = json.loads(SEED_FILE.read_text())["locations"][0]
SWELL_STATION, TEMP_STATION, TIDE_STATION = (
    SPOT[key] for key in ("swell_and_wind_station", "temp_station", "tide_station")
)

SWELL_AND_WIND: dict[str, Any] = {
    "wave_height": 8.2,
    "dominant_period": 12.0,
    "wave_dir": 290,
    "wave_dir_cardinal": "W",
    "wind_speed": 10.5,
    "gust_speed": 14.1,
    "wind_dir": 180,
    "wind_dir_cardinal": "S",
}
TEMPS: dict[str, Any] = {"air_temp": 51.3, "water_temp": 53.6}
TIDE: dict[str, Any] = {"tide_incoming": True, "tide_max": 7.4, "tide_min": 5.2, "tide_median": 6.3}

# Both buoys also report readings that belong to the other one's role.
READINGS = {
    SWELL_STATION: Conditions(**SWELL_AND_WIND, air_temp=-1.0, water_temp=-1.0),
    TEMP_STATION: Conditions(**TEMPS, wave_height=-1.0, wind_speed=-1.0),
    TIDE_STATION: Conditions(**TIDE),
}


class StubClient:
    """Returns canned readings and records its calls."""

    def __init__(self) -> None:
        self.down = False
        self.calls: set[tuple[str, datetime, datetime]] = set()

    async def __call__(self, station_id: str, start: datetime, end: datetime) -> Conditions:
        from clients import StationUnavailable

        self.calls.add((station_id, start, end))
        if self.down:
            raise StationUnavailable(station_id)
        return READINGS[station_id]


@pytest.fixture
def clients() -> dict[str, StubClient]:
    """One stub per Station.api value."""
    return {"ndbc": StubClient(), "coops": StubClient()}


@pytest_asyncio.fixture
async def form(db_session: AsyncSession) -> SurfSessionCreate:
    """Session at a spot in Hawaii, crossing midnight UTC."""
    await seed(db_session)
    query = select(Location).where(Location.spot_name == SPOT["spot_name"])
    spot = (await db_session.exec(query)).one()
    assert spot.id is not None
    location_id = spot.id
    spot.lat, spot.long = 21.665, -158.053  # moved, so a hardcoded Pacific timezone fails
    await db_session.commit()
    return SurfSessionCreate(
        location_id=location_id,
        date=date(2026, 12, 10),
        time_in=time(13, 30),
        time_out=time(15, 0),
        rating=4,
        notes="Clean",
    )


@pytest.mark.asyncio
async def test_session_saves_with_station_conditions(
    db_session: AsyncSession, form: SurfSessionCreate, clients: dict[str, StubClient]
) -> None:
    """The saved row has the form plus each station's own readings."""
    from services.log_session import log_session

    await log_session(form, db_session, clients)

    await db_session.rollback()  # discard anything not committed
    saved = (await db_session.exec(select(SurfSession))).one()
    assert saved.model_dump(exclude={"id", "user_id"}) == {
        **form.model_dump(),
        **SWELL_AND_WIND,
        **TEMPS,
        **TIDE,
        "needs_backfill": False,
    }


@pytest.mark.asyncio
async def test_stations_go_to_the_right_client(
    db_session: AsyncSession, form: SurfSessionCreate, clients: dict[str, StubClient]
) -> None:
    """Station.api picks the client, which gets the window in the spot's timezone."""
    from services.log_session import log_session

    await log_session(form, db_session, clients)

    window = (datetime(2026, 12, 10, 23, 30, tzinfo=UTC), datetime(2026, 12, 11, 1, 0, tzinfo=UTC))
    assert clients["ndbc"].calls == {(SWELL_STATION, *window), (TEMP_STATION, *window)}
    assert clients["coops"].calls == {(TIDE_STATION, *window)}


@pytest.mark.asyncio
async def test_session_saves_when_an_api_is_down(
    db_session: AsyncSession, form: SurfSessionCreate, clients: dict[str, StubClient]
) -> None:
    """Failed readings are null, the rest are kept, and the row is flagged for backfill."""
    from services.log_session import log_session

    clients["coops"].down = True

    await log_session(form, db_session, clients)

    await db_session.rollback()  # discard anything not committed
    saved = (await db_session.exec(select(SurfSession))).one()
    assert saved.model_dump(exclude={"id", "user_id"}) == {
        **form.model_dump(),
        **SWELL_AND_WIND,
        **TEMPS,
        **dict.fromkeys(TIDE),
        "needs_backfill": True,
    }
