"""Endpoint paparan bangunan (ESTIMASI dari OSM) dan statistik pengungsian ber-differential privacy."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from geoalchemy2.shape import to_shape
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.deps import Principal, ensure_region, require_roles
from app.core.config import get_settings
from app.core.db import get_db
from app.core.envelope import attribution, envelope, iso
from app.core.models import Checkin, Household, Region, Shelter, VulnerablePerson
from app.core.ratelimit import limiter
from app.evac import zones
from app.evac.context import run_key
from app.magma.client import MagmaUnavailable, get_client
from app.magma.service import MagmaService
from app.sains import paparan, privasi
from app.simulation import service as sim

public_router = APIRouter(prefix="/api/public", tags=["sains"])
ops_router = APIRouter(prefix="/api/ops", tags=["sains"])

LABEL_DP = ("Angka publik diberi noise acak (differential privacy) untuk melindungi rumah tangga; "
            "bukan angka pasti. Data warga demo SINTETIS.")


def _cfg(name: str, default: Any) -> Any:
    v = getattr(get_settings(), name, None)
    return default if v is None else v


# ======================= paparan bangunan =======================
def _volcano(code: str) -> dict:
    try:
        v = next((x for x in MagmaService(get_client()).volcanoes().data if x["code"] == code), None)
    except MagmaUnavailable as exc:
        raise HTTPException(503, f"Data gunung belum tersedia: {exc}") from None
    if not v:
        raise HTTPException(404, "Gunung tidak ditemukan")
    return v


def _kecamatan(db: Session) -> list[paparan.Kecamatan]:
    rows = db.execute(select(Region.id, Region.name, func.ST_Y(Region.ref_point), func.ST_X(Region.ref_point))
                      .where(Region.level == "district", Region.ref_point.is_not(None))
                      .order_by(Region.id)).all()
    return [paparan.Kecamatan(r[0], r[1], float(r[2]), float(r[3])) for r in rows]


def _zona(db: Session, code: str, simulated: bool) -> list[paparan.Zona]:
    out = []
    for z in zones.active_zones(db, simulated, code):
        if z.geom is None:
            continue
        out.append(paparan.Zona(str(z.id), z.kind, zones.label_for(z), to_shape(z.geom),
                                {"radius_km": float(z.radius_km) if z.radius_km is not None else None}))
    return out


def _parse_cincin(s: str) -> list[float]:
    try:
        vals = [float(x) for x in s.split(",") if x.strip()]
    except ValueError:
        raise HTTPException(422, "cincin: daftar km dipisah koma, mis. 3,5,7,10,15") from None
    if not vals or len(vals) > 8 or any(not (0 < v <= 50) for v in vals):
        raise HTTPException(422, "cincin: 1–8 radius, masing-masing 0–50 km")
    return vals


@public_router.get("/sains/paparan")
@limiter.limit("20/minute")
def paparan_bangunan(request: Request,
                     volcano: str = Query("MER", min_length=3, max_length=8, pattern=r"^[A-Z]+$"),
                     cincin: str = Query(",".join(f"{r:g}" for r in paparan.CINCIN_BAWAAN_KM), max_length=60,
                                         description="Radius cincin (km) dipisah koma"),
                     ukuran_rt: float | None = Query(None, ge=1.0, le=10.0,
                                                     description="Ukuran rumah tangga rata-rata (asumsi)"),
                     db: Session = Depends(get_db)):
    """Jumlah bangunan OSM dan perkiraan jiwa per cincin radius, zona bahaya aktif, dan kecamatan.

    ESTIMASI dari OpenStreetMap — bukan data resmi; kelengkapan OSM berbeda antar wilayah.
    """
    radii = _parse_cincin(cincin)
    v = _volcano(volcano)
    try:
        idx = paparan.indeks()
    except paparan.DataBangunanTidakTersedia as exc:
        raise HTTPException(503, str(exc)) from None
    if idx.jumlah == 0:
        raise HTTPException(503, "Ekstrak OSM tidak memuat bangunan (building=*). Siapkan ekstrak berisi "
                                 "bangunan lalu isi PAPARAN_OSM_PATH.")
    on = sim.is_enabled(db)
    data = paparan.hitung(
        idx, v, radii, _kecamatan(db), _zona(db, volcano, on),
        ukuran_rt=float(ukuran_rt or _cfg("paparan_ukuran_rumah_tangga", paparan.UKURAN_RT_BAWAAN)),
        kecamatan_maks_km=float(_cfg("paparan_kecamatan_maks_km", paparan.KECAMATAN_MAKS_KM_BAWAAN)))
    attr = attribution(datetime.now(timezone.utc))
    attr["source"] = f"{paparan.ATRIBUSI_OSM}; koordinat gunung: MAGMA Indonesia, PVMBG"
    return envelope(data, attr, on)


# ======================= statistik pengungsian (DP) =======================
def _param() -> dict[str, Any]:
    return {
        "epsilon_rilis": float(_cfg("dp_epsilon_rilis", privasi.EPSILON_RILIS_BAWAAN)),
        "anggaran_harian": float(_cfg("dp_anggaran_harian", privasi.ANGGARAN_HARIAN_BAWAAN)),
        "ttl_s": int(_cfg("dp_rilis_ttl_s", privasi.RILIS_TTL_S_BAWAAN)),
        "k": int(_cfg("dp_k_supresi", privasi.K_SUPRESI_BAWAAN)),
        "batas_jiwa": int(_cfg("dp_batas_jiwa_per_kk", privasi.BATAS_JIWA_PER_KK_BAWAAN)),
        "batas_rentan": int(_cfg("dp_batas_rentan_per_kk", privasi.BATAS_RENTAN_PER_KK_BAWAAN)),
    }


def _dataset(db: Session) -> str:
    run = run_key(db)
    return f"pengungsian:{run}" if run else "pengungsian:nyata"


def _hitung_asli(db: Session, p: dict[str, Any]) -> dict[str, Any]:
    """Angka pasti (RAHASIA, hanya untuk operator) dan versi terjepit yang menjadi masukan mekanisme."""
    run = run_key(db)
    shelters = db.execute(select(Shelter.id, Shelter.name, Shelter.region_id).order_by(Shelter.name)).all()
    rows = db.execute(select(Checkin.shelter_id, func.coalesce(func.sum(Checkin.people), 0),
                             func.coalesce(func.sum(func.least(Checkin.people, p["batas_jiwa"])), 0),
                             func.count())
                      .where(Checkin.checked_out_at.is_(None), Checkin.simulation_run == run)
                      .group_by(Checkin.shelter_id)).all()
    per = {sid: (int(a), int(b), int(c)) for sid, a, b, c in rows}
    districts = db.execute(select(Region.id, Region.name).where(Region.level == "district")
                           .order_by(Region.id)).all()
    per_kk = (select(Household.region_id.label("rid"), func.count(VulnerablePerson.id).label("n"))
              .join(Household, Household.id == VulnerablePerson.household_id)
              .group_by(Household.id, Household.region_id).subquery())
    rentan = {rid: (int(a), int(b)) for rid, a, b in db.execute(
        select(per_kk.c.rid, func.sum(per_kk.c.n), func.sum(func.least(per_kk.c.n, p["batas_rentan"])))
        .group_by(per_kk.c.rid)).all()}
    return {
        "shelters": [{"id": str(sid), "name": name, "region_id": rid, "jiwa": per.get(sid, (0, 0, 0))[0],
                      "jiwa_terjepit": per.get(sid, (0, 0, 0))[1], "kk": per.get(sid, (0, 0, 0))[2]}
                     for sid, name, rid in shelters],
        "districts": [{"region_id": rid, "name": name, "rentan": rentan.get(rid, (0, 0))[0],
                       "rentan_terjepit": rentan.get(rid, (0, 0))[1]} for rid, name in districts],
    }


def _buat_rilis(asli: dict[str, Any], p: dict[str, Any], rng: privasi.Rng | None = None) -> dict[str, Any]:
    eps_s = eps_r = p["epsilon_rilis"] / 2
    sh = privasi.rilis_hitungan({s["id"]: s["jiwa_terjepit"] for s in asli["shelters"]}, eps_s, p["batas_jiwa"],
                                p["k"], rng)
    rt = privasi.rilis_hitungan({d["region_id"]: d["rentan_terjepit"] for d in asli["districts"]}, eps_r,
                                p["batas_rentan"], p["k"], rng)
    kec: dict[str, int] = {}
    for s in asli["shelters"]:                       # pasca-proses dari angka ternoise -> tanpa biaya ε
        kec[s["region_id"]] = kec.get(s["region_id"], 0) + sh[s["id"]]["mentah"]
    return {
        "id": uuid.uuid4().hex[:12], "dibuat": iso(datetime.now(timezone.utc)),
        "epsilon": {"total": p["epsilon_rilis"], "jiwa_per_pengungsian": eps_s, "rentan_per_kecamatan": eps_r},
        "sensitivitas": {"jiwa_per_pengungsian": p["batas_jiwa"], "rentan_per_kecamatan": p["batas_rentan"]},
        "k": p["k"],
        "pengungsian": {k: v["tampil"] for k, v in sh.items()},
        "rentan": {k: v["tampil"] for k, v in rt.items()},
        "pengungsi_kecamatan": {k: privasi.pasca_proses(v, p["k"]) for k, v in kec.items()},
    }


def rilis_publik(db: Session, p: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Rilis aktif (cache) atau rilis baru yang memotong anggaran. Mengembalikan (rilis, baru)."""
    ds = _dataset(db)
    cached = privasi.ambil_rilis(ds)
    if cached:
        return cached, False
    privasi.potong(ds, p["epsilon_rilis"], p["anggaran_harian"])      # AnggaranHabis bila tidak cukup
    rilis = _buat_rilis(_hitung_asli(db, p), p)
    privasi.simpan_rilis(ds, rilis, p["ttl_s"])
    return rilis, True


