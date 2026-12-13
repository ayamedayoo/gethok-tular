"""Endpoint publik estimasi sebaran hujan abu (ESTIMASI — bukan informasi resmi PVMBG)."""
from __future__ import annotations

import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from app.core.config import get_settings
from app.core.db import get_db
from app.core.envelope import attribution, envelope, iso
from app.core.models import Region
from app.core.ratelimit import limiter
from app.magma.client import MagmaResult, MagmaUnavailable, get_client
from app.sains import abu

public_router = APIRouter(prefix="/api/public/sains", tags=["sains"])

_RE_UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
_RE_NOTICE = re.compile(r"^[0-9A-Za-z]{4,32}$")


def get_wind_fetcher() -> abu.WindFetcher:
    """Dependency agar test bisa menyuntikkan angin palsu tanpa jaringan."""
    return abu.default_fetcher()


def _ambil_vona(vona: str) -> tuple[dict[str, Any], MagmaResult]:
    c = get_client()
    try:
        if vona == "latest":
            r = c.get("/api/v2/volcano/vona/latest", ttl_s=120)
            return (r.payload or {}).get("data") or {}, r
        if _RE_UUID.match(vona):
            r = c.get(f"/api/v2/volcano/vona/{vona}", ttl_s=3600)
            return (r.payload or {}).get("data") or {}, r
        if not _RE_NOTICE.match(vona):
            raise HTTPException(422, "Parameter vona harus 'latest', UUID, atau nomor notice VONA")
        r = c.get("/api/v2/volcano/vona", ttl_s=300)
        for item in (r.payload or {}).get("data") or []:
            if str(item.get("noticenumber", "")).upper() == vona.upper():
                return item, r
        raise HTTPException(404, f"VONA {vona} tidak ditemukan di daftar VONA terbaru MAGMA")
    except MagmaUnavailable as exc:
        raise HTTPException(503, f"Data VONA MAGMA belum tersedia: {exc}") from exc


def _kecamatan_dalam(db: Session, bbox: tuple[float, float, float, float]) -> list[abu.Kecamatan]:
    kab = aliased(Region)
    env = func.ST_MakeEnvelope(bbox[0], bbox[1], bbox[2], bbox[3], 4326)
    rows = db.execute(
        select(Region.id, Region.name, kab.name, func.ST_Y(Region.ref_point), func.ST_X(Region.ref_point))
        .outerjoin(kab, kab.id == Region.parent_id)
        .where(Region.level == "district", Region.ref_point.is_not(None), func.ST_Intersects(Region.ref_point, env))
    ).all()
    return [abu.Kecamatan(r[0], r[1], r[2], float(r[3]), float(r[4])) for r in rows]


@public_router.get("/abu")
@limiter.limit("10/minute")
def estimasi_abu(request: Request,
                 vona: str = Query("latest", max_length=64, description="'latest', UUID, atau nomor notice VONA"),
                 hours: int = Query(6, ge=1, le=12, description="Horizon estimasi (jam sejak VONA terbit)"),
                 db: Session = Depends(get_db),
                 fetcher: abu.WindFetcher = Depends(get_wind_fetcher)):
    """Estimasi kecamatan yang kemungkinan terkena hujan abu dari satu VONA.

    ESTIMASI — bukan informasi resmi PVMBG. Tidak menyatakan status/level gunung api.
    """
    data, res = _ambil_vona(vona)
    if not data:
        raise HTTPException(404, "Belum ada VONA dari MAGMA")
    st = get_settings()
    try:
        sumber = abu.sumber_dari_vona(data, float(getattr(st, "abu_default_column_m", 2000.0)))
    except abu.VonaInvalid as exc:
        raise HTTPException(422, str(exc)) from exc
    try:
        wind = fetcher(sumber.lat, sumber.lng, sumber.waktu, hours)
    except abu.WindUnavailable as exc:
        raise HTTPException(503, f"Data angin belum tersedia, estimasi tidak dibuat: {exc}") from exc
    p = abu.Parameter.dari_setting(hours, abu.seed_dari(data))
    jejak = abu.simulasi(sumber, wind, p)
    kec = abu.kecamatan_terdampak(jejak, _kecamatan_dalam(db, jejak.bbox()))
    hasil = abu.susun_hasil(data, jejak, wind, p, kec)

    attr = attribution(res.fetched_at, res.source_updated_at)
    attr["stale"] = attr["stale"] or res.stale
    attr["label"] = abu.LABEL
    attr["additional_sources"] = [{**abu.OPEN_METEO_ATTR, "fetched_at": iso(wind.fetched_at),
                                   "used_for": "angin per jam di lapisan tekanan"}]
    return envelope(hasil, attr)
