import json
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
from sqlmodel import func, select
from sqlmodel.ext.asyncio.session import AsyncSession

from models import Location, SessionReading, Station, SurfSession
from seed.seed import SEED_FILE, seed
from services.location_timezone import location_timezone

FIXTURES = Path(__file__).parent / "fixtures"
SPOT = json.loads(SEED_FILE.read_text())["locations"][0]

# A window every station fixture covers: tests/fixtures/ndbc_*.txt and coops_9435380_nov1.json.
START = datetime(2026, 10, 31, 23, 30, tzinfo=UTC)
END = datetime(2026, 11, 1, 1, 0, tzinfo=UTC)


def noaa(request: httpx.Request) -> httpx.Response:
    """Answer NDBC and CO-OPS requests from tests/fixtures."""
    if request.url.host == "www.ndbc.noaa.gov":
        return httpx.Response(200, text=(FIXTURES / f"ndbc_{Path(request.url.path).name}").read_text())
    return httpx.Response(200, text=(FIXTURES / "coops_9435380_nov1.json").read_text())


@pytest_asyncio.fixture
async def form(db_session: AsyncSession) -> dict[str, object]:
    """The form body for a session from START to END, in the spot's local time."""
    await seed(db_session)
    spot = (await db_session.exec(select(Location).where(Location.spot_name == SPOT["spot_name"]))).one()
    local_start, local_end = (t.astimezone(location_timezone(spot)) for t in (START, END))
    return {
        "location_id": spot.id,
        "date": local_start.date().isoformat(),
        "time_in": local_start.time().isoformat("minutes"),
        "time_out": local_end.time().isoformat("minutes"),
        "rating": 4,
        "notes": "Clean",
    }


@pytest.mark.asyncio
async def test_logs_session_with_readings_from_every_station(
    db_session: AsyncSession, api: httpx.AsyncClient, form: dict[str, object]
) -> None:
    """The real clients fetch over stubbed HTTP and every station's readings are saved."""
    from clients import get_http
    from main import app

    async with httpx.AsyncClient(transport=httpx.MockTransport(noaa)) as http:
        app.dependency_overrides[get_http] = lambda: http
        response = await api.post("/sessions", json=form)

    assert response.status_code == 201
    body = response.json()
    assert datetime.fromisoformat(body["started_at"]) == START
    assert datetime.fromisoformat(body["ended_at"]) == END
    assert body["needs_backfill"] is False

    saved = (await db_session.exec(select(SurfSession))).one()
    query = (
        select(Station.station_id, func.count())
        .join(SessionReading)
        .where(SessionReading.session_id == saved.id)
        .group_by(Station.station_id)
    )
    counts = dict((await db_session.exec(query)).all())
    stations = {SPOT[key] for key in ("swell_and_wind_station", "temp_station", "tide_station")}
    assert set(counts) == stations


@pytest.mark.asyncio
async def test_invalid_form_is_rejected(api: httpx.AsyncClient, form: dict[str, object]) -> None:
    """Validation fails before any station is fetched."""
    response = await api.post("/sessions", json={**form, "rating": 6})

    assert response.status_code == 422
