"""Endpoint modul sains: estimasi guncangan gempa (publik) dan rantai bahaya Bayes (operator).

Router belum dipasang otomatis oleh app.main; pasang dengan
``app.include_router(public_router)`` dan ``app.include_router(ops_router)``.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from geoalchemy2.shape import to_shape
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.auth.deps import Principal, require_roles
from app.core.db import get_db
from app.core.envelope import DISCLAIMER, attribution, envelope, iso
from app.core.models import Region, Shelter
from app.core.ratelimit import limiter
from app.magma.client import MagmaUnavailable, get_client
from app.magma.service import TTL, MagmaService
from app.sains import bayes, gempa

public_router = APIRouter(prefix="/api/public/sains", tags=["sains"])
ops_router = APIRouter(prefix="/api/ops/sains", tags=["sains"])

UUID_RE = re.compile(r"^[0-9a-fA-F-]{36}$")
CODE_RE = re.compile(r"^[A-Z0-9]{2,5}$")


def _svc() -> MagmaService:
    return MagmaService(get_client())


def _districts(db: Session) -> list[dict]:
    rows = db.scalars(select(Region).where(Region.level == "district", Region.ref_point.is_not(None))
                      .order_by(Region.id)).all()
    out = []
    for r in rows:
        p = to_shape(r.ref_point)
        out.append({"id": r.id, "name": r.name, "parent_id": r.parent_id, "lat": round(p.y, 6), "lng": round(p.x, 6)})
    return out


def _payload_item(payload) -> dict:
    data = payload.get("data") if isinstance(payload, dict) else None
    if isinstance(data, list):
        data = data[0] if data else None
    if not isinstance(data, dict):
        raise HTTPException(404, "laporan gempa tidak ditemukan di MAGMA")
    return data


# ---------------- guncangan gempa (ide 7) ----------------
@public_router.get("/guncangan")
@limiter.limit("20/minute")
def guncangan(request: Request,
              eq: str | None = Query(None, max_length=36, description="'latest' atau id laporan gempa MAGMA"),
              lat: float | None = Query(None, ge=-15, le=10),
              lng: float | None = Query(None, ge=90, le=145),
              mag: float | None = Query(None, ge=3.0, le=9.5),
              depth: float | None = Query(None, ge=0, le=700),
              amplifikasi_mmi: float = Query(0.0, ge=0.0, le=gempa.MAX_AMPLIFIKASI,
                                             description="asumsi efek tapak tambahan (MMI), bawaan 0"),
              db: Session = Depends(get_db)):
    what_if = [v is not None for v in (lat, lng, mag, depth)]
    if any(what_if) and eq is not None:
        raise HTTPException(422, "pilih salah satu: eq=... atau parameter what-if lat,lng,mag,depth")
    if any(what_if):
        if not all(what_if):
            raise HTTPException(422, "analisis what-if butuh lat, lng, mag, dan depth sekaligus")
        ev = gempa.Event(magnitude=mag, depth_km=depth, lat=lat, lng=lng, lokasi="skenario what-if operator")
        now = datetime.now(timezone.utc)
        attr = {"source": "Skenario what-if pengguna (bukan laporan MAGMA)", "fetched_at": iso(now),
                "source_updated_at": None, "stale": False, "disclaimer": DISCLAIMER}
        mode = "what_if"
    else:
        eq = eq or "latest"
        if eq != "latest" and not UUID_RE.match(eq):
            raise HTTPException(422, "eq harus 'latest' atau id laporan gempa")
        path = "/api/v2/earthquake-tsunami/latest" if eq == "latest" else f"/api/v2/earthquake-tsunami/{eq}"
        try:
            r = _svc().c.get(path, ttl_s=TTL["eq_latest"])
        except MagmaUnavailable as exc:
            raise HTTPException(503, f"Data gempa MAGMA belum tersedia: {exc}") from None
        try:
            ev = gempa.parse_event(_payload_item(r.payload))
        except gempa.EventInvalid as exc:
            raise HTTPException(422, f"laporan gempa tidak bisa dihitung: {exc}") from None
        attr = attribution(r.fetched_at, r.source_updated_at)
        attr["stale"] = attr["stale"] or r.stale
        mode = "laporan_magma"
    regions = _districts(db)
    try:
        data = gempa.estimate_regions(ev, regions, amplifikasi_mmi)
    except gempa.EventInvalid as exc:
        raise HTTPException(422, str(exc)) from None
    data["mode"] = mode
    return envelope(data, attr)


# ---------------- rantai bahaya Bayes (ide 10) ----------------
class RantaiBody(BaseModel):
    volcano_code: str = Field(..., min_length=2, max_length=5)
    prakiraan_hujan: str | None = Field(None, description="tidak_hujan|ringan|sedang|lebat|sangat_lebat")
    okupansi_pct: float | None = Field(None, ge=0, le=1000,
                                       description="kosongkan untuk memakai okupansi pengungsian aplikasi")
    bukti_tambahan: dict[str, str] = Field(default_factory=dict,
                                           description="bukti lain yang diamati, mis. {'jalan_putus': 'ya'}")
    tanya: list[str] | None = Field(None, description="simpul yang ditanyakan; kosong = semua non-bukti")
    cpt_override: dict[str, dict[str, list[float]]] | None = None


def _shelter_occupancy(db: Session, user: Principal) -> dict | None:
    from app.evac.shelters import occupancy_map  # impor lambat: modul evac opsional

    q = select(Shelter.id, Shelter.capacity)
    if user.role != "admin" and user.scope:
        q = q.where(or_(*[Shelter.region_id.startswith(s) for s in user.scope]))
    rows = db.execute(q).all()
    cap = sum(c for _, c in rows)
    if not cap:
        return None
    occ = occupancy_map(db)
    used = sum(occ.get(i, 0) for i, _ in rows)
    return {"kapasitas": cap, "terisi": used, "okupansi_pct": round(100.0 * used / cap, 1),
            "jumlah_pengungsian": len(rows)}


@ops_router.post("/rantai")
def rantai(body: RantaiBody, user: Principal = Depends(require_roles("bpbd", "admin")),
           db: Session = Depends(get_db)):
    code = body.volcano_code.upper()
    if not CODE_RE.match(code):
        raise HTTPException(422, "kode gunung tidak sah")
    if bayes.NODE_AKTIVITAS in body.bukti_tambahan:
        raise HTTPException(422, "aktivitas_gunung hanya diambil dari status resmi MAGMA, tidak bisa diisi")
    if body.tanya and bayes.NODE_AKTIVITAS in body.tanya:
        raise HTTPException(422, "Aturan Teknis 8.3: Gethok Tular tidak memprediksi status/level gunung api")
    try:
        vs = _svc().volcanoes()
    except MagmaUnavailable as exc:
        raise HTTPException(503, f"Status resmi MAGMA belum tersedia: {exc}") from None
    v = next((x for x in vs.data if x["code"] == code), None)
    if not v:
        raise HTTPException(404, "gunung tidak ditemukan")
    occ_src = None
    try:
        evidence = {bayes.NODE_AKTIVITAS: bayes.level_to_state(v.get("level"))}
        if body.prakiraan_hujan:
            evidence["hujan_lebat"] = bayes.rain_to_state(body.prakiraan_hujan)
        pct = body.okupansi_pct
        if pct is None:
            occ_src = _shelter_occupancy(db, user)
            pct = occ_src["okupansi_pct"] if occ_src else None
        if pct is not None:
            evidence["okupansi_pengungsian"] = bayes.occupancy_to_state(pct)
        for n, s in body.bukti_tambahan.items():
            evidence[n] = s
        data = bayes.analyze(evidence, body.tanya, body.cpt_override)
    except (bayes.QueryDitolak, bayes.CPTTidakSah) as exc:
        raise HTTPException(422, str(exc)) from None
    data["bukti_resmi"] = {"volcano_code": code, "nama": v.get("name"), "level": v.get("level"),
                           "status_text": v.get("status_text"), "level_since": v.get("level_since"),
                           "sumber": "MAGMA Indonesia, PVMBG (status resmi, dipakai sebagai bukti saja)"}
    data["okupansi_aplikasi"] = occ_src
    data["okupansi_pct_dipakai"] = pct
    attr = attribution(vs.fetched_at, vs.source_updated_at)
    attr["stale"] = attr["stale"] or vs.stale
    return envelope(data, attr)


__all__ = ["public_router", "ops_router"]
