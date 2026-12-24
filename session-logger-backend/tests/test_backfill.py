# ruff: noqa: F811 (tests take the imported fixture as an argument)
from datetime import datetime, timedelta

import httpx
import pytest
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession
from test_log_session import saved_readings
from test_sessions_route import END, form, noaa  # noqa: F401 (form is a fixture)

from clients import APIS
from models import SurfSession, SurfSessionCreate

NOW = END + timedelta(hours=1)
NDBC, COOPS = (httpx.URL(APIS[api]["url"]).host for api in ("ndbc", "coops"))


def transport(*down: str, requests: list[httpx.Request] | None = None) -> httpx.MockTransport:
    """The saved NOAA responses, with the given hosts failing."""

    def handler(request: httpx.Request) -> httpx.Response:
        if requests is not None:
            requests.append(request)
        return httpx.Response(503) if request.url.host in down else noaa(request)

    return httpx.MockTransport(handler)


async def log(db_session: AsyncSession, body: dict[str, object], *down: str) -> None:
    """Log a session while the given hosts are down."""
    from clients.registry import build_clients
    from services.log_session import log_session

    async with httpx.AsyncClient(transport=transport(*down)) as http:
        await log_session(SurfSessionCreate.model_validate(body), db_session, build_clients(http))


async def backfill(db_session: AsyncSession, upstream: httpx.MockTransport, now: datetime = NOW) -> None:
    """One pass of the worker."""
    from clients.registry import build_clients
    from services.backfill import backfill_sessions

    async with httpx.AsyncClient(transport=upstream) as http:
        await backfill_sessions(db_session, build_clients(http), now)
    await db_session.rollback()  # discard anything not committed


async def sessions(db_session: AsyncSession) -> list[SurfSession]:
    """Every session, oldest first."""
    query = select(SurfSession).order_by(col(SurfSession.id))
    return list((await db_session.exec(query)).all())


@pytest.mark.asyncio
@pytest.mark.parametrize("down", [(NDBC, COOPS), (COOPS,)], ids=["nothing saved yet", "partly saved"])
async def test_backfill_completes_the_session(
    db_session: AsyncSession, form: dict[str, object], down: tuple[str, ...]
) -> None:
    """The result matches a session logged with every station up, with no duplicates."""
    await log(db_session, form, *down)
    await log(db_session, form)

    await backfill(db_session, transport())

    late, on_time = await sessions(db_session)
    assert not late.needs_backfill
    assert await saved_readings(db_session, late) == await saved_readings(db_session, on_time)


@pytest.mark.asyncio
async def test_flag_stays_when_a_station_fails(db_session: AsyncSession, form: dict[str, object]) -> None:
    """The other stations' readings are still saved."""
    await log(db_session, form, NDBC, COOPS)
    await log(db_session, form, COOPS)

    await backfill(db_session, transport(COOPS))

    late, without_tide = await sessions(db_session)
    assert late.needs_backfill
    assert await saved_readings(db_session, late) == await saved_readings(db_session, without_tide)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("down", "age"),
    [((), timedelta(hours=1)), ((COOPS,), timedelta(minutes=29)), ((COOPS,), timedelta(days=46))],
    ids=["not flagged", "too recent", "too old"],
)
async def test_session_is_skipped(
    db_session: AsyncSession, form: dict[str, object], down: tuple[str, ...], age: timedelta
) -> None:
    """No station is fetched."""
    await log(db_session, form, *down)
    requests: list[httpx.Request] = []

    await backfill(db_session, transport(requests=requests), END + age)

    assert not requests


@pytest.mark.asyncio
async def test_run_logs_attempted_and_updated(
    db_session: AsyncSession, form: dict[str, object], caplog: pytest.LogCaptureFixture
) -> None:
    """One session completes. The buoys have not published the other's window."""
    next_day = SurfSessionCreate.model_validate(form).date + timedelta(days=1)
    await log(db_session, form, COOPS)
    await log(db_session, {**form, "date": next_day}, COOPS)
    published, unpublished = [surf.id for surf in await sessions(db_session)]

    with caplog.at_level("INFO"):
        await backfill(db_session, transport(), NOW + timedelta(days=2))

    [record] = [r for r in caplog.records if r.message == "backfill"]
    assert (sorted(record.attempted), record.attempted_count) == ([published, unpublished], 2)
    assert (record.updated, record.updated_count) == ([published], 1)


@pytest.mark.asyncio
async def test_unexpected_error_skips_only_that_session(db_session: AsyncSession, form: dict[str, object]) -> None:
    """The other session is still completed."""
    await log(db_session, form, COOPS)
    await log(db_session, form, COOPS)
    requests: list[httpx.Request] = []

    def fails_first_tide_request(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if [r.url.host for r in requests].count(COOPS) == 1 and request.url.host == COOPS:
            raise RuntimeError("unexpected")
        return noaa(request)

    await backfill(db_session, httpx.MockTransport(fails_first_tide_request))

    assert sorted(surf.needs_backfill for surf in await sessions(db_session)) == [False, True]


@pytest.mark.asyncio
async def test_run_completes_the_session(db_session: AsyncSession, form: dict[str, object]) -> None:
    """The entry point the hourly job calls."""
    from services.backfill import run_backfill

    await log(db_session, form, COOPS)
    await log(db_session, form)

    async with httpx.AsyncClient(transport=transport()) as http:
        await run_backfill(http, now=lambda: NOW)

    await db_session.rollback()  # see the run's commit
    late, on_time = await sessions(db_session)
    assert not late.needs_backfill
    assert await saved_readings(db_session, late) == await saved_readings(db_session, on_time)
