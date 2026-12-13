"""Laporan kerusakan (F24): skor saran, wilayah, pelapor, verifikasi, isolasi latihan.

Revision ID: 0004
Revises: 0003
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("damage_reports", sa.Column("scores", pg.JSONB(), nullable=True))
    op.add_column("damage_reports", sa.Column("region_id", sa.Text(), sa.ForeignKey("regions.id"), nullable=True))
    op.add_column("damage_reports", sa.Column("note", sa.Text(), nullable=True))
    op.add_column("damage_reports", sa.Column("reported_by", pg.UUID(as_uuid=True), nullable=True))
    op.add_column("damage_reports", sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("damage_reports", sa.Column("simulation_run", sa.String(64), nullable=False, server_default=""))
    op.create_check_constraint("ck_damage_suggested", "damage_reports",
                               "suggested_category is null or suggested_category in ('ringan','sedang','berat')")
    op.create_check_constraint("ck_damage_verified", "damage_reports",
                               "verified_category is null or verified_category in ('ringan','sedang','berat')")
    op.create_index("ix_damage_reports_run_created", "damage_reports", ["simulation_run", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_damage_reports_run_created", table_name="damage_reports")
    op.drop_constraint("ck_damage_verified", "damage_reports", type_="check")
    op.drop_constraint("ck_damage_suggested", "damage_reports", type_="check")
    for col in ("simulation_run", "verified_at", "reported_by", "note", "region_id", "scores"):
        op.drop_column("damage_reports", col)
