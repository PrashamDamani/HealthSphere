"""Align wellness tables with API fields and allow multiple daily logs.

Revision ID: 9c4d2f6a1b30
Revises: add_doctor_availability_tables
Create Date: 2026-11-21
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "9c4d2f6a1b30"
down_revision: Union[str, None] = "add_doctor_availability_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("wellness_logs") as batch:
        batch.add_column(sa.Column("log_type", sa.String(length=30), nullable=False, server_default="custom"))
        batch.add_column(sa.Column("value_numeric", sa.Numeric(10, 3), nullable=True))
        batch.add_column(sa.Column("value_text", sa.Text(), nullable=True))
        batch.add_column(sa.Column("unit", sa.String(length=20), nullable=True))
        batch.add_column(sa.Column("sleep_quality", sa.String(length=20), nullable=True))
        batch.add_column(sa.Column("exercise_intensity", sa.String(length=20), nullable=True))
        batch.add_column(sa.Column("logged_at", sa.DateTime(timezone=True), nullable=True))
        batch.drop_constraint("uq_wellness_log_daily", type_="unique")
    # Preserve the previous single-row-per-day data model by exposing its populated
    # metric as the new typed entry. Legacy metric columns remain in place, so no
    # historical values are discarded when a row contained several values.
    op.execute("""
        UPDATE wellness_logs
        SET log_type = CASE
            WHEN mood IS NOT NULL THEN 'mood'
            WHEN sleep_hours IS NOT NULL THEN 'sleep'
            WHEN exercise_minutes IS NOT NULL THEN 'exercise'
            WHEN water_liters IS NOT NULL THEN 'water_intake'
            WHEN weight_kg IS NOT NULL THEN 'weight'
            WHEN stress_level IS NOT NULL THEN 'stress'
            WHEN diet_quality IS NOT NULL THEN 'nutrition'
            ELSE 'custom'
        END,
        value_numeric = CASE
            WHEN sleep_hours IS NOT NULL THEN sleep_hours
            WHEN exercise_minutes IS NOT NULL THEN exercise_minutes
            WHEN water_liters IS NOT NULL THEN water_liters
            WHEN weight_kg IS NOT NULL THEN weight_kg
            WHEN stress_level IS NOT NULL THEN stress_level
            WHEN diet_quality IS NOT NULL THEN diet_quality
            ELSE value_numeric
        END,
        value_text = CASE WHEN mood IS NOT NULL THEN mood ELSE value_text END,
        unit = CASE
            WHEN sleep_hours IS NOT NULL THEN 'hours'
            WHEN exercise_minutes IS NOT NULL THEN 'minutes'
            WHEN water_liters IS NOT NULL THEN 'L'
            WHEN weight_kg IS NOT NULL THEN 'kg'
            WHEN stress_level IS NOT NULL THEN 'level'
            WHEN diet_quality IS NOT NULL THEN 'score'
            ELSE unit
        END,
        logged_at = COALESCE(logged_at, created_at)
    """)
    with op.batch_alter_table("wellness_logs") as batch:
        batch.alter_column("logged_at", existing_type=sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())

    with op.batch_alter_table("vaccinations") as batch:
        batch.add_column(sa.Column("status", sa.String(length=20), nullable=False, server_default="due"))
    op.execute("UPDATE vaccinations SET status = CASE WHEN is_due THEN 'due' WHEN administered_date IS NOT NULL THEN 'up_to_date' ELSE 'unknown' END")

    with op.batch_alter_table("preventive_screenings") as batch:
        batch.add_column(sa.Column("status", sa.String(length=30), nullable=False, server_default="due"))
    op.execute("UPDATE preventive_screenings SET status = CASE WHEN is_due THEN 'due' WHEN last_performed_date IS NOT NULL THEN 'completed' ELSE 'due' END")


def downgrade() -> None:
    with op.batch_alter_table("preventive_screenings") as batch:
        batch.drop_column("status")
    with op.batch_alter_table("vaccinations") as batch:
        batch.drop_column("status")
    with op.batch_alter_table("wellness_logs") as batch:
        batch.drop_column("logged_at")
        batch.drop_column("exercise_intensity")
        batch.drop_column("sleep_quality")
        batch.drop_column("unit")
        batch.drop_column("value_text")
        batch.drop_column("value_numeric")
        batch.drop_column("log_type")
        batch.create_unique_constraint("uq_wellness_log_daily", ["family_member_id", "log_date"])
