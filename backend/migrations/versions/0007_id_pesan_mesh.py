"""Simpan identitas pesan untuk menolak laporan berulang.

Revision ID: 0007
Revises: 0006
"""
import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("mesh_reports", sa.Column("message_id", sa.String(64), nullable=True))
    op.create_unique_constraint("uq_mesh_reports_node_message", "mesh_reports", ["node_id", "message_id"])


def downgrade() -> None:
    op.drop_constraint("uq_mesh_reports_node_message", "mesh_reports", type_="unique")
    op.drop_column("mesh_reports", "message_id")
