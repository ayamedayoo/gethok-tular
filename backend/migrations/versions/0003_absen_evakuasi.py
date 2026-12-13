"""Episode absen, laporan mandiri dan pemisahan catatan latihan.

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry
from sqlalchemy.dialects import postgresql as pg

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("checkins", sa.Column("simulation_run", sa.String(64), nullable=False, server_default=""))
    op.create_table(
        "evac_episodes",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("volcano_code", sa.String(8), nullable=False),
        sa.Column("previous_id", pg.UUID(as_uuid=True), sa.ForeignKey("evac_episodes.id")),
        sa.Column("simulation_run", sa.String(64), nullable=False, server_default=""),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("geom", Geometry("MULTIPOLYGON", srid=4326), nullable=True),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("recommendation_text", sa.Text(), nullable=False),
        sa.Column("source_issued_at", sa.DateTime(timezone=True)),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("meta", pg.JSONB(), nullable=False, server_default="{}"),
    )
    op.create_index("ix_evac_episodes_volcano_run", "evac_episodes", ["volcano_code", "simulation_run", "started_at"])
    op.create_table(
        "evac_self_evacuations",
        sa.Column("household_id", pg.UUID(as_uuid=True), sa.ForeignKey("households.id"), primary_key=True),
        sa.Column("simulation_run", sa.String(64), primary_key=True, server_default=""),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("by_user", pg.UUID(as_uuid=True), nullable=False),
    )
    op.create_table(
        "evac_pickups",
        sa.Column("person_id", pg.UUID(as_uuid=True), sa.ForeignKey("vulnerable_persons.id"), primary_key=True),
        sa.Column("simulation_run", sa.String(64), primary_key=True, server_default=""),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("evac_pickups")
    op.drop_table("evac_self_evacuations")
    op.drop_table("evac_episodes")
    op.drop_column("checkins", "simulation_run")
