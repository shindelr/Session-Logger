from sqlmodel import Field, SQLModel

# Each spot has one station per role; roles may share a station.
STATION_ROLES = ("temp", "swell", "wind", "tide")
STATION_COLUMNS = {role: f"{role}_station_id" for role in STATION_ROLES}


class Location(SQLModel, table=True):
    """Surf spot and its data sources."""

    __tablename__ = "locations"  # pyright: ignore[reportAssignmentType]

    id: int | None = Field(default=None, primary_key=True)
    spot_name: str = Field(unique=True)
    lat: float | None = None
    long: float | None = None
    temp_station_id: int = Field(foreign_key="stations.id")
    swell_station_id: int = Field(foreign_key="stations.id")
    wind_station_id: int = Field(foreign_key="stations.id")
    tide_station_id: int = Field(foreign_key="stations.id")

    @property
    def station_ids(self) -> set[int]:
        """Distinct stations across every role."""
        return {getattr(self, column) for column in STATION_COLUMNS.values()}


class LocationRead(SQLModel):
    """Spot as listed in the form's dropdown."""

    id: int
    spot_name: str
