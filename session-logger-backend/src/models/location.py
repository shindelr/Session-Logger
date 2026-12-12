from sqlmodel import Field, SQLModel


class Location(SQLModel, table=True):
    """Surf spot and its data sources."""

    __tablename__ = "locations"  # pyright: ignore[reportAssignmentType]

    id: int | None = Field(default=None, primary_key=True)
    spot_name: str = Field(unique=True)
    lat: float | None = None
    long: float | None = None
    swell_and_wind_station_id: int = Field(foreign_key="stations.id")
    temp_station_id: int = Field(foreign_key="stations.id")
    tide_station_id: int = Field(foreign_key="stations.id")


class LocationRead(SQLModel):
    """Spot as listed in the form's dropdown."""

    id: int
    spot_name: str
