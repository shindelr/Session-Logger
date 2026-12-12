from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest

from models import Reading

FIXTURES = Path(__file__).parent / "fixtures"

# Crosses midnight UTC and a month boundary.
START = datetime(2026, 10, 31, 23, 30, tzinfo=UTC)
END = datetime(2026, 11, 1, 1, 0, tzinfo=UTC)

# The 00:20 row of each tests/fixtures/ndbc_*.txt.
ROW_TIME = datetime(2026, 11, 1, 0, 20, tzinfo=UTC)
EXPECTED = {
    "46050": Reading(
        time=ROW_TIME,
        wave_height=1.1,
        dominant_period=15.0,
        wave_dir=225,
        wind_speed=3.0,
        gust_speed=4.0,
        wind_dir=350,
    ),
    "46097": Reading(
        time=ROW_TIME,
        wave_height=0.8,
        wave_dir=248,
        wind_speed=4.0,
        wind_dir=340,
        air_temp=11.7,
        water_temp=12.4,
    ),
}


def serve_saved_file(request: httpx.Request) -> httpx.Response:
    """Answer NDBC realtime URLs from tests/fixtures."""
    assert request.url.host == "www.ndbc.noaa.gov"
    assert request.url.path.startswith("/data/realtime2/")
    return httpx.Response(200, text=(FIXTURES / f"ndbc_{Path(request.url.path).name}").read_text())


@pytest.mark.asyncio
@pytest.mark.parametrize("station_id", EXPECTED)
async def test_returns_readings_in_the_window(station_id: str) -> None:
    """Rows in the window are converted, oldest first, and missing values are null."""
    from clients.ndbc import NdbcClient

    async with httpx.AsyncClient(transport=httpx.MockTransport(serve_saved_file)) as http:
        readings = await NdbcClient(http)(station_id, START, END)

    times = [reading.time for reading in readings]
    assert times == sorted(times)
    assert (times[0], times[-1]) == (START + timedelta(minutes=10), END)  # no 23:30 row
    assert EXPECTED[station_id] in readings


@pytest.mark.asyncio
async def test_failed_request_raises_station_unavailable() -> None:
    """log_session() relies on this to flag the session for backfill."""
    from clients import StationUnavailable
    from clients.ndbc import NdbcClient

    down = httpx.MockTransport(lambda _: httpx.Response(503))
    async with httpx.AsyncClient(transport=down) as http:
        with pytest.raises(StationUnavailable):
            await NdbcClient(http)("46050", START, END)


@pytest.mark.asyncio
async def test_unparseable_body_raises_station_unavailable() -> None:
    """A bad body is a failed fetch, not a crash that loses the session."""
    from clients import StationUnavailable
    from clients.ndbc import NdbcClient

    maintenance = httpx.MockTransport(lambda _: httpx.Response(200, text="<html>Down for maintenance</html>"))
    async with httpx.AsyncClient(transport=maintenance) as http:
        with pytest.raises(StationUnavailable):
            await NdbcClient(http)("46050", START, END)


@pytest.mark.asyncio
async def test_unpublished_readings_raise_station_unavailable() -> None:
    """A session that ends after the newest row is retried later, not saved with partial data."""
    from clients import StationUnavailable
    from clients.ndbc import NdbcClient

    after_newest_row = END + timedelta(hours=2)
    async with httpx.AsyncClient(transport=httpx.MockTransport(serve_saved_file)) as http:
        with pytest.raises(StationUnavailable):
            await NdbcClient(http)("46050", START, after_newest_row)
