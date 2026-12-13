"""Model data (PRD Bagian 10). Geometri SRID 4326. Migrasi: backend/migrations."""
from __future__ import annotations

import uuid
from datetime import date, datetime

from geoalchemy2 import Geometry
from sqlalchemy import (
    ARRAY,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    PrimaryKeyConstraint,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

TS = DateTime(timezone=True)


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


# ---------- Fondasi ----------
class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(16))
    region_scope: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    __table_args__ = (CheckConstraint("role in ('admin','bpbd','desa','posko','pengamat')", name="ck_users_role"),)


class Region(Base):
    __tablename__ = "regions"
    id: Mapped[str] = mapped_column(Text, primary_key=True)
    level: Mapped[str] = mapped_column(String(16))
    parent_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    name: Mapped[str] = mapped_column(Text)
    ref_point = mapped_column(Geometry("POINT", srid=4326), nullable=True)
    hazard: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # cache my-location di titik referensi
    fetched_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    __table_args__ = (CheckConstraint("level in ('province','city','district')", name="ck_regions_level"),)


class MagmaCache(Base):
    __tablename__ = "magma_cache"
    endpoint: Mapped[str] = mapped_column(Text)
    cache_key: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict | list | None] = mapped_column(JSONB)
    payload_hash: Mapped[str] = mapped_column(Text)
    fetched_at: Mapped[datetime] = mapped_column(TS)
    source_updated_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    __table_args__ = (PrimaryKeyConstraint("endpoint", "cache_key"),)


class MagmaToken(Base):
    __tablename__ = "magma_token"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    token_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    logged_in_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    days_remaining: Mapped[int | None] = mapped_column(Integer, nullable=True)


class QuotaUsage(Base):
    __tablename__ = "quota_usage"
    day: Mapped[date] = mapped_column(Date)
    endpoint: Mapped[str] = mapped_column(Text)
    count: Mapped[int] = mapped_column(Integer, default=0)
    __table_args__ = (PrimaryKeyConstraint("day", "endpoint"),)


class HazardPoint(Base):
    __tablename__ = "hazard_points"
    lat_r = mapped_column(Numeric(6, 3))
    lng_r = mapped_column(Numeric(6, 3))
    payload: Mapped[dict | None] = mapped_column(JSONB)
    fetched_at: Mapped[datetime] = mapped_column(TS)
    __table_args__ = (PrimaryKeyConstraint("lat_r", "lng_r"),)


class AppState(Base):
    __tablename__ = "app_state"
    key: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[dict] = mapped_column(JSONB)
    updated_at: Mapped[datetime] = mapped_column(TS, server_default=func.now(), onupdate=func.now())


# ---------- Kabar ----------
class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    source_type: Mapped[str] = mapped_column(String(8))
    source_id: Mapped[str] = mapped_column(Text)
    volcano_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    title: Mapped[str] = mapped_column(Text)
    text_verbatim: Mapped[str] = mapped_column(Text)
    source_issued_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    detected_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    simulated: Mapped[bool] = mapped_column(Boolean, default=False)
    meta: Mapped[dict] = mapped_column(JSONB, default=dict)
    signature: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    __table_args__ = (
        UniqueConstraint("source_type", "source_id", "simulated", name="uq_alerts_source"),
        CheckConstraint("source_type in ('VAR','VEN','VONA','EQ','GM','LAPSUS')", name="ck_alerts_type"),
    )

    @property
    def short_code(self) -> str:
        return self.id.hex[:8].upper()


class AlertTarget(Base):
    __tablename__ = "alert_targets"
    alert_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("alerts.id", ondelete="CASCADE"))
    region_id: Mapped[str] = mapped_column(Text, ForeignKey("regions.id"))
    reason: Mapped[str] = mapped_column(Text)
    __table_args__ = (PrimaryKeyConstraint("alert_id", "region_id"),)


class AlertDelivery(Base):
    __tablename__ = "alert_deliveries"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    alert_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("alerts.id", ondelete="CASCADE"))
    channel: Mapped[str] = mapped_column(String(8))
    target: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    sent_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    ack_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    __table_args__ = (CheckConstraint("channel in ('ntfy','sse','mesh','feed','sms','wa')", name="ck_deliv_channel"),)


