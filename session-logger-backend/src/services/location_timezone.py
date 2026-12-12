"""Find a spot's timezone."""

from zoneinfo import ZoneInfo

from timezonefinder import TimezoneFinder

from models import Location

finder = TimezoneFinder()


def location_timezone(location: Location) -> ZoneInfo:
    """Timezone at the spot's coordinates."""
    if location.lat is None or location.long is None:
        raise ValueError(f"{location.spot_name} has no coordinates")
    name = finder.timezone_at(lat=location.lat, lng=location.long)
    if name is None:
        raise ValueError(f"No timezone found for {location.spot_name}")
    return ZoneInfo(name)
