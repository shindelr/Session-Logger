"""split swell and wind station roles

Revision ID: ee0927292b83
Revises: eaf1b5350875
Create Date: 2026-12-29 17:03:18.065485

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'ee0927292b83'
down_revision: str | Sequence[str] | None = 'eaf1b5350875'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

locations = sa.table("locations", sa.column("swell_station_id"), sa.column("wind_station_id"))


def rename_station_column(old: str, new: str) -> None:
    """Rename a locations station column and its foreign key."""
    op.drop_constraint(f"locations_{old}_fkey", "locations", type_="foreignkey")
    op.alter_column("locations", old, new_column_name=new)
    op.create_foreign_key(f"locations_{new}_fkey", "locations", "stations", [new], ["id"])


def upgrade() -> None:
    """Swell and wind get their own stations; wind starts on the swell buoy."""
    rename_station_column("swell_and_wind_station_id", "swell_station_id")
    op.add_column("locations", sa.Column("wind_station_id", sa.Integer(), nullable=True))
    op.execute(locations.update().values(wind_station_id=locations.c.swell_station_id))
    op.alter_column("locations", "wind_station_id", nullable=False)
    op.create_foreign_key("locations_wind_station_id_fkey", "locations", "stations", ["wind_station_id"], ["id"])


def downgrade() -> None:
    """Back to one swell and wind station."""
    op.drop_column("locations", "wind_station_id")
    rename_station_column("swell_station_id", "swell_and_wind_station_id")