class Subscriber(Base):
    """Pelanggan SMS/WhatsApp. Nomor terenkripsi; pencarian lewat HMAC, bukan nomor asli."""
    __tablename__ = "subscribers"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    channel: Mapped[str] = mapped_column(String(4))
    phone_enc: Mapped[bytes] = mapped_column(LargeBinary)
    phone_hash: Mapped[str] = mapped_column(String(64))
    phone_tail: Mapped[str] = mapped_column(String(4))
    topic: Mapped[str] = mapped_column(String(16))          # id kecamatan (7 digit) atau G:<kode gunung>
    source: Mapped[str] = mapped_column(String(8))          # sms | wa | petugas
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    consent_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    last_sent_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    __table_args__ = (
        UniqueConstraint("channel", "phone_hash", "topic", name="uq_subscribers"),
        CheckConstraint("channel in ('sms','wa')", name="ck_subscribers_channel"),
        CheckConstraint("source in ('sms','wa','petugas')", name="ck_subscribers_source"),
        Index("ix_subscribers_topic_active", "topic", "active"),
    )


class TransparencyLog(Base):
    __tablename__ = "transparency_log"
    seq: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    alert_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("alerts.id"))
    canonical_json: Mapped[str] = mapped_column(Text)
    prev_hash: Mapped[str] = mapped_column(Text)
    hash: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())


# ---------- Zona dan evakuasi (modul evac milik Faris; tabel disiapkan di migrasi awal) ----------
class HazardZone(Base):
    __tablename__ = "hazard_zones"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    volcano_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    kind: Mapped[str] = mapped_column(String(16))
    official_props: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    geom = mapped_column(Geometry("MULTIPOLYGON", srid=4326))
    source_alert_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    source_sentence: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="draf")
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    approved_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    # 0002: zona kerja dari alert simulasi hanya tampil saat Mode Simulasi aktif
    simulated: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    radius_km: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    meta: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    __table_args__ = (
        CheckConstraint("kind in ('official_rek','radius','sector','manual')", name="ck_zone_kind"),
        CheckConstraint("status in ('draf','disetujui','ditolak','kedaluwarsa')", name="ck_zone_status"),
        Index("ix_hazard_zones_volcano_status", "volcano_code", "status"),
    )


class RoadBlock(Base):
    __tablename__ = "road_blocks"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    geom = mapped_column(Geometry("LINESTRING", srid=4326))
    source: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(20), default="perlu_verifikasi")
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    simulation_run: Mapped[str] = mapped_column(String(64), default="", server_default="")


class Shelter(Base):
    __tablename__ = "shelters"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(Text)
    region_id: Mapped[str] = mapped_column(Text, ForeignKey("regions.id"))
    geom = mapped_column(Geometry("POINT", srid=4326))
    capacity: Mapped[int] = mapped_column(Integer)
    facilities: Mapped[dict] = mapped_column(JSONB, default=dict)
    is_assembly_point: Mapped[bool] = mapped_column(Boolean, default=False)


class Household(Base):
    __tablename__ = "households"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    qr_code: Mapped[str] = mapped_column(Text, unique=True)
    head_name_enc: Mapped[bytes] = mapped_column(LargeBinary)
    region_id: Mapped[str] = mapped_column(Text, ForeignKey("regions.id"))
    geom = mapped_column(Geometry("POINT", srid=4326), nullable=True)
    members: Mapped[int] = mapped_column(Integer)
    searchable: Mapped[bool] = mapped_column(Boolean, default=False)
    # 0002: dusun sintetis untuk Absen Evakuasi (F27) dan tanda mengungsi mandiri
    desa: Mapped[str | None] = mapped_column(Text, nullable=True)
    dusun: Mapped[str | None] = mapped_column(Text, nullable=True)
    self_evacuated_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    __table_args__ = (Index("ix_households_region_dusun", "region_id", "dusun"),)


class VulnerablePerson(Base):
    __tablename__ = "vulnerable_persons"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    household_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("households.id"))
    name_enc: Mapped[bytes] = mapped_column(LargeBinary)
    category: Mapped[str] = mapped_column(String(16))
    priority: Mapped[int] = mapped_column(Integer)
    needs_wheelchair: Mapped[bool] = mapped_column(Boolean, default=False)
    picked_up_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)


class Checkin(Base):
    __tablename__ = "checkins"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    household_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("households.id"),
                                                           nullable=True)
    shelter_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("shelters.id"))
    people: Mapped[int] = mapped_column(Integer)
    composition: Mapped[dict] = mapped_column(JSONB, default=dict)
    checked_in_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    checked_out_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    by_user: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    # 0002: idempotensi antrean offline posko, persetujuan Cari Keluarga (F19), check-in manual tanpa KK
    request_id: Mapped[str | None] = mapped_column(Text, nullable=True, unique=True)
    searchable: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    head_name_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    simulation_run: Mapped[str] = mapped_column(String(64), default="", server_default="")
    __table_args__ = (Index("ix_checkins_active", "shelter_id", postgresql_where=text("checked_out_at IS NULL")),)


