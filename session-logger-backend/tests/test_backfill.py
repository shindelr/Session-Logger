# ruff: noqa: F811 (tests take the imported fixture as an argument)
import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timedelta

import httpx
import pytest
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession
from test_log_session import saved_readings
from test_sessions_route import END, form, noaa  # noqa: F401 (form is a fixture)

from clients import APIS
from logging_config import request_id
from models import SessionReading, SurfSession, SurfSessionCreate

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


@asynccontextmanager
async def running_loop(upstream: httpx.MockTransport) -> AsyncIterator[None]:
    """The worker on a very short interval."""
    from services.backfill import backfill_loop

    async with httpx.AsyncClient(transport=upstream) as http:
        task = asyncio.create_task(backfill_loop(http, timedelta(milliseconds=50), now=lambda: NOW))
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


async def until(condition: Callable[[], Awaitable[bool]]) -> None:
    """Wait for the worker, up to a few seconds."""
    async with asyncio.timeout(5):
        while not await condition():
            await asyncio.sleep(0.01)


async def is_complete(db_session: AsyncSession) -> bool:
    """Whether the only session has lost its flag."""
    await db_session.rollback()  # see the worker's commits
    [surf] = await sessions(db_session)
    return not surf.needs_backfill


@pytest.mark.asyncio
async def test_loop_retries_until_the_session_is_complete(db_session: AsyncSession, form: dict[str, object]) -> None:
    """It runs at once, then again after the interval, with a new log ID each run."""
    await log(db_session, form, COOPS)
    run_ids: list[str | None] = []

    def tide_recovers(request: httpx.Request) -> httpx.Response:
        if request.url.host != COOPS:
            return noaa(request)
        run_ids.append(request_id.get())
        return httpx.Response(503) if len(run_ids) == 1 else noaa(request)

    async with running_loop(httpx.MockTransport(tide_recovers)):
        await until(lambda: is_complete(db_session))

    first, second = run_ids
    assert first and second and first != second


@pytest.mark.asyncio
async def test_failed_run_does_not_stop_the_loop(
    db_session: AsyncSession, form: dict[str, object], caplog: pytest.LogCaptureFixture
) -> None:
    """The database rejects one run, and a later run succeeds."""
    await log(db_session, form, COOPS)
    table = SessionReading.__table__  # pyright: ignore[reportAttributeAccessIssue]
    await (await db_session.connection()).run_sync(table.drop)
    await db_session.commit()

    async def has_failed() -> bool:
        return any(r.message == "backfill run failed" for r in caplog.records)

    async with running_loop(transport()):
        await until(has_failed)
        await (await db_session.connection()).run_sync(table.create)
        await db_session.commit()
        await until(lambda: is_complete(db_session))


@pytest.mark.asyncio
async def test_app_runs_the_loop_until_shutdown(db_session: AsyncSession) -> None:
    """Startup creates the task and shutdown cancels it."""
    from main import app

    async with app.router.lifespan_context(app):
        [task] = [t for t in asyncio.all_tasks() if t.get_name() == "backfill"]
        assert not task.done()

    assert task.cancelled()
