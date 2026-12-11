from sqlmodel import SQLModel


class SwellAndWind(SQLModel):
    """Read from the spot's swell and wind station."""

    wave_height: float | None = None
    dominant_period: float | None = None
    wave_dir: int | None = None
    wave_dir_cardinal: str | None = None

    wind_speed: float | None = None
    gust_speed: float | None = None
    wind_dir: int | None = None
    wind_dir_cardinal: str | None = None


class Temps(SQLModel):
    """Read from the spot's temperature station."""

    air_temp: float | None = None
    water_temp: float | None = None


class Tide(SQLModel):
    """Read from the spot's tide station."""

    tide_incoming: bool | None = None
    tide_max: float | None = None
    tide_min: float | None = None
    tide_median: float | None = None


class Conditions(SwellAndWind, Temps, Tide):
    """Averaged readings (ft, mph, degF, sec). Clients fill what their station reports."""
