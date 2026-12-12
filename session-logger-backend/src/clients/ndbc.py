"""NDBC realtime2 buoy client."""

import json
from datetime import UTC, datetime
from pathlib import Path

import httpx

from clients import StationUnavailable
from models import Reading

API = json.loads(Path(__file__).with_name("apis.json").read_text())["ndbc"]


class NdbcClient:
    """Fetches a buoy's readings between two UTC times."""

    def __init__(self, http: httpx.AsyncClient) -> None:
        self.http = http

    async def __call__(self, station_id: str, start: datetime, end: datetime) -> list[Reading]:
        try:
            response = await self.http.get(API["url"].format(station_id))
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise StationUnavailable(station_id) from e

        header, _units, *rows = response.text.splitlines()
        names = header.lstrip("#").split()
        readings: list[Reading] = []
        newest: datetime | None = None
        for row in rows:
            values = dict(zip(names, row.split()))
            year, month, day, hour, minute = (int(values[k]) for k in ("YY", "MM", "DD", "hh", "mm"))
            time = datetime(year, month, day, hour, minute, tzinfo=UTC)
            newest = newest or time
            if start <= time <= end:
                fields = {f: values[c] for c, f in API["fields"].items() if values[c] != "MM"}
                readings.append(Reading.model_validate({"time": time, **fields}))

        if newest is None or newest < end:
            raise StationUnavailable(f"{station_id}: no data after {newest}")
        return readings[::-1]
