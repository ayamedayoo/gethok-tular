"""Endpoint modul dampak: ukuran keberhasilan, edukasi warga, pengumuman suara."""
from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from shapely.geometry import Point
from sqlalchemy.orm import Session

from app.auth.deps import Principal, ensure_region, require_roles
from app.core.db import get_db
from app.core.envelope import SOURCE, attribution, envelope
from app.core.ratelimit import limiter
from app.dampak import edukasi, gelombang, metrics, suara
from app.evac import geo, routing, shelters
from app.magma.client import MagmaUnavailable, get_client
from app.magma.service import MagmaService
from app.simulation import service as sim

public_router = APIRouter(prefix="/api/public", tags=["dampak publik"])
ops_router = APIRouter(prefix="/api/ops", tags=["dampak operator"])

SHELTER_RADIUS_KM = 25


# ---------------- ukuran keberhasilan ----------------
@public_router.get("/impact")
@limiter.limit("30/minute")
def impact(request: Request, days: int = Query(metrics.WINDOW_DAYS, ge=1, le=90), db: Session = Depends(get_db)):
    """Angka agregat tanpa data pribadi: jeda MAGMA ke warga, konfirmasi kentongan, cakupan API."""
    on = sim.is_enabled(db)
    return envelope(metrics.compute(db, on, days=days), None, on)


# ---------------- edukasi warga ----------------
@public_router.get("/edukasi")
def edukasi_konten():
    return envelope(edukasi.konten())


def _volcano(code: str) -> dict:
    try:
        v = next((x for x in MagmaService(get_client()).volcanoes().data if x["code"] == code), None)
    except MagmaUnavailable as exc:
        raise HTTPException(503, f"Data gunung belum tersedia: {exc}") from None
    if not v:
        raise HTTPException(404, "Gunung tidak ditemukan")
    return v


@public_router.get("/edukasi/latihan-rute")
@limiter.limit("10/minute")
def latihan_rute(request: Request, from_: str = Query(..., alias="from", max_length=40),
                 volcano: str = Query("MER", min_length=3, max_length=8, pattern=r"^[A-Z]+$"),
                 radius_km: float = Query(edukasi.RADIUS_LATIHAN_KM["default"],
                                          ge=edukasi.RADIUS_LATIHAN_KM["min"], le=edukasi.RADIUS_LATIHAN_KM["max"]),
                 mode: Literal["foot", "motor", "car"] = "foot", db: Session = Depends(get_db)):
    try:
        lat, lng = (float(x) for x in from_.split(","))
    except ValueError:
        raise HTTPException(422, "format koordinat: lat,lng") from None
    if not (-11 <= lat <= 6 and 95 <= lng <= 141):
        raise HTTPException(422, "Lokasi di luar wilayah Indonesia.")
    origin = (round(lat, 4), round(lng, 4))           # privasi: titik tidak disimpan
    v = _volcano(volcano)
    vlat, vlng = float(v["lat"]), float(v["lng"])
    if geo.haversine_m(vlat, vlng, *origin) > SHELTER_RADIUS_KM * 1000:
        raise HTTPException(422, f"Untuk latihan, pilih titik dalam {SHELTER_RADIUS_KM} km dari gunung.")
    zone = edukasi.zona_fiktif(vlat, vlng, radius_km)
    cands = [s for s in shelters.list_shelters(db, False)
             if not zone.contains(Point(s["lng"], s["lat"]))
             and geo.haversine_m(vlat, vlng, s["lat"], s["lng"]) <= SHELTER_RADIUS_KM * 1000]
    cands.sort(key=lambda s: geo.haversine_m(origin[0], origin[1], s["lat"], s["lng"]))
    if not cands:
        raise HTTPException(409, "Tidak ada tempat pengungsian di luar zona latihan. Coba radius lebih kecil.")
    best, last_err = None, None
    for s in cands[:3]:
        try:
            r = routing.plan_route(origin, (s["lat"], s["lng"]), mode, zone, None)
        except routing.NoRoute as exc:
            last_err = exc
            continue
        except routing.RoutingUnavailable:
            raise HTTPException(503, "Mesin rute belum aktif.") from None
        r["destination"] = {"shelter_id": s["id"], "name": s["name"]}
        if best is None or r["duration_s"] < best["duration_s"]:
            best = r
    if best is None:
        raise HTTPException(409, f"Belum ada rute latihan ({last_err}).")
    best["latihan"] = {
        "label": edukasi.LABEL_LATIHAN,
        "volcano": {"code": v["code"], "name": v["name"]},
        "radius_km": radius_km,
        "zone": {"type": "Polygon", "coordinates": [[[round(x, 5), round(y, 5)] for x, y in zone.exterior.coords]]},
        "status_resmi_saat_ini": v.get("status_text"),
    }
    return envelope(best, attribution(None) | {"source": f"{SOURCE} (data gunung); zona fiktif"}, True)


# ---------------- pengumuman suara ----------------
@ops_router.get("/announcement-audio")
@limiter.limit("10/minute")
def announcement_audio(request: Request, alert_id: uuid.UUID, region_id: str = Query(..., max_length=10),
                       user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                       db: Session = Depends(get_db)):
    from app.api.ops import announcement_text

    ensure_region(user, region_id)
    a, text = announcement_text(db, alert_id, region_id)
    try:
        wav, cached = suara.synthesize(text)
    except suara.TTSUnavailable as exc:
        raise HTTPException(503, f"Pengumuman suara belum tersedia: {exc}. Bacakan naskah teks.") from None
    return Response(wav, media_type="audio/wav", headers={
        "Content-Disposition": f'inline; filename="pengumuman-{a.short_code}-{region_id}.wav"',
        "Cache-Control": "private, no-store",
        "X-TTS-Engine": suara.engine_name(),
        "X-TTS-Cached": "1" if cached else "0",
        "X-Simulated": "1" if a.simulated else "0",
        "X-Source": "MAGMA Indonesia, PVMBG; bukan kanal peringatan resmi PVMBG",
    })


@ops_router.get("/kentongan-data")
@limiter.limit("10/minute")
def kentongan_data(request: Request, alert_id: uuid.UUID, region_id: str = Query(..., max_length=10),
                   dengan_suara: bool = False,
                   user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                   db: Session = Depends(get_db)):
    """Kentongan Suara Digital: WAV berisi sinyal data (opsional didahului pengumuman suara).

    Diputar lewat pengeras suara masjid/balai desa; HP warga di halaman /dengar membacanya tanpa internet.
    """
    from app.api.ops import announcement_text

    ensure_region(user, region_id)
    a, text = announcement_text(db, alert_id, region_id)
    data = gelombang.payload(a, region_id)
    wav = gelombang.to_wav(gelombang.encode(data))
    engine = "none"
    if dengan_suara:
        try:
            speech, _ = suara.synthesize(text)
            wav, engine = gelombang.append_after(speech, data), suara.engine_name()
        except suara.TTSUnavailable:
            engine = "tidak tersedia"
    return Response(wav, media_type="audio/wav", headers={
        "Content-Disposition": f'inline; filename="kentongan-{a.short_code}-{region_id}.wav"',
        "Cache-Control": "private, no-store",
        "X-Data-Payload": data,
        "X-TTS-Engine": engine,
        "X-Simulated": "1" if a.simulated else "0",
        "X-Source": "MAGMA Indonesia, PVMBG; bukan kanal peringatan resmi PVMBG",
    })
