"""Endpoint deteksi perubahan permukaan pascaerupsi dari radar Sentinel-1.

ESTIMASI perubahan permukaan — perlu verifikasi lapangan, bukan informasi resmi PVMBG. Tidak menyatakan
status/level gunung api. Hasil dibuat luring oleh `scripts/sar_change.py` dan disimpan di `sar_dir`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from app.auth.deps import Principal, require_roles
from app.core.db import get_db
from app.core.envelope import attribution, envelope
from app.core.models import Region
from app.core.ratelimit import limiter
from app.sains import sar

ops_router = APIRouter(prefix="/api/ops/sains", tags=["sains"])
public_router = APIRouter(prefix="/api/public/sains", tags=["sains"])

MAKS_KM = 25.0
STALE_S = 14 * 24 * 3600  # revisit Sentinel-1 ~6-12 hari; hasil > 14 hari ditandai usang
_PERAN = require_roles("bpbd", "admin", "pengamat")


def _waktu(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def _atribusi(dok: dict[str, Any]) -> dict[str, Any]:
    sd = dok.get("sumber_data") or {}
    post = [a.get("datetime") for a in sd.get("adegan_sesudah") or [] if a.get("datetime")]
    attr = attribution(_waktu(dok.get("dibuat_pada")), _waktu(max(post)) if post else None, stale_after_s=STALE_S)
    cop = sar.atribusi_copernicus(sd.get("tahun_data") or None)
    attr["source"] = cop["source"]
    attr["label"] = sar.LABEL
    attr["copernicus"] = cop["attribution"]
    attr["additional_sources"] = [{**cop, "used_for": "hamburan balik radar sebelum/sesudah kejadian"},
                                  {"source": "MAGMA Indonesia, PVMBG", "used_for": "kode dan lokasi gunung api"}]
    return attr


def _kecamatan_sekitar(db: Session, bbox: list[float], maks_km: float) -> list[sar.Kecamatan]:
    pad = maks_km / 100.0  # ~derajat, sedikit lebih lebar dari maks_km
    kab = aliased(Region)
    env = func.ST_MakeEnvelope(bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad, 4326)
    rows = db.execute(
        select(Region.id, Region.name, kab.name, func.ST_Y(Region.ref_point), func.ST_X(Region.ref_point))
        .outerjoin(kab, kab.id == Region.parent_id)
        .where(Region.level == "district", Region.ref_point.is_not(None), func.ST_Intersects(Region.ref_point, env))
    ).all()
    return [sar.Kecamatan(r[0], r[1], r[2], float(r[3]), float(r[4])) for r in rows]


def _bbox_dok(dok: dict[str, Any]) -> list[float]:
    b = (dok.get("grid") or {}).get("bbox")
    if isinstance(b, list) and len(b) == 4:
        return [float(x) for x in b]
    g = dok["gunung"]
    lat, lng = float(g.get("lat") or 0), float(g.get("lng") or 0)
    return [lng - 0.15, lat - 0.15, lng + 0.15, lat + 0.15]


def _muat(volcano: str) -> tuple[str, dict[str, Any]]:
    try:
        hit = sar.terbaru(volcano)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if hit is None:
        raise HTTPException(404, f"Belum ada hasil deteksi perubahan radar untuk gunung {volcano.upper()}")
    return hit


def _ringkas(db: Session, dok: dict[str, Any]) -> tuple[list[dict[str, Any]], float]:
    fitur = (dok.get("perubahan") or {}).get("features") or []
    kec = _kecamatan_sekitar(db, _bbox_dok(dok), MAKS_KM) if fitur else []
    return sar.ringkas_per_kecamatan(fitur, kec, MAKS_KM)


@ops_router.get("/sar")
def hasil_sar(volcano: str = Query(..., min_length=3, max_length=3, description="Kode gunung MAGMA, mis. MER"),
              db: Session = Depends(get_db), user: Principal = Depends(_PERAN)):
    """Hasil terbaru deteksi perubahan radar untuk satu gunung: poligon GeoJSON + ringkasan per kecamatan.

    Ringkasan kecamatan dibatasi ke cakupan wilayah akun (operator BPBD hanya melihat wilayahnya).
    """
    sid, dok = _muat(volcano)
    kec, tak = _ringkas(db, dok)
    kec = [k for k in kec if user.can_access_region(k["id"])]
    data = {k: v for k, v in dok.items() if k not in ("versi",)}
    data["id"] = sid
    data["ringkasan_kecamatan"] = kec
    data["luas_di_luar_kecamatan_terdaftar_km2"] = tak
    data["maks_km_ke_titik_kecamatan"] = MAKS_KM
    return envelope(data, _atribusi(dok), simulated=bool(dok.get("sintetis")))


@ops_router.get("/sar/daftar")
def daftar_sar(_user: Principal = Depends(_PERAN)):
    """Daftar semua hasil deteksi perubahan radar yang tersimpan (terbaru dulu)."""
    items = [sar.ringkasan_daftar(sid, dok) for sid, dok in sar.semua_hasil()]
    cop = sar.atribusi_copernicus()
    attr = attribution(datetime.now(timezone.utc))
    attr.update({"source": cop["source"], "copernicus": cop["attribution"], "label": sar.LABEL,
                 "license": cop["license"]})
    return envelope({"label": sar.LABEL, "items": items}, attr)


@public_router.get("/sar")
@limiter.limit("20/minute")
def ringkasan_sar_publik(request: Request,
                         volcano: str = Query(..., min_length=3, max_length=3, description="Kode gunung MAGMA"),
                         db: Session = Depends(get_db)):
    """Ringkasan publik: hanya luas perubahan per kecamatan, tanpa poligon rinci."""
    sid, dok = _muat(volcano)
    kec, tak = _ringkas(db, dok)
    sd = dok.get("sumber_data") or {}
    data = {
        "id": sid,
        "label": sar.LABEL,
        "gunung": {"kode": dok["gunung"]["kode"], "nama": dok["gunung"].get("nama")},
        "tanggal_kejadian": dok.get("tanggal_kejadian"),
        "adegan_sesudah_terakhir": max((a.get("datetime") or "" for a in sd.get("adegan_sesudah") or []), default=None),
        "total_luas_berubah_km2": dok.get("total_luas_berubah_km2"),
        "ringkasan_kecamatan": kec,
        "luas_di_luar_kecamatan_terdaftar_km2": tak,
        "catatan": dok.get("catatan") or sar.CATATAN_METODE,
    }
    return envelope(data, _atribusi(dok), simulated=bool(dok.get("sintetis")))
