"""link sessions to auth users

Revision ID: b86cef77f641
Revises: 361695a54800
Create Date: 2026-12-14

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'b86cef77f641'
down_revision: str | Sequence[str] | None = '361695a54800'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Link sessions.user_id to auth.users, cleared when the user is deleted."""
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_foreign_key(
        "sessions_user_id_fkey", "sessions", "users", ["user_id"], ["id"], referent_schema="auth", ondelete="SET NULL"
    )


def downgrade() -> None:
    """Drop the link."""
    op.drop_constraint("sessions_user_id_fkey", "sessions", type_="foreignkey")
    op.drop_index("ix_sessions_user_id", "sessions")
