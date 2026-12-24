"""Fill in the readings of flagged sessions."""

import asyncio
import logging
from collections import defaultdict
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col, or_, select, update
from sqlmodel.ext.asyncio.session import AsyncSession

from clients import Client
from clients.registry import build_clients
from db import engine
from logging_config import configure_logging, request_id
from models import Location, SessionReading, Station, SurfSession
from services.log_session import fetch_readings, session_readings

logger = logging.getLogger(__name__)

MIN_AGE = timedelta(minutes=30)
MAX_AGE = timedelta(days=45)  # about what NDBC's realtime files keep


async def backfill_sessions(db_session: AsyncSession, clients: Mapping[str, Client], now: datetime) -> None:
    """Refetch flagged sessions with one select, insert and update."""
    station_ids = (col(Location.swell_and_wind_station_id), col(Location.temp_station_id), col(Location.tide_station_id))
    query = (
        select(SurfSession.id, SurfSession.started_at, SurfSession.ended_at, Station)
        .join(Location, col(Location.id) == SurfSession.location_id)
        .join(Station, or_(*(col(Station.id) == station_id for station_id in station_ids)))
        .where(col(SurfSession.needs_backfill), col(SurfSession.ended_at).between(now - MAX_AGE, now - MIN_AGE))
    )
    flagged: defaultdict[tuple[int, datetime, datetime], list[Station]] = defaultdict(list)
    for session_id, start, end, station in (await db_session.exec(query)).all():
        assert session_id is not None
        flagged[session_id, start, end].append(station)

    rows, updated = [], []
    for (session_id, start, end), stations in flagged.items():
        try:
            readings, complete = await fetch_readings(stations, start, end, clients)
            rows += [row.model_dump(exclude={"id"}) for row in session_readings(session_id, readings)]
        except Exception:
            logger.exception("backfill failed", extra={"session_id": session_id})
            continue
        if complete:
            updated.append(session_id)

    if rows:
        statement = insert(SessionReading).on_conflict_do_nothing().execution_options(render_nulls=True)  # one batch
        await db_session.exec(statement, params=rows)
    if updated:
        await db_session.exec(update(SurfSession).where(col(SurfSession.id).in_(updated)).values(needs_backfill=False))
    await db_session.commit()
    attempted = [session_id for session_id, _, _ in flagged]
    counts = {"attempted_count": len(attempted), "updated_count": len(updated)}
    logger.info("backfill", extra={"attempted": attempted, "updated": updated, **counts})


async def run_backfill(http: httpx.AsyncClient, now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> None:
    """One backfill run. Errors propagate so the job fails."""
    request_id.set(uuid4().hex)  # groups the run's logs
    try:
        async with AsyncSession(engine) as db_session:
            await backfill_sessions(db_session, build_clients(http), now())
    except Exception:
        logger.exception("backfill run failed")
        raise


async def main() -> None:
    """Entry point for the hourly job."""
    configure_logging()
    async with httpx.AsyncClient(timeout=10) as http:
        await run_backfill(http)


if __name__ == "__main__":
    asyncio.run(main())