def _anggaran(db: Session, p: dict[str, Any]) -> dict[str, Any]:
    ds = _dataset(db)
    return {"dataset": ds, "harian": p["anggaran_harian"], "terpakai": round(privasi.terpakai(ds), 6),
            "sisa": privasi.sisa(ds, p["anggaran_harian"]), "epsilon_per_rilis": p["epsilon_rilis"],
            "rilis_ttl_s": p["ttl_s"], "zona_waktu_hari": "WIB"}


def _metode(p: dict[str, Any]) -> list[str]:
    return [
        "Mekanisme geometrik dua sisi (Laplace diskret) per sel; unit privasi = satu rumah tangga (check-in/KK).",
        f"Kontribusi per KK dijepit: jiwa ≤ {p['batas_jiwa']}, orang rentan ≤ {p['batas_rentan']}.",
        f"Nilai ternoise < {p['k']} ditampilkan '<{p['k']}'. Total kecamatan = jumlah angka ternoise pengungsian.",
        "Rilis yang sama dipakai ulang selama masa berlakunya; anggaran ε dihitung per hari (WIB).",
    ]


@public_router.get("/statistik/pengungsian")
@limiter.limit("20/minute")
def statistik_publik(request: Request, db: Session = Depends(get_db)):
    """Jumlah pengungsi per pengungsian & kecamatan, dan warga rentan per kecamatan (ber-noise DP)."""
    p = _param()
    try:
        rilis, _ = rilis_publik(db, p)
    except privasi.AnggaranHabis as exc:
        raise HTTPException(429, f"{exc} Rilis berikutnya tersedia besok.") from None
    on = sim.is_enabled(db)
    shelters = db.execute(select(Shelter.id, Shelter.name, Shelter.region_id).order_by(Shelter.name)).all()
    districts = db.execute(select(Region.id, Region.name).where(Region.level == "district")
                           .order_by(Region.id)).all()
    data = {
        "label": LABEL_DP,
        "rilis": {k: rilis[k] for k in ("id", "dibuat", "epsilon", "sensitivitas", "k")},
        "pengungsian": [{"id": str(sid), "name": n, "region_id": rid, "pengungsi": rilis["pengungsian"].get(str(sid))}
                        for sid, n, rid in shelters],
        "kecamatan": [{"region_id": rid, "name": n, "pengungsi": rilis["pengungsi_kecamatan"].get(rid),
                       "warga_rentan_terdata": rilis["rentan"].get(rid)} for rid, n in districts],
        "anggaran": {k: v for k, v in _anggaran(db, p).items() if k != "dataset"},
        "metode": _metode(p),
    }
    attr = attribution(datetime.now(timezone.utc))
    attr["source"] = "Gethok Tular (data check-in pengungsian; demo sintetis)"
    return envelope(data, attr, on)


