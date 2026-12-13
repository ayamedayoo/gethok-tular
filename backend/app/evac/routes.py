"""Endpoint modul evakuasi (PRD 11.1 dan 11.2): zona, jalan putus, rute, pengungsian, check-in, jemput, cari keluarga.

Dipasang otomatis oleh app.main._include_optional (public_router dan ops_router).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from geoalchemy2.shape import from_shape, to_shape
from pydantic import BaseModel, Field
from shapely.geometry import Point
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import Principal, ensure_region, require_roles
from app.core.config import get_settings
from app.core.crypto import decrypt, encrypt
from app.core.db import get_db
from app.core.envelope import attribution, envelope, error
from app.core.models import Alert, EvacEpisode, EvacSelfEvacuation, HazardZone, Household, Shelter, Vehicle, VulnerablePerson
from app.core.ratelimit import limiter
from app.evac import events, pickups, roadblocks, routing, shelters, zones
from app.evac.context import run_key
from app.simulation import service as sim

public_router = APIRouter(prefix="/api/public", tags=["evakuasi publik"])
ops_router = APIRouter(prefix="/api/ops", tags=["evakuasi operator"])

ZONE_DISCLAIMER = ("Zona resmi dari layer Zona Rekomendasi PVMBG (pmbgi:ga_rek). Zona kerja operator adalah turunan "
                   "teks rekomendasi, bukan peta resmi.")


def _zones_attr(rows: list[HazardZone]) -> dict:
    fetched = [datetime.fromisoformat(z.meta["fetched_at"].replace("Z", "+00:00"))
               for z in rows if z.kind == "official_rek" and (z.meta or {}).get("fetched_at")]
    a = attribution(max(fetched) if fetched else datetime.now(timezone.utc), None,
                    stale_after_s=zones.OFFICIAL_TTL_S + 3600)
    a["note"] = ZONE_DISCLAIMER
    return a


def _err(e: shelters.CheckinError) -> JSONResponse:
    body = error(e.code, e.message)
    body["error"].update(e.extra)
    return JSONResponse(body, status_code=e.status)


def _confirm(body: "Confirm") -> None:
    if body.confirm is not True:
        raise HTTPException(422, "Konfirmasi diperlukan (confirm: true).")


class Confirm(BaseModel):
    model_config = {"extra": "ignore"}
    confirm: bool = False
    note: str | None = Field(None, max_length=300)


# ======================= ZONA (F06) =======================
@public_router.get("/zones")
def public_zones(volcano_code: str | None = Query(None, max_length=5, pattern=r"^[A-Za-z]+$"),
                 db: Session = Depends(get_db)):
    """Hanya zona aktif: resmi `ga_rek` + zona kerja yang disetujui (simulasi hanya saat latihan aktif)."""
    on = sim.is_enabled(db)
    rows = zones.active_zones(db, on, volcano_code.upper() if volcano_code else None)
    return envelope([zones.zone_dict(z) for z in rows], _zones_attr(rows), on)


@public_router.get("/volcanoes/{code}/zone")
def volcano_zone(code: str, db: Session = Depends(get_db)):
    code = code.upper()
    if not code.isalpha() or len(code) > 5:
        raise HTTPException(422, "kode gunung tidak sah")
    on = sim.is_enabled(db)
    z = zones.ensure_official(db, code)
    data = {"official_zone": z.official_props if z else None,
            "official_zone_geometry": zones.zone_dict(z)["geometry"] if z else None,
            "label": zones.label_for(z) if z else None,
            "zone_mismatch": zones.compare(db, code, simulated=on)}
    return envelope(data, _zones_attr([z] if z else []), on)


@ops_router.get("/zones")
def ops_zones(status: Literal["draf", "disetujui", "ditolak", "kedaluwarsa"] | None = None,
              volcano_code: str | None = Query(None, max_length=5),
              user: Principal = Depends(require_roles("desa", "bpbd", "admin")), db: Session = Depends(get_db)):
    on = sim.is_enabled(db)
    q = select(HazardZone)
    if status:
        q = q.where(HazardZone.status == status)
    if volcano_code:
        q = q.where(HazardZone.volcano_code == volcano_code.upper())
    rows = [z for z in db.scalars(q.order_by(HazardZone.created_at.desc()).limit(200)).all()
            if zones.visible_in_context(db, z, on)]
    return envelope([zones.zone_dict(z) for z in rows], _zones_attr(rows), on)


class ManualZone(BaseModel):
    model_config = {"extra": "forbid"}
    volcano_code: str = Field(..., max_length=5, pattern=r"^[A-Za-z]+$")
    geometry: dict
    note: str | None = Field(None, max_length=500)


@ops_router.post("/zones", status_code=201)
def ops_zone_create(body: ManualZone, user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                    db: Session = Depends(get_db)):
    try:
        z = zones.create_manual(db, body.volcano_code.upper(), body.geometry, body.note, user.id, sim.is_enabled(db))
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise HTTPException(422, f"zona tidak sah: {exc}") from None
    db.commit()
    return envelope(zones.zone_dict(z), None, z.simulated)


@ops_router.post("/zones/suggest", status_code=201)
def ops_zone_suggest(alert_id: uuid.UUID, user: Principal = Depends(require_roles("bpbd", "admin")),
                     db: Session = Depends(get_db)):
    a = db.get(Alert, alert_id)
    if not a or a.source_type != "VAR":
        raise HTTPException(404, "kabar VAR tidak ditemukan")
    if a.volcano_code:
        zones.ensure_official(db, a.volcano_code)
    created = zones.suggest_from_alert(db, a, user.id)
    db.commit()
    from app.evac.parser import parse
    res = parse((a.meta or {}).get("recommendation") or a.text_verbatim)
    return envelope({"created": [zones.zone_dict(z) for z in created], "rivers_need_manual": res.rivers,
                     "needs_manual": res.needs_manual,
                     "note": "Draf dari parser. Pola sungai/sempadan tidak dibuat otomatis: gambar manual."},
                    attribution(a.detected_at, a.source_issued_at, stale_after_s=10 ** 9), a.simulated)


def _decide(zone_id: uuid.UUID, new: str, body: Confirm, user: Principal, db: Session):
    _confirm(body)
    z = db.get(HazardZone, zone_id)
    if not z or z.kind == "official_rek":
        raise HTTPException(404, "Draf zona tidak ditemukan.")
    if z.status != "draf":
        raise HTTPException(409, "Zona sudah diputuskan.")
    from app.evac.progress import ensure_current
    if not zones.visible_in_context(db, z, sim.is_enabled(db)):
        raise HTTPException(409, "Aktifkan latihan sebelum memutuskan zona simulasi.")
    if z.simulated != sim.is_enabled(db):
        raise HTTPException(409, "Zona operasi biasa tidak boleh diputuskan saat latihan aktif.")
    ensure_current(db, z.volcano_code)
    z.status = new
    z.approved_by = user.id
    z.approved_at = datetime.now(timezone.utc)
    z.meta = {**(z.meta or {}), "decision_note": body.note}
    db.commit()
    events.zones_changed(db, reason=f"zona {new}")
    return envelope(zones.zone_dict(z), None, z.simulated)


@ops_router.post("/zones/{zone_id}/approve")
def ops_zone_approve(zone_id: uuid.UUID, body: Confirm, user: Principal = Depends(require_roles("bpbd", "admin")),
                     db: Session = Depends(get_db)):
    return _decide(zone_id, "disetujui", body, user, db)


@ops_router.get("/zones/{zone_id}/impact")
def zone_impact(zone_id: uuid.UUID, user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                db: Session = Depends(get_db)):
    from app.evac.progress import preview_impact
    zone = db.get(HazardZone, zone_id)
    if not zone or not zones.visible_in_context(db, zone, sim.is_enabled(db)):
        raise HTTPException(404, "Zona tidak ditemukan.")
    return envelope(preview_impact(db, zone, user), None, zone.simulated)


@ops_router.post("/zones/{zone_id}/reject")
def ops_zone_reject(zone_id: uuid.UUID, body: Confirm, user: Principal = Depends(require_roles("bpbd", "admin")),
                    db: Session = Depends(get_db)):
    return _decide(zone_id, "ditolak", body, user, db)


@ops_router.post("/zones/refresh-official")
def ops_zone_refresh(user: Principal = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    return envelope({"refreshed": zones.refresh_all(db)}, None)


# ======================= JALAN PUTUS (F07/F14) =======================
def _episode(db: Session, episode_id: uuid.UUID) -> EvacEpisode:
    from app.evac.context import run_key
    episode = db.get(EvacEpisode, episode_id)
    if not episode or episode.simulation_run != run_key(db):
        raise HTTPException(404, "Episode tidak tersedia pada mode operasi ini.")
    return episode


@ops_router.get("/evac-progress")
def evac_progress(volcano_code: str = Query("MER", max_length=8, pattern=r"^[A-Za-z]+$"),
                  user: Principal = Depends(require_roles("desa", "bpbd", "admin")), db: Session = Depends(get_db)):
    from app.evac import progress
    episode = progress.ensure_current(db, volcano_code.upper())
    if not episode:
        raise HTTPException(404, "Belum ada zona aktif untuk gunung ini.")
    db.commit()
    return envelope(progress.snapshot(db, episode, user),
                    attribution(datetime.now(timezone.utc), episode.source_issued_at), bool(episode.simulation_run))


@ops_router.get("/evac-progress/{episode_id}/households")
def evac_households(episode_id: uuid.UUID, dusun: str | None = Query(None, max_length=100),
                    status: Literal["belum", "aman", "mandiri", "perlu_pindah"] | None = None,
                    user: Principal = Depends(require_roles("desa", "bpbd", "admin")), db: Session = Depends(get_db)):
    from app.evac import progress
    episode = _episode(db, episode_id)
    return envelope(progress.households(db, episode, user, dusun, status), None, bool(episode.simulation_run))


@ops_router.post("/households/{household_id}/self-evacuated")
def self_evacuated(household_id: uuid.UUID, body: Confirm,
                   user: Principal = Depends(require_roles("desa", "bpbd", "admin")), db: Session = Depends(get_db)):
    from app.evac.context import run_key
    _confirm(body)
    home = db.get(Household, household_id)
    if not home or not user.can_access_region(home.region_id):
        raise HTTPException(404, "Keluarga tidak ditemukan dalam cakupan akun.")
    run = run_key(db)
    from app.core.models import Checkin
    if db.scalar(select(Checkin.id).where(
        Checkin.household_id == home.id, Checkin.simulation_run == run, Checkin.checked_out_at.is_(None),
    )):
        raise HTTPException(409, "Keluarga masih tercatat di posko. Catat check-out sebelum mengungsi mandiri.")
    mark = db.get(EvacSelfEvacuation, (home.id, run))
    if not mark:
        mark = EvacSelfEvacuation(household_id=home.id, simulation_run=run, by_user=user.id)
        db.add(mark)
        db.commit()
    return envelope({"ok": True}, None, bool(run))


@ops_router.get("/evac-progress/{episode_id}/report.md")
def evac_report(episode_id: uuid.UUID, user: Principal = Depends(require_roles("bpbd", "admin")),
                db: Session = Depends(get_db)):
    from app.evac import progress
    episode = _episode(db, episode_id)
    return PlainTextResponse(progress.report(db, episode, user), media_type="text/markdown",
                             headers={"Content-Disposition": f'attachment; filename="laporan-{episode.id}.md"'})


class BlockBody(BaseModel):
    model_config = {"extra": "forbid"}
    geometry: dict | None = None
    lat: float | None = Field(None, ge=-11, le=6)
    lng: float | None = Field(None, ge=95, le=141)
    note: str | None = Field(None, max_length=300)


@ops_router.get("/road-blocks")
def ops_blocks(status: Literal["perlu_verifikasi", "disetujui", "ditolak", "dibuka"] | None = None,
               user: Principal = Depends(require_roles("desa", "bpbd", "admin")), db: Session = Depends(get_db)):
    run = run_key(db)
    return envelope([roadblocks.block_dict(b) for b in roadblocks.list_blocks(db, status, simulation_run=run)],
                    None, bool(run))


@ops_router.post("/road-blocks", status_code=201)
def ops_block_create(body: BlockBody, user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                     db: Session = Depends(get_db)):
    run = run_key(db)
    try:
        b = roadblocks.create(db, body.geometry, body.lat, body.lng, body.note, simulation_run=run)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise HTTPException(422, str(exc)) from None
    if user.role == "desa":           # laporan perangkat desa perlu diverifikasi BPBD
        b.status = "perlu_verifikasi"
    else:
        b.approved_by = user.id
    db.commit()
    if b.status == "disetujui":
        events.zones_changed(db, reason="jalan putus baru")
    return envelope(roadblocks.block_dict(b), None, bool(run))


@ops_router.post("/road-blocks/{block_id}/{action}")
def ops_block_action(block_id: uuid.UUID, action: Literal["approve", "reject", "open"], body: Confirm,
                     user: Principal = Depends(require_roles("bpbd", "admin")), db: Session = Depends(get_db)):
    _confirm(body)
    status = {"approve": "disetujui", "reject": "ditolak", "open": "dibuka"}[action]
    run = run_key(db)
    b = roadblocks.set_status(db, block_id, status, user.id, simulation_run=run)
    if not b:
        raise HTTPException(404, "jalan putus tidak ditemukan")
    db.commit()
    events.zones_changed(db, reason=f"jalan putus {status}")
    return envelope(roadblocks.block_dict(b), None, bool(run))


# ======================= RUTE (F07) =======================
def _latlng(s: str) -> tuple[float, float]:
    try:
        lat, lng = (float(x) for x in s.split(","))
    except ValueError:
        raise HTTPException(422, "format koordinat: lat,lng") from None
    if not (-11 <= lat <= 6 and 95 <= lng <= 141):
        raise HTTPException(422, "Lokasi di luar wilayah Indonesia.")
    return lat, lng


@public_router.get("/route")
@limiter.limit("20/minute")
def public_route(request: Request, from_: str = Query(..., alias="from", max_length=40),
                 to: str = Query("auto", max_length=40), mode: Literal["foot", "motor", "car"] = "foot",
                 db: Session = Depends(get_db)):
    run = run_key(db)
    on = bool(run)
    origin = _latlng(from_)
    origin = (round(origin[0], 4), round(origin[1], 4))        # privasi: tidak menyimpan titik presisi
    rows = zones.active_zones(db, on)
    union = zones.active_union(db, on)
    approved_blocks = roadblocks.list_blocks(db, "disetujui", simulation_run=run)
    blocks = roadblocks.approved_union(approved_blocks)
    all_sh = shelters.list_shelters(db, on)
    if to == "auto":
        from app.evac import geo
        cands = [s for s in all_sh if not s["in_zone"] and s["occupancy_pct"] < 90]
        cands.sort(key=lambda s: geo.haversine_m(origin[0], origin[1], s["lat"], s["lng"]))
        cands = cands[:3]
    else:
        try:
            sid = str(uuid.UUID(to))
        except ValueError:
            raise HTTPException(422, "to harus id pengungsian atau 'auto'") from None
        cands = [s for s in all_sh if s["id"] == sid]
        if not cands:
            raise HTTPException(404, "Pengungsian tidak ditemukan.")
        if cands[0]["in_zone"]:
            raise HTTPException(422, "Pengungsian tujuan berada dalam zona aktif. Pilih tujuan lain.")
    if not cands:
        raise HTTPException(409, "Tidak ada pengungsian di luar zona yang masih longgar. Ikuti arahan petugas.")
    best, last_err = None, None
    for s in cands:
        try:
            r = routing.plan_route(origin, (s["lat"], s["lng"]), mode, union, blocks)
        except routing.NoRoute as exc:
            last_err = exc
            continue
        except routing.RoutingUnavailable:
            raise HTTPException(503, "Mesin rute belum aktif. Ikuti arahan petugas di lapangan.") from None
        r["destination"] = {"shelter_id": s["id"], "name": s["name"], "occupancy_pct": s["occupancy_pct"]}
        if best is None or r["duration_s"] < best["duration_s"]:
            best = r
    if best is None:
        raise HTTPException(409, f"Belum ada rute yang menghindari zona dan jalan putus ({last_err}). "
                                 "Ikuti arahan petugas.")
    best["zones_avoided"] = [{"id": str(z.id), "label": zones.label_for(z)} for z in rows]
    best["road_blocks_avoided"] = len(approved_blocks)
    best["attribution_map"] = "© OpenStreetMap contributors"
    return envelope(best, _zones_attr(rows), on)


# ======================= PENGUNGSIAN & CHECK-IN (F08) =======================
@public_router.get("/shelters")
def public_shelters(region_id: str | None = Query(None, max_length=10, pattern=r"^\d+$"),
                    db: Session = Depends(get_db)):
    on = sim.is_enabled(db)
    rows = shelters.with_alternatives(shelters.list_shelters(db, on, region_id))
    return envelope(rows, None, on)


@ops_router.get("/shelters")
def ops_shelters(region_id: str | None = Query(None, max_length=10, pattern=r"^\d+$"),
                 user: Principal = Depends(require_roles("posko", "desa", "bpbd", "admin")),
                 db: Session = Depends(get_db)):
    on = sim.is_enabled(db)
    rows = [s for s in shelters.with_alternatives(shelters.list_shelters(db, on, region_id))
            if user.can_access_region(s["region_id"])]
    return envelope(rows, None, on)


class ShelterBody(BaseModel):
    model_config = {"extra": "forbid"}
    name: str = Field(..., min_length=3, max_length=120)
    region_id: str = Field(..., max_length=10, pattern=r"^\d+$")
    lat: float = Field(..., ge=-11, le=6)
    lng: float = Field(..., ge=95, le=141)
    capacity: int = Field(..., ge=1, le=20000)
    facilities: dict = Field(default_factory=dict)
    is_assembly_point: bool = False


@ops_router.post("/shelters", status_code=201)
def ops_shelter_create(body: ShelterBody, user: Principal = Depends(require_roles("bpbd", "admin")),
                       db: Session = Depends(get_db)):
    ensure_region(user, body.region_id)
    s = Shelter(name=body.name, region_id=body.region_id, geom=from_shape(Point(body.lng, body.lat), srid=4326),
                capacity=body.capacity, is_assembly_point=body.is_assembly_point,
                facilities={k: v for k, v in body.facilities.items() if k in ("toilet", "dapur", "ramah_disabilitas")})
    db.add(s)
    db.commit()
    return envelope(shelters.one_shelter(db, s.id, sim.is_enabled(db)), None)


class CheckinBody(BaseModel):
    model_config = {"extra": "ignore"}
    shelter_id: uuid.UUID
    household_code: str | None = Field(None, max_length=20, pattern=r"^[A-Za-z0-9\-]+$")
    head_name: str | None = Field(None, max_length=120)
    people: int | None = Field(None, ge=1, le=30)
    composition: dict | None = None
    searchable: bool = False
    request_id: str | None = Field(None, max_length=64, pattern=r"^[A-Za-z0-9\-_:.]+$")


@ops_router.get("/checkins")
def ops_checkins(shelter_id: uuid.UUID | None = None, active: bool = True,
                 user: Principal = Depends(require_roles("posko", "bpbd", "admin")), db: Session = Depends(get_db)):
    return envelope(shelters.list_checkins(db, user.can_access_region, shelter_id, active), None, sim.is_enabled(db))


@ops_router.post("/checkins", status_code=201)
def ops_checkin(body: CheckinBody, user: Principal = Depends(require_roles("posko", "bpbd", "admin")),
                db: Session = Depends(get_db)):
    on = sim.is_enabled(db)
    try:
        c, created = shelters.create_checkin(
            db, shelter_id=body.shelter_id, household_code=body.household_code, head_name=body.head_name,
            people=body.people, composition=body.composition, searchable=body.searchable, request_id=body.request_id,
            user_id=user.id, simulated=on, can_access=user.can_access_region)
    except shelters.CheckinError as e:
        return _err(e)
    sd = shelters.one_shelter(db, body.shelter_id, on)
    if created and sd:
        events.shelter_changed(db, sd)
    data = {**c, "shelter": sd}
    return JSONResponse(envelope(data, None, on), status_code=201 if created else 200)


@ops_router.post("/checkins/{checkin_id}/checkout")
def ops_checkout(checkin_id: uuid.UUID, user: Principal = Depends(require_roles("posko", "bpbd", "admin")),
                 db: Session = Depends(get_db)):
    on = sim.is_enabled(db)
    try:
        c = shelters.checkout(db, checkin_id, user.can_access_region)
    except shelters.CheckinError as e:
        return _err(e)
    sd = shelters.one_shelter(db, c.shelter_id, on)
    if sd:
        events.shelter_changed(db, sd)
    return envelope({"id": str(c.id), "checked_out_at": c.checked_out_at.isoformat(), "shelter": sd}, None, on)


@ops_router.get("/households/{code}")
def ops_household(code: str, user: Principal = Depends(require_roles("posko", "desa", "bpbd", "admin")),
                  db: Session = Depends(get_db)):
    """Untuk layar posko setelah memindai QR: tampilkan KK yang dipindai (nama hanya untuk operator)."""
    if len(code) > 20 or not code.replace("-", "").isalnum():
        raise HTTPException(422, "kode tidak sah")
    h = db.scalar(select(Household).where(Household.qr_code == code.upper()))
    if not h:
        raise HTTPException(404, "Kode keluarga tidak ditemukan.")
    vps = db.scalars(select(VulnerablePerson).where(VulnerablePerson.household_id == h.id)).all()
    return envelope({"id": str(h.id), "code": h.qr_code, "head_name": decrypt(h.head_name_enc), "members": h.members,
                     "desa": h.desa, "dusun": h.dusun, "region_id": h.region_id,
                     "vulnerable": [pickups.person_dict(p) for p in vps]}, None)


# ======================= JEMPUT PRIORITAS (F09) =======================
@ops_router.get("/vulnerable")
def ops_vulnerable(in_zone: bool = False, user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                   db: Session = Depends(get_db)):
    on = sim.is_enabled(db)
    return envelope(pickups.vulnerable_list(db, user.can_access_region, on, in_zone), None, on)


class VulnerableBody(BaseModel):
    model_config = {"extra": "forbid"}
    household_code: str = Field(..., max_length=20, pattern=r"^[A-Za-z0-9\-]+$")
    name: str = Field(..., min_length=2, max_length=120)
    category: Literal["lansia", "disabilitas", "ibu_hamil", "balita", "sakit"]
    needs_wheelchair: bool = False
    priority: int | None = Field(None, ge=1, le=3)


PRIORITY = {"lansia": 3, "disabilitas": 3, "ibu_hamil": 2, "balita": 2, "sakit": 2}


@ops_router.post("/vulnerable", status_code=201)
def ops_vulnerable_add(body: VulnerableBody, user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                       db: Session = Depends(get_db)):
    h = db.scalar(select(Household).where(Household.qr_code == body.household_code.upper()))
    if not h:
        raise HTTPException(404, "Kode keluarga tidak ditemukan.")
    ensure_region(user, h.region_id)
    p = VulnerablePerson(household_id=h.id, name_enc=encrypt(body.name.strip()), category=body.category,
                         priority=body.priority or PRIORITY[body.category], needs_wheelchair=body.needs_wheelchair)
    db.add(p)
    db.commit()
    return envelope(pickups.person_dict(p), None)


class PlanBody(BaseModel):
    model_config = {"extra": "ignore"}
    in_zone_only: bool = True


@ops_router.post("/pickups/plan")
def ops_pickup_plan(body: PlanBody | None = None, user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                    db: Session = Depends(get_db)):
    on = sim.is_enabled(db)
    res = pickups.plan(db, user.can_access_region, user.id, on, (body or PlanBody()).in_zone_only,
                       seconds=get_settings().pickup_solver_seconds)
    return envelope(res, None, on)


@ops_router.post("/pickups/{person_id}/done")
def ops_pickup_done(person_id: uuid.UUID, body: Confirm,
                    user: Principal = Depends(require_roles("desa", "bpbd", "admin")), db: Session = Depends(get_db)):
    _confirm(body)
    try:
        p = pickups.mark_done(db, person_id, user.can_access_region)
    except PermissionError:
        raise HTTPException(403, "Warga di luar cakupan wilayah akun.") from None
    if not p:
        raise HTTPException(404, "Warga tidak ditemukan.")
    return envelope(pickups.person_dict(p), None, sim.is_enabled(db))


@ops_router.get("/vehicles")
def ops_vehicles(user: Principal = Depends(require_roles("desa", "bpbd", "admin")), db: Session = Depends(get_db)):
    out = []
    for v in db.scalars(select(Vehicle).order_by(Vehicle.name)).all():
        if v.region_id and not user.can_access_region(v.region_id):
            continue
        p = to_shape(v.geom) if v.geom is not None else None
        out.append({"id": str(v.id), "name": v.name, "seats": v.seats, "wheelchair": v.wheelchair, "status": v.status,
                    "region_id": v.region_id, "lat": round(p.y, 6) if p else None, "lng": round(p.x, 6) if p else None})
    return envelope(out, None)


# ======================= CARI KELUARGA (F19) =======================
@public_router.get("/family-search")
@limiter.limit("10/minute")
def family_search(request: Request, name: str = Query(..., min_length=3, max_length=60),
                  region_id: str | None = Query(None, max_length=10, pattern=r"^\d+$"), db: Session = Depends(get_db)):
    """Hanya keluarga yang setuju dicari saat check-in. Tidak mengembalikan nama, hanya lokasi pengungsian."""
    return envelope(shelters.family_search(db, name, region_id), None, sim.is_enabled(db))


# ======================= F22 Gladi Digital + F25 kalibrasi =======================
class GladiBody(BaseModel):
    model_config = {"extra": "forbid"}
    volcano_code: str = Field("MER", min_length=2, max_length=8, pattern=r"^[A-Z]+$")
    mode: Literal["foot", "car"] = "foot"
    reaction_median_min: float | None = Field(None, ge=0, le=240)
    seed: int = Field(7, ge=0, le=1_000_000)


@ops_router.post("/gladi")
@limiter.limit("6/minute")
def ops_gladi(request: Request, body: GladiBody | None = None,
              user: Principal = Depends(require_roles("bpbd", "admin")), db: Session = Depends(get_db)):
    """Simulasi evakuasi berbasis agen untuk perencanaan. Tidak mengubah data apa pun."""
    from app.evac import gladi
    b = body or GladiBody()
    try:
        res = gladi.run(db, b.volcano_code, b.mode,
                        b.reaction_median_min * 60 if b.reaction_median_min is not None else None, b.seed)
    except gladi.GraphUnavailable as exc:
        return JSONResponse(error("gladi_unavailable", str(exc)), status_code=503)
    except ValueError as exc:
        return JSONResponse(error("gladi_invalid", str(exc)), status_code=422)
    return envelope(res, attribution(datetime.now(timezone.utc), None, stale_after_s=10 ** 9), res["simulated"])


@ops_router.get("/gladi/calibration")
def ops_gladi_calibration(volcano_code: str = Query("MER", pattern=r"^[A-Z]{2,8}$"),
                          mode: Literal["foot", "car"] = "foot",
                          user: Principal = Depends(require_roles("bpbd", "admin")), db: Session = Depends(get_db)):
    from app.evac import gladi
    return envelope(gladi.calibrate(db, volcano_code, mode), None, sim.is_enabled(db))


# ======================= F24 Laporan kerusakan =======================
@ops_router.post("/damage", status_code=201)
@limiter.limit("10/minute")
async def ops_damage_create(request: Request, photo: UploadFile = File(...),
                            lat: float = Form(..., ge=-11, le=6), lng: float = Form(..., ge=95, le=141),
                            region_id: str = Form(..., max_length=10, pattern=r"^\d+$"),
                            note: str | None = Form(None, max_length=500),
                            user: Principal = Depends(require_roles("desa", "posko", "bpbd", "admin")),
                            db: Session = Depends(get_db)):
    """Foto + lokasi kerusakan. Saran kategori OpenCLIP hanya draf; petugas memverifikasi."""
    from app.evac import damage
    from app.evac.context import run_key
    ensure_region(user, region_id)
    data = await photo.read(damage.MAX_BYTES + 1)
    try:
        r = damage.create(db, data, lat, lng, region_id, note, user.id, run_key(db), get_settings().damage_dir)
    except damage.DamageError as exc:
        return JSONResponse(error(exc.code, exc.message), status_code=exc.status)
    return envelope(damage.report_dict(r), None, bool(r.simulation_run))


@ops_router.get("/damage")
def ops_damage_list(status: Literal["draf", "terverifikasi"] | None = None,
                    user: Principal = Depends(require_roles("desa", "posko", "bpbd", "admin")),
                    db: Session = Depends(get_db)):
    from app.evac import damage
    from app.evac.context import run_key
    run = run_key(db)
    return envelope(damage.list_reports(db, user.can_access_region, run, status), None, bool(run))


def _damage_or_404(db: Session, report_id: uuid.UUID, user: Principal):
    from app.core.models import DamageReport
    r = db.get(DamageReport, report_id)
    if not r:
        raise HTTPException(404, "Laporan kerusakan tidak ditemukan.")
    if r.region_id:
        ensure_region(user, r.region_id)
    return r


@ops_router.get("/damage/{report_id}/photo")
def ops_damage_photo(report_id: uuid.UUID, user: Principal = Depends(require_roles("desa", "posko", "bpbd", "admin")),
                     db: Session = Depends(get_db)):
    r = _damage_or_404(db, report_id, user)
    path = Path(r.photo_path).resolve()
    if not path.is_file() or get_settings().damage_dir.resolve() not in path.parents:
        raise HTTPException(404, "Foto tidak tersedia.")
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})


class DamageVerifyBody(BaseModel):
    model_config = {"extra": "forbid"}
    category: Literal["ringan", "sedang", "berat"]
    confirm: bool = False


@ops_router.post("/damage/{report_id}/verify")
def ops_damage_verify(report_id: uuid.UUID, body: DamageVerifyBody,
                      user: Principal = Depends(require_roles("desa", "bpbd", "admin")), db: Session = Depends(get_db)):
    from app.evac import damage
    if body.confirm is not True:
        raise HTTPException(422, "Konfirmasi diperlukan.")
    r = damage.verify(db, _damage_or_404(db, report_id, user), body.category, user.id)
    return envelope(damage.report_dict(r), None, bool(r.simulation_run))
