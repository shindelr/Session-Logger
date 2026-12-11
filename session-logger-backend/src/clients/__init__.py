"""Station data clients."""

from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Any

# (station_id, start, end) -> averaged readings, keyed by SurfSession field name.
type Client = Callable[[str, datetime, datetime], Awaitable[dict[str, Any]]]


class StationUnavailable(Exception):
    """A station's data could not be fetched."""
