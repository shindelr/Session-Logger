from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest

from models import Reading

FIXTURES = Path(__file__).parent / "fixtures"

# The window tests/fixtures/coops_9435380.json was fetched for.
START = datetime(2026, 7, 15, 18, 0, tzinfo=UTC)
END = datetime(2026, 7, 15, 19, 30, tzinfo=UTC)

# The 18:36 row of the fixture.
EXPECTED = Reading(time=datetime(2026, 7, 15, 18, 36, tzinfo=UTC), water_level=1.124)


def serve(fixture: str, end: datetime = END) -> httpx.MockTransport:
    """Answer CO-OPS datagetter requests with a saved response."""

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "api.tidesandcurrents.noaa.gov"
        params = request.url.params
        assert params["station"] == "9435380"
        assert params["begin_date"] == "20260715 18:00"
        assert params["end_date"] >= end.strftime("%Y%m%d %H:%M")
        assert params["time_zone"] == "gmt"
        assert params["units"] == "metric"
        return httpx.Response(200, text=(FIXTURES / fixture).read_text())

    return httpx.MockTransport(handler)


@pytest.mark.asyncio
async def test_returns_readings_in_the_window() -> None:
    """Rows come back oldest first, with water levels as floats."""
    from clients.coops import CoopsClient

    async with httpx.AsyncClient(transport=serve("coops_9435380.json")) as http:
        readings = await CoopsClient(http)("9435380", START, END)

    times = [reading.time for reading in readings]
    assert times == sorted(times)
    assert (times[0], times[-1]) == (START, END)
    assert EXPECTED in readings


@pytest.mark.asyncio
async def test_end_between_rows_returns_readings() -> None:
    """A session ending off the 6-minute grid still counts as published."""
    from clients.coops import CoopsClient

    end = END - timedelta(minutes=3)
    async with httpx.AsyncClient(transport=serve("coops_9435380.json", end)) as http:
        readings = await CoopsClient(http)("9435380", START, end)

    assert readings[-1].time == end - timedelta(minutes=3)


@pytest.mark.asyncio
async def test_unparseable_row_raises_station_unavailable() -> None:
    """A bad body is a failed fetch, not a crash that loses the session."""
    from clients import StationUnavailable
    from clients.coops import CoopsClient

    bad_row = httpx.MockTransport(lambda _: httpx.Response(200, json={"data": [{"t": "soon", "v": "n/a"}]}))
    async with httpx.AsyncClient(transport=bad_row) as http:
        with pytest.raises(StationUnavailable):
            await CoopsClient(http)("9435380", START, END)


@pytest.mark.asyncio
async def test_error_response_raises_station_unavailable() -> None:
    """CO-OPS reports missing data as HTTP 200 with an error body."""
    from clients import StationUnavailable
    from clients.coops import CoopsClient

    async with httpx.AsyncClient(transport=serve("coops_error.json")) as http:
        with pytest.raises(StationUnavailable):
            await CoopsClient(http)("9435380", START, END)


@pytest.mark.asyncio
async def test_failed_request_raises_station_unavailable() -> None:
    """log_session() relies on this to flag the session for backfill."""
    from clients import StationUnavailable
    from clients.coops import CoopsClient

    down = httpx.MockTransport(lambda _: httpx.Response(503))
    async with httpx.AsyncClient(transport=down) as http:
        with pytest.raises(StationUnavailable):
            await CoopsClient(http)("9435380", START, END)


@pytest.mark.asyncio
async def test_unpublished_readings_raise_station_unavailable() -> None:
    """A session that ends after the newest row is retried later, not saved with partial data."""
    from clients import StationUnavailable
    from clients.coops import CoopsClient

    saved = httpx.MockTransport(lambda _: httpx.Response(200, text=(FIXTURES / "coops_9435380.json").read_text()))
    async with httpx.AsyncClient(transport=saved) as http:
        with pytest.raises(StationUnavailable):
            await CoopsClient(http)("9435380", START, END + timedelta(hours=2))
