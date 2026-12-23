"""unique session reading per station and time

Revision ID: eaf1b5350875
Revises: b86cef77f641
Create Date: 2026-12-22 15:46:34.796404

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'eaf1b5350875'
down_revision: str | Sequence[str] | None = 'b86cef77f641'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """One reading per session, station and time."""
    op.create_unique_constraint(
        "session_readings_session_station_time_key", "session_readings", ["session_id", "station_id", "time"]
    )


def downgrade() -> None:
    """Drop the constraint."""
    op.drop_constraint("session_readings_session_station_time_key", "session_readings", type_="unique")
