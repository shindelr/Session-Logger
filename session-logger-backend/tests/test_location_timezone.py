import pytest

from models import Location


@pytest.mark.parametrize(
    ("lat", "long", "expected"),
    [
        (44.674, -124.063, "America/Los_Angeles"),  # Agate Beach
        (21.665, -158.053, "Pacific/Honolulu"),  # Pipeline
        (40.582, -73.815, "America/New_York"),  # Rockaway
    ],
)
def test_timezone_comes_from_coordinates(lat: float, long: float, expected: str) -> None:
    """Each coast gets its own timezone."""
    from services.location_timezone import location_timezone

    spot = Location(
        spot_name="Spot",
        lat=lat,
        long=long,
        swell_and_wind_station_id=1,
        temp_station_id=1,
        tide_station_id=1,
    )

    assert location_timezone(spot).key == expected
