"""Endpoint ops pembaca gambar helicorder (heuristik CV, bukan klasifikasi gempa resmi PVMBG).

Daftarkan di app.main._include_optional dengan menambahkan "app.sains.helicorder_routes".
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from app.auth.deps import Principal, require_roles
from app.core.envelope import attribution, envelope, error
from app.core.ratelimit import limiter
from app.sains import helicorder as heli

ops_router = APIRouter(prefix="/api/ops/sains", tags=["sains"])

_ROLES = ("bpbd", "admin", "pengamat")


def _err(exc: heli.HelicorderError) -> JSONResponse:
    return JSONResponse(error(exc.code, exc.message), status_code=exc.status)


@ops_router.get("/helicorder")
@limiter.limit("20/minute")
def ops_helicorder(request: Request,
                   volcano: str = Query(..., pattern=r"^[A-Za-z]{2,8}$", description="Kode gunung api, mis. MER"),
                   scnl: str | None = Query(None, pattern=r"^[A-Za-z0-9_.:\-]{1,64}$"),
                   menit_per_baris: float = Query(30.0, ge=1, le=240),
                   user: Principal = Depends(require_roles(*_ROLES))):
    """Ambil gambar helicorder terbaru dari MAGMA lalu hitung sinyal secara otomatis."""
    from app.core.kv import get_kv
    from app.magma.client import get_client

    try:
        data, src = heli.ambil_dan_analisis(get_client(), volcano.upper(), scnl,
                                            heli.Parameter(menit_per_baris=menit_per_baris), kv=get_kv())
    except heli.HelicorderError as exc:
        return _err(exc)
    return envelope(data, attribution(src.fetched_at, src.source_updated_at, stale_after_s=2 * heli.TTL_S))


@ops_router.post("/helicorder/analyze")
@limiter.limit("10/minute")
async def ops_helicorder_analyze(request: Request, image: UploadFile = File(...),
                                 menit_per_baris: float = Form(30.0, ge=1, le=240),
                                 sta_detik: float = Form(10.0, gt=0, le=600),
                                 lta_detik: float = Form(120.0, gt=0, le=3600),
                                 ambang_on: float = Form(2.5, gt=1, le=50),
                                 user: Principal = Depends(require_roles(*_ROLES))):
    """Analisis gambar helicorder yang diunggah operator (PNG/JPEG/GIF, maks 5 MB). Wajib login."""
    if (image.content_type or "").lower() not in heli.IMAGE_TYPES:
        return JSONResponse(error("type", "Gambar harus PNG, JPEG, atau GIF."), status_code=415)
    data = await image.read(heli.MAX_BYTES + 1)
    try:
        p = heli.Parameter(menit_per_baris=menit_per_baris, sta_detik=sta_detik, lta_detik=lta_detik,
                           ambang_on=ambang_on)
        hasil = await run_in_threadpool(heli.analisis_bytes, data, p)
    except heli.HelicorderError as exc:
        return _err(exc)
    hasil["sumber"] = {"unggahan": True, "nama_berkas": (image.filename or "")[:120],
                       "dianalisis_pada": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")}
    return envelope(hasil, None)
