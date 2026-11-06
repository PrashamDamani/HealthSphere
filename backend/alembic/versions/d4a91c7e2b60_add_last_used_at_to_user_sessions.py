"""Add optional last-used timestamp to tracked user sessions.

The UserSession ORM model maps ``last_used_at`` but the initial schema
migration did not create the column.  Keep it nullable so existing sessions
remain valid and are preserved.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4a91c7e2b60"
down_revision: Union[str, None] = "b6e3f29c1a74"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("user_sessions"):
        raise RuntimeError(
            "Cannot add user_sessions.last_used_at because the user_sessions "
            "table does not exist. Check the Alembic revision history."
        )

    existing_columns = {
        column["name"] for column in inspector.get_columns("user_sessions")
    }
    if "last_used_at" not in existing_columns:
        op.add_column(
            "user_sessions",
            sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table("user_sessions"):
        existing_columns = {
            column["name"] for column in inspector.get_columns("user_sessions")
        }
        if "last_used_at" in existing_columns:
            op.drop_column("user_sessions", "last_used_at")
