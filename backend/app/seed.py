"""Isi data sintetis wilayah demo + akun demo.  Jalankan: python -m app.seed

Password akun demo diambil dari env SEED_DEMO_PASSWORD (tidak pernah ditulis di repo).
"""
from __future__ import annotations

import json
import os
import sys

from geoalchemy2.shape import from_shape
from shapely.geometry import Point
from sqlalchemy import select

from app.auth.security import hash_password
from app.core.config import BACKEND_DIR, get_settings
from app.core.db import session_scope
from app.core.models import Region, Shelter, User

SEED = BACKEND_DIR / "seed"


def seed_dir():
    """SEED_DIR: folder data wilayah sendiri (BPBD lain); bawaan data demo Merapi."""
    return get_settings().seed_dir or SEED


def _load(name: str) -> dict:
    return json.loads((seed_dir() / name).read_text(encoding="utf-8"))


def seed_regions(db) -> int:
    d = _load("regions_demo.json")
    n = 0
    for p in d["provinces"]:
        db.merge(Region(id=p["id"], level="province", parent_id=None, name=p["name"]))
        n += 1
    for c in d["cities"]:
        db.merge(Region(id=c["id"], level="city", parent_id=c["parent_id"], name=c["name"]))
        n += 1
    for k in d["districts"]:
        lat, lng = k["ref"]
        existing = db.get(Region, k["id"])
        r = existing or Region(id=k["id"])
        r.level, r.parent_id, r.name = "district", k["parent_id"], k["name"]
        r.ref_point = from_shape(Point(lng, lat), srid=4326)
        db.add(r)
        n += 1
    return n


def seed_shelters(db) -> int:
    n = 0
    for s in _load("shelters_demo.json")["shelters"]:
        if db.scalar(select(Shelter).where(Shelter.name == s["name"])):
            continue
        db.add(Shelter(name=s["name"], region_id=s["region_id"], capacity=s["capacity"],
                       geom=from_shape(Point(s["lng"], s["lat"]), srid=4326), facilities=s.get("facilities", {}),
                       is_assembly_point=s.get("is_assembly_point", False)))
        n += 1
    return n


def seed_users(db) -> int:
    pw = get_settings().seed_demo_password or os.environ.get("SEED_DEMO_PASSWORD", "")
    # Akun juri berperan admin; kata sandinya terpisah supaya juri tidak memegang sandi akun lain.
    pw_juri = get_settings().seed_juri_password or os.environ.get("SEED_JURI_PASSWORD", "")
    # Panitia meminta sandi juri yang mudah diketik di formulir, jadi batasnya 8 karakter.
    if len(pw_juri) < 8:
        if pw_juri:
            print("SEED_JURI_PASSWORD kurang dari 8 karakter; akun juri memakai SEED_DEMO_PASSWORD.", file=sys.stderr)
        pw_juri = pw
    if len(pw) < 12:
        print("SEED_DEMO_PASSWORD belum diisi (min. 12 karakter); akun demo selain juri dilewati.", file=sys.stderr)
    n = 0
    for u in _load("users_demo.json")["users"]:
        juri = u["username"] == "juri_id"
        sandi = pw_juri if juri else pw
        if len(sandi) < (8 if juri else 12) or db.scalar(select(User).where(User.username == u["username"])):
            continue
        db.add(User(username=u["username"], role=u["role"], region_scope=u["region_scope"],
                    password_hash=hash_password(sandi), failed_logins=0))
        n += 1
    return n


def main() -> None:
    with session_scope() as db:
        r = seed_regions(db)
        db.flush()
        s = seed_shelters(db)
        u = seed_users(db)
        from app.evac.seed_demo import seed_households
        h = seed_households(db)
    print(f"seed: {r} wilayah, {s} pengungsian, {u} akun, {h} KK sintetis")
    if "--hazards" in sys.argv:
        from app.magma.poller import refresh_region_hazards
        print(f"hazard titik referensi: {refresh_region_hazards()} kecamatan")


if __name__ == "__main__":
    main()