@ops_router.get("/statistik/pengungsian")
def statistik_operator(region: str | None = Query(None, max_length=16, pattern=r"^[0-9]+$"),
                       db: Session = Depends(get_db),
                       user: Principal = Depends(require_roles("bpbd", "admin"))):
    """Angka PASTI berdampingan dengan angka publik ber-noise, untuk perbandingan, plus sisa anggaran ε."""
    if region:
        ensure_region(user, region)
    p = _param()
    asli = _hitung_asli(db, p)
    try:
        rilis, baru = rilis_publik(db, p)
        galat = None
    except privasi.AnggaranHabis as exc:
        rilis, baru, galat = None, False, str(exc)

    def ok(rid: str) -> bool:
        return user.can_access_region(rid) and (not region or rid.startswith(region))

    pub = rilis or {}
    data = {
        "peringatan": "Angka PASTI bersifat rahasia: jangan dibagikan ke publik. Bagikan kolom 'publik'.",
        "pengungsian": [{**s, "publik": (pub.get("pengungsian") or {}).get(s["id"])}
                        for s in asli["shelters"] if ok(s["region_id"])],
        "kecamatan": [{**d, "pengungsi": sum(s["jiwa"] for s in asli["shelters"] if s["region_id"] == d["region_id"]),
                       "publik": {"pengungsi": (pub.get("pengungsi_kecamatan") or {}).get(d["region_id"]),
                                  "warga_rentan_terdata": (pub.get("rentan") or {}).get(d["region_id"])}}
                      for d in asli["districts"] if ok(d["region_id"])],
        "rilis": {k: pub[k] for k in ("id", "dibuat", "epsilon", "sensitivitas", "k")} if rilis else None,
        "rilis_baru_dibuat": baru,
        "galat_rilis": galat,
        "anggaran": _anggaran(db, p),
        "simpangan_baku_noise": {
            "jiwa_per_pengungsian": round(privasi.varians_geometrik(p["epsilon_rilis"] / 2, p["batas_jiwa"]) ** 0.5, 2),
            "rentan_per_kecamatan": round(privasi.varians_geometrik(p["epsilon_rilis"] / 2, p["batas_rentan"]) ** 0.5,
                                          2)},
        "metode": _metode(p),
    }
    return envelope(data, None, sim.is_enabled(db))
