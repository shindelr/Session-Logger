import datetime as dt
from uuid import UUID

from sqlmodel import DateTime, Field, SQLModel, false


class SurfSessionBase(SQLModel):
    """Fields shared by the form and the table."""

    location_id: int = Field(foreign_key="locations.id")
    rating: int | None = Field(default=None, ge=1, le=5)
    notes: str | None = Field(default=None, max_length=500)


class SurfSessionCreate(SurfSessionBase):
    """User-entered fields, validated on construction. Times are local to the spot."""

    date: dt.date
    time_in: dt.time
    time_out: dt.time


class SurfSession(SurfSessionBase, table=True):
    """Logged session. Its conditions are in session_readings."""

    __tablename__ = "sessions"  # pyright: ignore[reportAssignmentType]

    id: int | None = Field(default=None, primary_key=True)
    user_id: UUID | None = None  # later becomes a foreign key to auth.users with auth

    started_at: dt.datetime = Field(sa_type=DateTime(timezone=True))  # pyright: ignore[reportArgumentType]
    ended_at: dt.datetime = Field(sa_type=DateTime(timezone=True))  # pyright: ignore[reportArgumentType]

    # True when a fetch failed, not when a station had no readings.
    needs_backfill: bool = Field(default=False, sa_column_kwargs={"server_default": false()})
