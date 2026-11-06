"""Persist metadata and integrity checksum for uploaded documents.

Revision ID: a7d8c2e45f10
Revises: 9c4d2f6a1b30
Create Date: 2026-11-21
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "a7d8c2e45f10"
down_revision: Union[str, None] = "9c4d2f6a1b30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("documents") as batch:
        batch.add_column(sa.Column("document_date", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("provider_name", sa.String(length=200), nullable=True))
        batch.add_column(sa.Column("provider_type", sa.String(length=100), nullable=True))
        batch.add_column(sa.Column("is_confidential", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("checksum", sa.String(length=64), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("documents") as batch:
        batch.drop_column("checksum")
        batch.drop_column("is_confidential")
        batch.drop_column("provider_type")
        batch.drop_column("provider_name")
        batch.drop_column("document_date")
