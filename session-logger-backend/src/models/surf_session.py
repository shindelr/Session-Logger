import datetime as dt
from uuid import UUID

from sqlmodel import Field, SQLModel, false


class SurfSessionCreate(SQLModel):
    """User-entered fields, validated on construction."""

    location_id: int = Field(foreign_key="locations.id")
    date: dt.date
    time_in: dt.time
    time_out: dt.time
    rating: int | None = Field(default=None, ge=1, le=5)
    notes: str | None = Field(default=None, max_length=500)


class SurfSession(SurfSessionCreate, table=True):
    """Logged session with averaged conditions (ft, mph, degF, sec)."""

    __tablename__ = "sessions"  # pyright: ignore[reportAssignmentType]

    id: int | None = Field(default=None, primary_key=True)
    user_id: UUID | None = None  # later becomes a foreign key to auth.users with auth

    wave_height: float | None = None
    dominant_period: float | None = None
    wave_dir: int | None = None
    wave_dir_cardinal: str | None = None

    wind_speed: float | None = None
    gust_speed: float | None = None
    wind_dir: int | None = None
    wind_dir_cardinal: str | None = None

    air_temp: float | None = None
    water_temp: float | None = None

    tide_incoming: bool | None = None
    tide_max: float | None = None
    tide_min: float | None = None
    tide_median: float | None = None

    # True when a fetch failed, not when a station had no readings.
    needs_backfill: bool = Field(default=False, sa_column_kwargs={"server_default": false()})
