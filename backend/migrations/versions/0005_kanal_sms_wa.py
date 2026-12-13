"""Kanal SMS dan WhatsApp: tabel pelanggan, kanal kirim sms/wa.

Revision ID: 0005
Revises: 0004
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "subscribers",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("channel", sa.String(4), nullable=False),
        sa.Column("phone_enc", sa.LargeBinary(), nullable=False),
        sa.Column("phone_hash", sa.String(64), nullable=False),
        sa.Column("phone_tail", sa.String(4), nullable=False),
        sa.Column("topic", sa.String(16), nullable=False),
        sa.Column("source", sa.String(8), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("consent_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("channel", "phone_hash", "topic", name="uq_subscribers"),
        sa.CheckConstraint("channel in ('sms','wa')", name="ck_subscribers_channel"),
        sa.CheckConstraint("source in ('sms','wa','petugas')", name="ck_subscribers_source"),
    )
    op.create_index("ix_subscribers_topic_active", "subscribers", ["topic", "active"])
    op.drop_constraint("ck_deliv_channel", "alert_deliveries", type_="check")
    op.create_check_constraint("ck_deliv_channel", "alert_deliveries",
                               "channel in ('ntfy','sse','mesh','feed','sms','wa')")


def downgrade() -> None:
    op.execute("delete from alert_deliveries where channel in ('sms','wa')")
    op.drop_constraint("ck_deliv_channel", "alert_deliveries", type_="check")
    op.create_check_constraint("ck_deliv_channel", "alert_deliveries", "channel in ('ntfy','sse','mesh','feed')")
    op.drop_index("ix_subscribers_topic_active", table_name="subscribers")
    op.drop_table("subscribers")
