import datetime as dt
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlmodel import DateTime, Field, SQLModel, false

from models.auth_user import auth_users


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
    # The column object, not a string: auth_users lives in its own MetaData.
    user_id: UUID | None = Field(default=None, index=True, sa_column_args=[ForeignKey(auth_users.c.id, ondelete="SET NULL")])

    started_at: dt.datetime = Field(sa_type=DateTime(timezone=True))  # pyright: ignore[reportArgumentType]
    ended_at: dt.datetime = Field(sa_type=DateTime(timezone=True))  # pyright: ignore[reportArgumentType]

    # True when a fetch failed, not when a station had no readings.
    needs_backfill: bool = Field(default=False, sa_column_kwargs={"server_default": false()})
