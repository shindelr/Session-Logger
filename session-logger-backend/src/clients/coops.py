"""NOAA CO-OPS water level client."""

from datetime import UTC, datetime, timedelta

import httpx

from clients import APIS, StationUnavailable
from models import Reading

API = APIS["coops"]
TIME_FORMAT = "%Y%m%d %H:%M"
# Ask one row past the end, since rows only land every few minutes.
PAD = timedelta(minutes=API["interval_minutes"])


class CoopsClient:
    """Fetches a tide station's water levels between two UTC times."""

    def __init__(self, http: httpx.AsyncClient) -> None:
        self.http = http

    async def __call__(self, station_id: str, start: datetime, end: datetime) -> list[Reading]:
        params = {
            **API["params"],
            "station": station_id,
            "begin_date": start.strftime(TIME_FORMAT),
            "end_date": (end + PAD).strftime(TIME_FORMAT),
        }
        try:
            response = await self.http.get(API["url"], params=params)
            response.raise_for_status()
            readings = [
                Reading.model_validate(
                    {
                        "time": datetime.strptime(row["t"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC),
                        **{f: row[c] for c, f in API["fields"].items() if row[c] != ""},
                    }
                )
                for row in response.json()["data"]
            ]
        except (httpx.HTTPError, ValueError, KeyError) as e:
            raise StationUnavailable(station_id) from e

        if not readings or readings[-1].time < end:
            raise StationUnavailable(f"{station_id}: no data after {readings[-1].time if readings else None}")
        return [reading for reading in readings if reading.time <= end]
