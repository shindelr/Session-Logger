"""enable rls on all tables

Revision ID: 361695a54800
Revises: 48dec155f26d
Create Date: 2026-12-14 08:31:08.899313

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '361695a54800'
down_revision: str | Sequence[str] | None = '48dec155f26d'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# RLS with no policies denies Supabase's Data API roles. FastAPI owns the tables, so it bypasses RLS.
# SQLAlchemy has no RLS construct, hence op.execute.
TABLES = ("alembic_version", "locations", "stations", "sessions", "session_readings")


def upgrade() -> None:
    """Enable RLS."""
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    """Disable RLS."""
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
