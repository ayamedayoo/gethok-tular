"""Pengungsian, check-in, dan okupansi (PRD F08) + Cari Keluarga (F19).

Data pengungsian dan warga di sini SINTETIS. QR kartu keluarga hanya berisi kode acak (bukan NIK).
Okupansi: hijau < 70%, kuning 70–90%, merah > 90%. Pengungsian > 90% -> saran pengungsian terdekat < 70%
yang tidak berada di zona aktif.
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone

from geoalchemy2.shape import to_shape
from shapely.geometry import Point
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.crypto import decrypt, encrypt
from app.core.envelope import iso
from app.core.models import Checkin, Household, Shelter
from app.evac import geo, zones
from app.evac.context import run_key

COMPOSITION_KEYS = ("balita", "lansia", "disabilitas", "ibu_hamil")


class CheckinError(Exception):
    def __init__(self, status: int, code: str, message: str, extra: dict | None = None):
        super().__init__(message)
        self.status, self.code, self.message, self.extra = status, code, message, extra or {}


def occupancy_map(db: Session) -> dict[uuid.UUID, int]:
    rows = db.execute(select(Checkin.shelter_id, func.coalesce(func.sum(Checkin.people), 0))
                      .where(Checkin.checked_out_at.is_(None), Checkin.simulation_run == run_key(db))
                      .group_by(Checkin.shelter_id)).all()
    return {sid: int(n) for sid, n in rows}


def level(pct: float) -> str:
    return "merah" if pct > 90 else "kuning" if pct >= 70 else "hijau"


def _facilities(f: dict | None) -> dict:
    f = f or {}
    toilet = f.get("toilet")
    return {"toilet": bool(toilet), "toilet_count": toilet if isinstance(toilet, int) else None,
            "dapur": bool(f.get("dapur")), "ramah_disabilitas": bool(f.get("ramah_disabilitas"))}


def shelter_dict(s: Shelter, occupied: int, in_zone: bool) -> dict:
    p = to_shape(s.geom)
    pct = round(100.0 * occupied / s.capacity, 1) if s.capacity else 100.0
    return {"id": str(s.id), "name": s.name, "region_id": s.region_id, "lat": round(p.y, 6), "lng": round(p.x, 6),
            "capacity": s.capacity, "occupied": occupied, "remaining": max(0, s.capacity - occupied),
            "occupancy_pct": pct, "occupancy_level": level(pct), "facilities": _facilities(s.facilities),
            "is_assembly_point": s.is_assembly_point, "in_zone": in_zone, "synthetic": True}


def list_shelters(db: Session, simulated: bool, region_id: str | None = None) -> list[dict]:
    q = select(Shelter)
    if region_id:
        q = q.where(Shelter.region_id.startswith(region_id))
    occ = occupancy_map(db)
    union = zones.active_union(db, simulated)
    out = []
    for s in db.scalars(q.order_by(Shelter.name)).all():
        p = to_shape(s.geom)
        out.append(shelter_dict(s, occ.get(s.id, 0), bool(union is not None and union.contains(Point(p.x, p.y)))))
    return out


def alternatives(all_shelters: list[dict], frm: dict, limit: int = 3) -> list[dict]:
    """Pengungsian terdekat < 70% dan di luar zona, diurutkan jarak garis lurus."""
    cands = [s for s in all_shelters if s["id"] != frm["id"] and not s["in_zone"] and s["occupancy_pct"] < 70]
    ranked = sorted(cands, key=lambda s: geo.haversine_m(frm["lat"], frm["lng"], s["lat"], s["lng"]))
    return [{"id": s["id"], "name": s["name"], "remaining": s["remaining"], "occupancy_pct": s["occupancy_pct"],
             "distance_m": round(geo.haversine_m(frm["lat"], frm["lng"], s["lat"], s["lng"]))}
            for s in ranked[:limit]]


def with_alternatives(shelters: list[dict]) -> list[dict]:
    for s in shelters:
        s["alternatives"] = alternatives(shelters, s) if (s["occupancy_pct"] > 90 or s["in_zone"]) else []
    return shelters


def one_shelter(db: Session, shelter_id: uuid.UUID, simulated: bool) -> dict | None:
    rows = with_alternatives(list_shelters(db, simulated))
    return next((s for s in rows if s["id"] == str(shelter_id)), None)


# ---------------- check-in ----------------
def checkin_dict(c: Checkin, h: Household | None, shelter_name: str | None) -> dict:
    name = None
    if h is not None:
        name = decrypt(h.head_name_enc)
    elif c.head_name_enc:
        name = decrypt(c.head_name_enc)
    return {"id": str(c.id), "request_id": c.request_id, "household_code": h.qr_code if h else None,
            "head_name": name, "shelter_id": str(c.shelter_id), "shelter_name": shelter_name,
            "people": c.people, "composition": {k: int((c.composition or {}).get(k, 0)) for k in COMPOSITION_KEYS},
            "checked_in_at": iso(c.checked_in_at), "checked_out_at": iso(c.checked_out_at),
            "searchable": c.searchable, "dusun": h.dusun if h else None}


def _composition(raw: dict | None, people: int) -> dict:
    raw = raw or {}
    out = {}
    for k in COMPOSITION_KEYS:
        v = raw.get(k, 0)
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            raise CheckinError(422, "composition", f"Nilai {k} harus bilangan bulat ≥ 0.")
        out[k] = v
    if sum(out.values()) > people:
        raise CheckinError(422, "composition", "Jumlah kebutuhan khusus melebihi anggota keluarga.")
    return out


def create_checkin(db: Session, *, shelter_id: uuid.UUID, household_code: str | None, head_name: str | None,
                   people: int | None, composition: dict | None, searchable: bool, request_id: str | None,
                   user_id: uuid.UUID | None, simulated: bool, can_access) -> tuple[dict, bool]:
    """Kembalikan (check-in, dibuat_baru). `can_access(region_id)` memeriksa cakupan wilayah akun."""
    if request_id:
        ex = db.scalar(select(Checkin).where(Checkin.request_id == request_id))
        if ex:
            h = db.get(Household, ex.household_id) if ex.household_id else None
            s = db.get(Shelter, ex.shelter_id)
            if not s or not can_access(s.region_id):
                raise CheckinError(403, "forbidden", "Catatan di luar cakupan wilayah akun.")
            if ex.simulation_run != run_key(db) or ex.shelter_id != shelter_id:
                raise CheckinError(409, "request_conflict", "Kode permintaan sudah dipakai pada catatan lain.")
            if (h.qr_code if h else None) != (household_code.strip().upper() if household_code else None):
                raise CheckinError(409, "request_conflict", "Kode permintaan sudah dipakai untuk keluarga lain.")
            return checkin_dict(ex, h, s.name if s else None), False
    s = db.scalar(select(Shelter).where(Shelter.id == shelter_id).with_for_update())
    if not s:
        raise CheckinError(422, "input", "Pengungsian tidak ditemukan.")
    if not can_access(s.region_id):
        raise CheckinError(403, "forbidden", "Pengungsian di luar cakupan wilayah akun.")
    h = None
    if household_code:
        h = db.scalar(select(Household).where(Household.qr_code == household_code.strip().upper()).with_for_update())
        if not h:
            raise CheckinError(422, "input", "Kode keluarga tidak ditemukan.")
        people = h.members
        active = db.scalar(select(Checkin).where(Checkin.household_id == h.id, Checkin.checked_out_at.is_(None),
                                                 Checkin.simulation_run == run_key(db)))
        if active:
            raise CheckinError(409, "duplicate", "Keluarga sudah tercatat masuk. Catat check-out sebelum pindah.")
    else:
        if not head_name or not people or people < 1 or people > 30:
            raise CheckinError(422, "input", "Isi kode keluarga, atau nama kepala keluarga dan jumlah anggota (1–30).")
    comp = _composition(composition, int(people))
    rows = with_alternatives(list_shelters(db, simulated))
    sd = next(x for x in rows if x["id"] == str(s.id))
    if sd["in_zone"]:
        raise CheckinError(422, "zone", "Pengungsian berada dalam zona aktif dan harus dikosongkan.",
                           {"alternatives": alternatives(rows, sd)})
    if sd["occupied"] + int(people) > s.capacity:
        raise CheckinError(409, "full", "Kapasitas pengungsian tidak cukup.", {"alternatives": alternatives(rows, sd)})
    c = Checkin(household_id=h.id if h else None, shelter_id=s.id, people=int(people), composition=comp,
                by_user=user_id, request_id=request_id, searchable=bool(searchable),
                head_name_enc=None if h else encrypt(head_name.strip()[:120]), simulation_run=run_key(db))
    db.add(c)
    db.commit()
    db.refresh(c)
    return checkin_dict(c, h, s.name), True


def checkout(db: Session, checkin_id: uuid.UUID, can_access) -> Checkin:
    c = db.get(Checkin, checkin_id)
    if not c or c.simulation_run != run_key(db):
        raise CheckinError(404, "not_found", "Check-in tidak ditemukan.")
    s = db.get(Shelter, c.shelter_id)
    if s and not can_access(s.region_id):
        raise CheckinError(403, "forbidden", "Pengungsian di luar cakupan wilayah akun.")
    if c.checked_out_at is None:
        c.checked_out_at = datetime.now(timezone.utc)
        db.commit()
    return c


def list_checkins(db: Session, can_access, shelter_id: uuid.UUID | None = None, active_only: bool = True,
                  limit: int = 200) -> list[dict]:
    q = select(Checkin, Shelter).join(Shelter, Shelter.id == Checkin.shelter_id).where(
        Checkin.simulation_run == run_key(db))
    if shelter_id:
        q = q.where(Checkin.shelter_id == shelter_id)
    if active_only:
        q = q.where(Checkin.checked_out_at.is_(None))
    out = []
    for c, s in db.execute(q.order_by(Checkin.checked_in_at.desc()).limit(limit)).all():
        if not can_access(s.region_id):
            continue
        h = db.get(Household, c.household_id) if c.household_id else None
        out.append(checkin_dict(c, h, s.name))
    return out


# ---------------- Cari Keluarga (F19) ----------------
def _tokens(s: str) -> list[str]:
    return [t for t in re.split(r"[^a-z0-9]+", s.lower()) if t]


def family_search(db: Session, name: str, region_id: str | None = None, limit: int = 5) -> list[dict]:
    """Hanya check-in aktif yang setuju dicari. Cocok bila SEMUA kata kueri ada utuh di nama.
    Respons hanya nama pengungsian dan sejak kapan; nama orang tidak dikembalikan."""
    want = _tokens(name)
    if not want or sum(len(t) for t in want) < 3:
        return []
    q = (select(Checkin, Shelter).join(Shelter, Shelter.id == Checkin.shelter_id)
         .where(Checkin.checked_out_at.is_(None), Checkin.searchable.is_(True),
                Checkin.simulation_run == run_key(db)))
    if region_id:
        q = q.where(Shelter.region_id.startswith(region_id))
    out = []
    for c, s in db.execute(q).all():
        p = to_shape(s.geom)
        if zones.point_in_active(db, p.y, p.x, bool(run_key(db))):
            continue
        h = db.get(Household, c.household_id) if c.household_id else None
        full = decrypt(h.head_name_enc) if h else (decrypt(c.head_name_enc) if c.head_name_enc else "")
        have = set(_tokens(full.replace("(sintetis)", "")))
        if all(t in have for t in want):
            out.append({"shelter_name": s.name, "shelter_id": str(s.id), "since": iso(c.checked_in_at),
                        "status": f"Aman di {s.name}"})
            if len(out) >= limit:
                break
    return out