class EvacEpisode(Base):
    __tablename__ = "evac_episodes"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    volcano_code: Mapped[str] = mapped_column(String(8))
    previous_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("evac_episodes.id"), nullable=True)
    simulation_run: Mapped[str] = mapped_column(String(64), default="", server_default="")
    fingerprint: Mapped[str] = mapped_column(String(64))
    geom = mapped_column(Geometry("MULTIPOLYGON", srid=4326))
    label: Mapped[str] = mapped_column(Text)
    recommendation_text: Mapped[str] = mapped_column(Text)
    source_issued_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    started_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    meta: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    __table_args__ = (Index("ix_evac_episodes_volcano_run", "volcano_code", "simulation_run", "started_at"),)


class EvacSelfEvacuation(Base):
    __tablename__ = "evac_self_evacuations"
    household_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("households.id"), primary_key=True)
    simulation_run: Mapped[str] = mapped_column(String(64), primary_key=True, default="", server_default="")
    at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    by_user: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))


class EvacPickup(Base):
    __tablename__ = "evac_pickups"
    person_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vulnerable_persons.id"), primary_key=True)
    simulation_run: Mapped[str] = mapped_column(String(64), primary_key=True, default="", server_default="")
    at: Mapped[datetime] = mapped_column(TS, server_default=func.now())


class Vehicle(Base):
    __tablename__ = "vehicles"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(Text)
    region_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    geom = mapped_column(Geometry("POINT", srid=4326), nullable=True)
    seats: Mapped[int] = mapped_column(Integer)
    wheelchair: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(Text, default="siap")


class PickupPlan(Base):
    __tablename__ = "pickup_plans"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    solver_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    plan: Mapped[dict] = mapped_column(JSONB, default=dict)


# ---------- Mesh ----------
class MeshNode(Base):
    __tablename__ = "mesh_nodes"
    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    region_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    geom = mapped_column(Geometry("POINT", srid=4326), nullable=True)
    last_seen: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    battery: Mapped[int | None] = mapped_column(Integer, nullable=True)


class MeshReport(Base):
    __tablename__ = "mesh_reports"
    __table_args__ = (UniqueConstraint("node_id", "message_id", name="uq_mesh_reports_node_message"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    node_id: Mapped[str] = mapped_column(Text, ForeignKey("mesh_nodes.id"))
    message_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    code: Mapped[int] = mapped_column(Integer)
    people: Mapped[int | None] = mapped_column(Integer, nullable=True)
    geom = mapped_column(Geometry("POINT", srid=4326), nullable=True)
    raw: Mapped[str] = mapped_column(Text)
    received_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    handled_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    # 0002
    handled_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    road_block_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    simulation_run: Mapped[str] = mapped_column(String(64), default="", server_default="")


# ---------- Simulasi ----------
class SimEvent(Base):
    __tablename__ = "sim_events"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    scenario: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict] = mapped_column(JSONB)
    inject_at: Mapped[datetime] = mapped_column(TS)
    injected: Mapped[bool] = mapped_column(Boolean, default=False)


# ---------- Pemulihan ----------
class DamageReport(Base):
    __tablename__ = "damage_reports"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    geom = mapped_column(Geometry("POINT", srid=4326))
    photo_path: Mapped[str] = mapped_column(Text)
    suggested_category: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_category: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    # 0004 (F24): skor saran OpenCLIP, cakupan wilayah, pelapor, waktu verifikasi, isolasi latihan
    scores: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    region_id: Mapped[str | None] = mapped_column(Text, ForeignKey("regions.id"), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reported_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(TS, nullable=True)
    simulation_run: Mapped[str] = mapped_column(String(64), default="", server_default="")
    __table_args__ = (
        CheckConstraint("suggested_category is null or suggested_category in ('ringan','sedang','berat')",
                        name="ck_damage_suggested"),
        CheckConstraint("verified_category is null or verified_category in ('ringan','sedang','berat')",
                        name="ck_damage_verified"),
        Index("ix_damage_reports_run_created", "simulation_run", "created_at"),
    )


# ---------- F23 Mata Kedua ----------
class VisualFrame(Base):
    __tablename__ = "visual_frames"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    camera_id: Mapped[str] = mapped_column(Text)
    frame_url: Mapped[str] = mapped_column(Text)
    path: Mapped[str] = mapped_column(Text)
    captured_at: Mapped[datetime] = mapped_column(TS)
    change_score: Mapped[float | None] = mapped_column(Numeric(6, 4), nullable=True)
    changed: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__ = (UniqueConstraint("camera_id", "frame_url", name="uq_visual_frame"),)
