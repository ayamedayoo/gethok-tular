"""Jalan putus (PRD F07/F14). Hanya yang `disetujui` yang dipakai rute (buffer 50 m).

Sumber: operator (gambar garis di peta) atau laporan node mesh kode 3 (titik -> segmen pendek ±40 m,
status `perlu_verifikasi` sampai operator menyetujui).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import LineString, box, shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.envelope import iso
from app.core.models import RoadBlock
from app.evac import geo

BUFFER_M = 50.0
SERVICE_BOUNDS = box(95, -11, 141, 6)


def block_dict(b: RoadBlock) -> dict:
    return {"id": str(b.id), "source": b.source, "status": b.status, "note": b.note,
            "geometry": geo.geojson(to_shape(b.geom)) if b.geom is not None else None,
            "created_at": iso(b.created_at)}


def segment_at(lat: float, lng: float, half_m: float = 40.0) -> LineString:
    a = geo.offset(lat, lng, half_m / 1000.0, 270.0)
    b = geo.offset(lat, lng, half_m / 1000.0, 90.0)
    return LineString([a, b])


def create(db: Session, geometry: dict | None, lat: float | None, lng: float | None, note: str | None,
           source: str = "operator", *, simulation_run: str = "") -> RoadBlock:
    if geometry:
        g = shape(geometry)
        if g.geom_type != "LineString" or not g.is_valid or len(g.coords) > 500:
            raise ValueError("geometri jalan putus harus LineString sah (maks. 500 titik)")
    elif lat is not None and lng is not None:
        if not (95 <= lng <= 141 and -11 <= lat <= 6):
            raise ValueError("titik jalan putus di luar Indonesia")
        g = segment_at(lat, lng).intersection(SERVICE_BOUNDS)
        if g.geom_type != "LineString" or g.is_empty:
            raise ValueError("titik jalan putus tidak membentuk segmen di area layanan")
    else:
        raise ValueError("isi geometri garis atau titik lat/lng")
    minx, miny, maxx, maxy = g.bounds
    if not (95 <= minx and maxx <= 141 and -11 <= miny and maxy <= 6) or (maxx - minx) > 0.2 or (maxy - miny) > 0.2:
        raise ValueError("geometri di luar Indonesia atau terlalu panjang")
    b = RoadBlock(geom=from_shape(g, srid=4326), source=source,
                  status="disetujui" if source == "operator" else "perlu_verifikasi", note=(note or "")[:300],
                  simulation_run=simulation_run)
    db.add(b)
    db.flush()
    return b


def set_status(db: Session, block_id: uuid.UUID, status: str, user_id: uuid.UUID,
               *, simulation_run: str = "") -> RoadBlock | None:
    b = db.get(RoadBlock, block_id)
    if not b or b.simulation_run != simulation_run:
        return None
    b.status = status
    if status == "disetujui":
        b.approved_by = user_id
    db.flush()
    return b


def list_blocks(db: Session, status: str | None = None, *, simulation_run: str = "") -> list[RoadBlock]:
    q = select(RoadBlock).where(RoadBlock.simulation_run == simulation_run)
    if status:
        q = q.where(RoadBlock.status == status)
    return list(db.scalars(q.order_by(RoadBlock.created_at.desc()).limit(500)).all())


def approved_union(db: Session, *, simulation_run: str = "") -> BaseGeometry | None:
    blocks = list_blocks(db, "disetujui", simulation_run=simulation_run)
    lines = [to_shape(b.geom) for b in blocks if b.geom is not None]
    if not lines:
        return None
    return unary_union([geo.buffer_m(ln, BUFFER_M) for ln in lines])


def now() -> datetime:
    return datetime.now(timezone.utc)
