"""Add the optional phone column to user accounts.

The ORM User model includes ``phone`` but the original schema migration did
not create it.  Keep the column nullable so existing accounts are preserved.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b6e3f29c1a74"
down_revision: Union[str, None] = "a7d8c2e45f10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("users"):
        raise RuntimeError(
            "Cannot add users.phone because the users table does not exist. "
            "Check the Alembic revision history before upgrading."
        )

    existing_columns = {column["name"] for column in inspector.get_columns("users")}
    if "phone" not in existing_columns:
        op.add_column("users", sa.Column("phone", sa.String(length=50), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table("users"):
        existing_columns = {column["name"] for column in inspector.get_columns("users")}
        if "phone" in existing_columns:
            op.drop_column("users", "phone")
