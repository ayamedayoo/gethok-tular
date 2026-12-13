"""modul evakuasi: zona kerja, dusun, idempotensi check-in, penanganan laporan mesh

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-13 02:40:00
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("hazard_zones", sa.Column("simulated", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.add_column("hazard_zones", sa.Column("radius_km", sa.Numeric(6, 2), nullable=True))
    op.add_column("hazard_zones", sa.Column("meta", postgresql.JSONB(astext_type=sa.Text()),
                                            server_default=sa.text("'{}'::jsonb"), nullable=False))
    op.create_index("ix_hazard_zones_volcano_status", "hazard_zones", ["volcano_code", "status"])

    op.add_column("households", sa.Column("desa", sa.Text(), nullable=True))
    op.add_column("households", sa.Column("dusun", sa.Text(), nullable=True))
    op.add_column("households", sa.Column("self_evacuated_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_households_region_dusun", "households", ["region_id", "dusun"])

    op.add_column("checkins", sa.Column("request_id", sa.Text(), nullable=True))
    op.add_column("checkins", sa.Column("searchable", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.add_column("checkins", sa.Column("head_name_enc", sa.LargeBinary(), nullable=True))
    op.create_unique_constraint("uq_checkins_request_id", "checkins", ["request_id"])
    op.create_index("ix_checkins_active", "checkins", ["shelter_id"], postgresql_where=sa.text("checked_out_at IS NULL"))

    op.add_column("mesh_reports", sa.Column("handled_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("mesh_reports", sa.Column("road_block_id", sa.UUID(), nullable=True))


def downgrade() -> None:
    op.drop_column("mesh_reports", "road_block_id")
    op.drop_column("mesh_reports", "handled_at")
    op.drop_index("ix_checkins_active", table_name="checkins")
    op.drop_constraint("uq_checkins_request_id", "checkins", type_="unique")
    op.drop_column("checkins", "head_name_enc")
    op.drop_column("checkins", "searchable")
    op.drop_column("checkins", "request_id")
    op.drop_index("ix_households_region_dusun", table_name="households")
    op.drop_column("households", "self_evacuated_at")
    op.drop_column("households", "dusun")
    op.drop_column("households", "desa")
    op.drop_index("ix_hazard_zones_volcano_status", table_name="hazard_zones")
    op.drop_column("hazard_zones", "meta")
    op.drop_column("hazard_zones", "radius_km")
    op.drop_column("hazard_zones", "simulated")
