"""Rute publik pantauan lahar per sungai dan kecamatan (ESTIMASI, bukan informasi resmi PVMBG/BPPTKG)."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from geoalchemy2.shape import to_shape
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.envelope import attribution, envelope, error
from app.core.models import Region
from app.core.ratelimit import limiter
from app.magma.client import MagmaUnavailable, get_client
from app.magma.service import MagmaService
from app.sains import lahar

public_router = APIRouter(prefix="/api/public/sains", tags=["sains"])

RAIN_STALE_S = 3 * 3600
SOURCE = "Estimasi Gethok Tular dari Open-Meteo (CC BY 4.0) dan OpenStreetMap (ODbL); koordinat gunung MAGMA Indonesia"


def _volcano(code: str) -> dict:
    code = code.upper()
    if not code.isalnum() or len(code) > 5:
        raise HTTPException(422, "kode gunung tidak sah")
    try:
        vs = MagmaService(get_client()).volcanoes().data
    except MagmaUnavailable as exc:
        raise HTTPException(503, f"Data MAGMA belum tersedia: {exc}") from exc
    v = next((x for x in vs if x["code"] == code), None)
    if not v:
        raise HTTPException(404, "gunung tidak ditemukan")
    if v.get("lat") is None or v.get("lng") is None:
        raise HTTPException(503, "koordinat gunung belum tersedia")
    return v


def _districts(db: Session) -> list[lahar.District]:
    out = []
    for r in db.scalars(select(Region).where(Region.level == "district", Region.ref_point.is_not(None))).all():
        p = to_shape(r.ref_point)
        out.append(lahar.District(r.id, r.name, r.parent_id, p.y, p.x))
    return out


@public_router.get("/lahar")
@limiter.limit("10/minute")
def lahar_watch(request: Request, volcano: str = Query("MER", max_length=5),
                hours: int = Query(6, ge=1, le=48), db: Session = Depends(get_db)):
    """Pantauan lahar per sungai untuk `hours` jam ke depan. ESTIMASI — bukan informasi resmi PVMBG/BPPTKG."""
    v = _volcano(volcano)
    try:
        data, fetched = lahar.evaluate(v, hours, _districts(db))
    except lahar.RiversUnavailable as exc:
        return JSONResponse(error("lahar_unavailable", str(exc)), status_code=503)
    except lahar.RainUnavailable as exc:
        return JSONResponse(error("hujan_unavailable", str(exc)), status_code=503)
    attr = attribution(datetime.fromtimestamp(fetched, tz=timezone.utc), stale_after_s=RAIN_STALE_S)
    attr["source"] = SOURCE
    attr["disclaimer"] = f"{lahar.LABEL}. {attr['disclaimer']}"
    return envelope(data, attr)
