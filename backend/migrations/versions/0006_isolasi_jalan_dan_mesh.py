"""Pisahkan tutup jalan dan laporan mesh antar sesi latihan.

Revision ID: 0006
Revises: 0005
"""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("road_blocks", "mesh_reports"):
        op.add_column(table, sa.Column("simulation_run", sa.String(64), nullable=False, server_default=""))


def downgrade() -> None:
    for table in ("mesh_reports", "road_blocks"):
        op.drop_column(table, "simulation_run")
