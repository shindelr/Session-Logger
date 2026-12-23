import datetime as dt

from sqlmodel import DateTime, Field, SQLModel, UniqueConstraint


class Reading(SQLModel):
    """One station's values at one time (m, m/s, degC, sec)."""

    time: dt.datetime = Field(sa_type=DateTime(timezone=True))  # pyright: ignore[reportArgumentType]

    wave_height: float | None = None
    dominant_period: float | None = None
    wave_dir: int | None = None

    wind_speed: float | None = None
    gust_speed: float | None = None
    wind_dir: int | None = None

    air_temp: float | None = None
    water_temp: float | None = None

    water_level: float | None = None


class SessionReading(Reading, table=True):
    """Reading taken during a session."""

    __tablename__ = "session_readings"  # pyright: ignore[reportAssignmentType]
    __table_args__ = (UniqueConstraint("session_id", "station_id", "time", name="session_readings_session_station_time_key"),)

    id: int | None = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="sessions.id", index=True)
    station_id: int = Field(foreign_key="stations.id")
