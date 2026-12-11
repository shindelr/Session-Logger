"""Station data clients."""

from collections.abc import Awaitable, Callable
from datetime import datetime

from models import Conditions

# Called with (station_id, start, end).
type Client = Callable[[str, datetime, datetime], Awaitable[Conditions]]


class StationUnavailable(Exception):
    """A station's data could not be fetched."""
