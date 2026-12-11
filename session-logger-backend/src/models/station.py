from typing import Literal

from sqlmodel import Field, SQLModel, String


class Station(SQLModel, table=True):
    """NDBC or NOAA station."""

    __tablename__ = "stations"  # pyright: ignore[reportAssignmentType]

    id: int | None = Field(default=None, primary_key=True)
    station_id: str = Field(unique=True)
    organization: str  # station owner
    api: Literal["ndbc", "coops"] = Field(sa_type=String)  # which client fetches its data
    lat: float
    long: float
