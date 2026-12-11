import datetime as dt
from uuid import UUID

from models.conditions import Conditions
from sqlmodel import Field, SQLModel, false


class SurfSessionCreate(SQLModel):
    """User-entered fields, validated on construction."""

    location_id: int = Field(foreign_key="locations.id")
    date: dt.date
    time_in: dt.time
    time_out: dt.time
    rating: int | None = Field(default=None, ge=1, le=5)
    notes: str | None = Field(default=None, max_length=500)


class SurfSession(SurfSessionCreate, Conditions, table=True):
    """Logged session with its conditions."""

    __tablename__ = "sessions"  # pyright: ignore[reportAssignmentType]

    id: int | None = Field(default=None, primary_key=True)
    user_id: UUID | None = None  # later becomes a foreign key to auth.users with auth

    # True when a fetch failed, not when a station had no readings.
    needs_backfill: bool = Field(default=False, sa_column_kwargs={"server_default": false()})
