import json
from datetime import UTC, date, datetime, time, timedelta

import pytest
import pytest_asyncio
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from models import (
    STATION_ROLES,
    Location,
    Reading,
    SessionReading,
    Station,
    SurfSession,
    SurfSessionCreate,
)
from seed.seed import SEED_FILE, seed

SPOT = json.loads(SEED_FILE.read_text())["locations"][0]
TEMP_STATION, SWELL_STATION, WIND_STATION, TIDE_STATION = (SPOT[f"{role}_station"] for role in STATION_ROLES)

START = datetime(2026, 12, 10, 23, 30, tzinfo=UTC)
MIDDLE = datetime(2026, 12, 11, 0, 10, tzinfo=UTC)
END = datetime(2026, 12, 11, 1, 0, tzinfo=UTC)

READINGS = {
    SWELL_STATION: [
        Reading(
            time=START,
            wave_height=8.0,
            dominant_period=12.0,
            wave_dir=340,
            wind_speed=4.0,
            gust_speed=6.0,
            wind_dir=90,
        ),
        Reading(
            time=END,
            wave_height=9.0,
            wave_dir=2,
            wind_speed=8.0,
            gust_speed=10.0,
            wind_dir=300,
        ),
    ],
    TEMP_STATION: [
        Reading(time=START, air_temp=50.0, water_temp=54.0),
        Reading(time=END, air_temp=52.0, water_temp=55.0),
    ],
    TIDE_STATION: [
        Reading(time=START, water_level=5.0),
        Reading(time=MIDDLE, water_level=5.5),
        Reading(time=END, water_level=7.0),
    ],
}

class StubClient:
    """Returns canned readings and records its calls."""

    def __init__(self) -> None:
        self.down = False
        self.calls: list[tuple[str, datetime, datetime]] = []

    async def __call__(self, station_id: str, start: datetime, end: datetime) -> list[Reading]:
        from clients import StationUnavailable

        self.calls.append((station_id, start, end))
        if self.down:
            raise StationUnavailable(station_id)
        return READINGS[station_id]


@pytest.fixture
def clients() -> dict[str, StubClient]:
    """One stub per Station.api value."""
    return {"ndbc": StubClient(), "coops": StubClient()}


@pytest_asyncio.fixture
async def form(db_session: AsyncSession) -> SurfSessionCreate:
    """Session from START to END, in local time at a spot in Hawaii."""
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


async def saved_readings(db_session: AsyncSession, surf: SurfSession) -> dict[str, list[Reading]]:
    """The session's readings in time order, in the shape of READINGS."""
    query = (
        select(Station.station_id, SessionReading)
        .join(SessionReading)
        .where(SessionReading.session_id == surf.id)
        .order_by(col(SessionReading.time))
    )
    saved: dict[str, list[Reading]] = {}
    for station_id, row in (await db_session.exec(query)).all():
        saved.setdefault(station_id, []).append(Reading.model_validate(row.model_dump()))
    return saved


@pytest.mark.asyncio
async def test_session_saves_in_utc(
    db_session: AsyncSession, form: SurfSessionCreate, clients: dict[str, StubClient]
) -> None:
    """The saved row has the form, with its local times in UTC."""
    from services.log_session import log_session

    await log_session(form, db_session, clients)

    await db_session.rollback()  # discard anything not committed
    saved = (await db_session.exec(select(SurfSession))).one()
    assert saved.model_dump(exclude={"id", "user_id"}) == {
        **form.model_dump(exclude={"date", "time_in", "time_out"}),
        "started_at": START,
        "ended_at": END,
        "needs_backfill": False,
    }


@pytest.mark.asyncio
async def test_stations_go_to_the_right_client(
    db_session: AsyncSession, form: SurfSessionCreate, clients: dict[str, StubClient]
) -> None:
    """Station.api picks the client, which gets the session window."""
    from services.log_session import log_session

    await log_session(form, db_session, clients)

    assert sorted(clients["ndbc"].calls) == sorted([(SWELL_STATION, START, END), (TEMP_STATION, START, END)])
    assert clients["coops"].calls == [(TIDE_STATION, START, END)]


@pytest.mark.asyncio
async def test_shared_station_is_fetched_once(
    db_session: AsyncSession, form: SurfSessionCreate, clients: dict[str, StubClient]
) -> None:
    """Swell and wind on one buoy cost one fetch, which brings both datasets."""
    from services.log_session import log_session

    assert WIND_STATION == SWELL_STATION  # seed.json's spot shares a buoy

    await log_session(form, db_session, clients)

    assert [call[0] for call in clients["ndbc"].calls].count(SWELL_STATION) == 1


@pytest.mark.asyncio
async def test_every_reading_is_saved(
    db_session: AsyncSession, form: SurfSessionCreate, clients: dict[str, StubClient]
) -> None:
    """Swell, wind, temperature and tide readings are kept for each station."""
    from services.log_session import log_session

    await log_session(form, db_session, clients)

    await db_session.rollback()  # discard anything not committed
    surf = (await db_session.exec(select(SurfSession))).one()
    assert await saved_readings(db_session, surf) == READINGS


@pytest.mark.asyncio
async def test_session_saves_when_an_api_is_down(
    db_session: AsyncSession, form: SurfSessionCreate, clients: dict[str, StubClient]
) -> None:
    """The other stations' readings are kept and the session is flagged for backfill."""
    from services.log_session import log_session

    clients["coops"].down = True

    await log_session(form, db_session, clients)

    await db_session.rollback()  # discard anything not committed
    surf = (await db_session.exec(select(SurfSession))).one()
    assert surf.needs_backfill
    assert await saved_readings(db_session, surf) == {
        station_id: READINGS[station_id] for station_id in (SWELL_STATION, TEMP_STATION)
    }


@pytest.mark.asyncio
async def test_time_out_before_time_in_ends_next_day(
    db_session: AsyncSession, form: SurfSessionCreate, clients: dict[str, StubClient]
) -> None:
    """A session past midnight ends on the day after the form's date."""
    from services.log_session import log_session

    late = form.model_copy(update={"time_in": time(23, 0), "time_out": time(1, 0)})

    await log_session(late, db_session, clients)

    await db_session.rollback()  # discard anything not committed
    surf = (await db_session.exec(select(SurfSession))).one()
    assert surf.ended_at - surf.started_at == timedelta(hours=2)
