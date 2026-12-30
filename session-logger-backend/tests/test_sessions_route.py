import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import func, select
from sqlmodel.ext.asyncio.session import AsyncSession
from test_auth import PUBLISHABLE_KEY, SUPABASE_URL, TOKEN, USER_ID, supabase_auth

from models import (
    STATION_ROLES,
    Location,
    SessionReading,
    Station,
    SurfSession,
    auth_users,
)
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


def upstream(request: httpx.Request) -> httpx.Response:
    """Supabase Auth or NOAA, by host."""
    return supabase_auth(request) if request.url.host == httpx.URL(SUPABASE_URL).host else noaa(request)


@pytest_asyncio.fixture
async def stubbed_api(api: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[httpx.AsyncClient]:
    """The app, with Supabase Auth and NOAA stubbed."""
    from clients import get_http
    from main import app

    monkeypatch.setenv("SUPABASE_URL", SUPABASE_URL)
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", PUBLISHABLE_KEY)
    async with httpx.AsyncClient(transport=httpx.MockTransport(upstream)) as http:
        app.dependency_overrides[get_http] = lambda: http
        yield api


@pytest_asyncio.fixture
async def signed_in(stubbed_api: httpx.AsyncClient, db_session: AsyncSession) -> httpx.AsyncClient:
    """Requests carry USER_ID's token."""
    # The auth stub outlives each test, so the user may already be there.
    await (await db_session.connection()).execute(insert(auth_users).values(id=USER_ID).on_conflict_do_nothing())
    await db_session.commit()
    stubbed_api.headers["Authorization"] = f"Bearer {TOKEN}"
    return stubbed_api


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
    db_session: AsyncSession, signed_in: httpx.AsyncClient, form: dict[str, object]
) -> None:
    """The real clients fetch over stubbed HTTP and every station's readings are saved."""
    response = await signed_in.post("/sessions", json=form)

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
    stations = {SPOT[f"{role}_station"] for role in STATION_ROLES}
    assert set(counts) == stations


@pytest.mark.asyncio
async def test_invalid_form_is_rejected(signed_in: httpx.AsyncClient, form: dict[str, object]) -> None:
    """Validation fails before any station is fetched."""
    response = await signed_in.post("/sessions", json={**form, "rating": 6})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_session_belongs_to_token_user(
    db_session: AsyncSession, signed_in: httpx.AsyncClient, form: dict[str, object]
) -> None:
    """Someone else's user_id in the body is ignored."""
    response = await signed_in.post("/sessions", json={**form, "user_id": str(uuid4())})

    assert response.status_code == 201
    assert (await db_session.exec(select(SurfSession))).one().user_id == USER_ID


@pytest.mark.asyncio
async def test_no_token_is_401(stubbed_api: httpx.AsyncClient, form: dict[str, object]) -> None:
    """Logging a session requires login."""
    response = await stubbed_api.post("/sessions", json=form)

    assert response.status_code == 401
