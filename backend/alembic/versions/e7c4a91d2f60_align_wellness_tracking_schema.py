"""Align wellness tables with ORM reminder and soft-delete fields.

Revision ID: e7c4a91d2f60
Revises: d4a91c7e2b60
Create Date: 2026-11-30

The ORM includes reminder_sent on vaccinations and preventive screenings,
and VitalSignsLog inherits SoftDeleteMixin. The original schema migrations
omitted these columns. Add them without dropping or rewriting existing rows.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "e7c4a91d2f60"
down_revision: Union[str, None] = "d4a91c7e2b60"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns(table_name: str) -> set[str]:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table(table_name):
        raise RuntimeError(
            f"Cannot align {table_name}: table is missing. Check the Alembic revision history."
        )
    return {column["name"] for column in inspector.get_columns(table_name)}


def upgrade() -> None:
    # Notification flags are nullable during backfill, then made non-null.
    for table_name in ("vaccinations", "preventive_screenings"):
        if "reminder_sent" not in _columns(table_name):
            op.add_column(
                table_name,
                sa.Column("reminder_sent", sa.Boolean(), nullable=True),
            )
            op.execute(
                sa.text(f"UPDATE {table_name} SET reminder_sent = FALSE WHERE reminder_sent IS NULL")
            )
            op.alter_column(
                table_name,
                "reminder_sent",
                existing_type=sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )

    vital_columns = _columns("vital_signs_logs")
    if "deleted_at" not in vital_columns:
        op.add_column(
            "vital_signs_logs",
            sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        )
    if "is_deleted" not in vital_columns:
        op.add_column(
            "vital_signs_logs",
            sa.Column("is_deleted", sa.Boolean(), nullable=True),
        )
        op.execute(
            sa.text("UPDATE vital_signs_logs SET is_deleted = FALSE WHERE is_deleted IS NULL")
        )
        op.alter_column(
            "vital_signs_logs",
            "is_deleted",
            existing_type=sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        )

    indexes = {item["name"] for item in sa.inspect(op.get_bind()).get_indexes("vital_signs_logs")}
    if "ix_vital_signs_logs_is_deleted" not in indexes:
        op.create_index(
            "ix_vital_signs_logs_is_deleted",
            "vital_signs_logs",
            ["is_deleted"],
            unique=False,
        )


def downgrade() -> None:
    indexes = {item["name"] for item in sa.inspect(op.get_bind()).get_indexes("vital_signs_logs")}
    if "ix_vital_signs_logs_is_deleted" in indexes:
        op.drop_index("ix_vital_signs_logs_is_deleted", table_name="vital_signs_logs")

    for table_name in ("vital_signs_logs",):
        columns = _columns(table_name)
        if "is_deleted" in columns:
            op.drop_column(table_name, "is_deleted")
        if "deleted_at" in columns:
            op.drop_column(table_name, "deleted_at")

    for table_name in ("preventive_screenings", "vaccinations"):
        if "reminder_sent" in _columns(table_name):
            op.drop_column(table_name, "reminder_sent")
