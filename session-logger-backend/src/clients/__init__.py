"""Station data clients."""

import json
from collections.abc import Awaitable, Callable
from datetime import datetime
from pathlib import Path

from models import Reading

# URLs, params and field names per API, keyed by Station.api.
APIS = json.loads(Path(__file__).with_name("apis.json").read_text())

# Called with (station_id, start, end).
type Client = Callable[[str, datetime, datetime], Awaitable[list[Reading]]]


class StationUnavailable(Exception):
    """A station's data could not be fetched."""
