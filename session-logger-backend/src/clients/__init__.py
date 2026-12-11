"""Station data clients."""

from collections.abc import Awaitable, Callable
from datetime import datetime

from models import Reading

# Called with (station_id, start, end).
type Client = Callable[[str, datetime, datetime], Awaitable[list[Reading]]]


class StationUnavailable(Exception):
    """A station's data could not be fetched."""
