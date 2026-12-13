"""Zona bahaya (PRD F06).

Sumber utama: poligon resmi Zona Rekomendasi Gunungapi (`pmbgi:ga_rek`) lewat SATU GetFeatureInfo di titik
puncak per gunung, cache 24 jam. Tidak ada tarik tile dan tidak ada pemindaian grid.

Zona kerja (radius/sektor dari parser VAR, atau gambar manual) selalu berstatus `draf` sampai operator
`bpbd`/`admin` menyetujuinya, dan selalu berlabel "bukan peta resmi". Zona resmi tidak pernah diganti.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone

from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import Point, shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.envelope import iso
from app.core.models import Alert, HazardZone, Region
from app.evac import geo
from app.evac.context import run_key
from app.evac.parser import ParsedZone, describe, parse
from app.magma.client import MagmaUnavailable, get_client
from app.magma.service import MagmaService, norm_name

log = logging.getLogger("evac.zones")

WMS_PATH = "/api/public/geohazard/map-layer/wms"
OFFICIAL_TTL_S = 86400
WIB = timezone(timedelta(hours=7))
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
WORK_KINDS = ("radius", "sector", "manual")


# ---------------- format ----------------
def fmt_date(value: str | None) -> str:
    """'2024-01-16Z' -> '16 Jan 2024'."""
    if not value:
        return "tanggal tidak tercantum"
    try:
        d = datetime.fromisoformat(value.rstrip("Z")[:10])
    except ValueError:
        return value
    return f"{d.day} {BULAN[d.month - 1]} {d.year}"


def fmt_wib(dt: datetime | None) -> str:
    if dt is None:
        return "waktu tidak tercantum"
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    w = dt.astimezone(WIB)
    return f"{w:%d/%m/%Y %H.%M} WIB"


def label_for(z: HazardZone) -> str:
    if z.kind == "official_rek":
        return f"Zona Rekomendasi PVMBG per {fmt_date((z.official_props or {}).get('TIM'))}"
    if z.kind == "manual":
        return "Zona kerja operator (digambar manual), bukan peta resmi"
    when = (z.meta or {}).get("source_issued_at_wib") or "waktu tidak tercantum"
    sim = "[SIMULASI] " if z.simulated else ""
    return f"{sim}Zona kerja operator, turunan dari rekomendasi VAR {when}, bukan peta resmi"


def zone_dict(z: HazardZone) -> dict:
    g = to_shape(z.geom) if z.geom is not None else None
    return {
        "id": str(z.id), "volcano_code": z.volcano_code, "kind": z.kind, "status": z.status,
        "label": label_for(z), "official_props": z.official_props, "source_sentence": z.source_sentence,
        "source_issued_at": (z.meta or {}).get("source_issued_at"),
        "radius_km": float(z.radius_km) if z.radius_km is not None else None,
        "directions": (z.meta or {}).get("directions"), "rivers": (z.meta or {}).get("rivers", []),
        "geometry": geo.geojson(g) if g is not None else None,
        "created_at": iso(z.created_at), "approved_at": iso(z.approved_at), "simulated": z.simulated,
    }


# ---------------- zona resmi ga_rek ----------------
def getfeatureinfo_params(lat: float, lng: float, d: float = 0.01) -> dict[str, str]:
    """GetFeatureInfo WMS 1.1.1 di satu titik (piksel tengah kotak 101x101)."""
    return {
        "service": "WMS", "version": "1.1.1", "request": "GetFeatureInfo",
        "layers": "pmbgi:ga_rek", "query_layers": "pmbgi:ga_rek", "styles": "",
        "info_format": "application/json", "srs": "EPSG:4326",
        "bbox": f"{lng - d:.4f},{lat - d:.4f},{lng + d:.4f},{lat + d:.4f}",
        "width": "101", "height": "101", "x": "50", "y": "50", "feature_count": "5",
    }


def ga_rek_features(lat: float, lng: float) -> list[dict]:
    """Fitur ga_rek yang memuat titik (lat, lng). Cache 24 jam per titik bulat 3 desimal."""
    lat, lng = round(lat, 3), round(lng, 3)
    res = get_client().get(WMS_PATH, getfeatureinfo_params(lat, lng), ttl_s=OFFICIAL_TTL_S)
    feats = (res.payload or {}).get("features") or []
    p = Point(lng, lat)
    hit = [f for f in feats if f.get("geometry") and shape(f["geometry"]).buffer(0.002).contains(p)]
    return hit


def official_zone(db: Session, code: str) -> HazardZone | None:
    return db.scalars(select(HazardZone).where(HazardZone.volcano_code == code, HazardZone.kind == "official_rek",
                                               HazardZone.status == "disetujui")
                      .order_by(HazardZone.created_at.desc()).limit(1)).first()


def refresh_official(db: Session, volcano: dict) -> HazardZone | None:
    """Ambil/segarkan zona resmi satu gunung. `volcano` = item MagmaService.volcanoes()."""
    code = volcano["code"]
    try:
        feats = ga_rek_features(float(volcano["lat"]), float(volcano["lng"]))
    except MagmaUnavailable as exc:
        log.warning("ga_rek %s tidak tersedia: %s", code, exc)
        return official_zone(db, code)
    want = norm_name(volcano["name"])
    feats.sort(key=lambda f: norm_name(f.get("properties", {}).get("NAMOBJ")) != want)
    if not feats:
        return official_zone(db, code)
    f = feats[0]
    props = {k: v for k, v in (f.get("properties") or {}).items()}
    geom = geo.as_multi(shape(f["geometry"]))
    cur = official_zone(db, code)
    from app.evac.progress import ensure_current
    ensure_current(db, code)
    fid = f.get("id")
    if cur and (cur.meta or {}).get("feature_id") == fid and (cur.official_props or {}).get("TIM") == props.get("TIM"):
        cur.official_props = props
        cur.geom = from_shape(geom, srid=4326)
        cur.meta = {**(cur.meta or {}), "fetched_at": iso(datetime.now(timezone.utc))}
        db.flush()
        ensure_current(db, code)
        return cur
    if cur:
        cur.status = "kedaluwarsa"
    radum = props.get("RADUM")
    z = HazardZone(volcano_code=code, kind="official_rek", status="disetujui", official_props=props,
                   geom=from_shape(geom, srid=4326), source_sentence=props.get("REKOM"), simulated=False,
                   radius_km=(float(radum) / 1000.0) if isinstance(radum, (int, float)) else None,
                   approved_at=datetime.now(timezone.utc),
                   meta={"feature_id": fid, "fetched_at": iso(datetime.now(timezone.utc)),
                         "source": "WMS pmbgi:ga_rek (GetFeatureInfo)"})
    db.add(z)
    db.flush()
    ensure_current(db, code)
    return z


def relevant_volcanoes(db: Session) -> list[dict]:
    """Gunung yang zonanya dibutuhkan: disebut my-location di kecamatan terdaftar, atau punya zona kerja."""
    vs = MagmaService(get_client()).volcanoes().data
    names = set()
    for r in db.scalars(select(Region).where(Region.level == "district")).all():
        n = norm_name(((r.hazard or {}).get("volcano") or {}).get("namobj"))
        if n:
            names.add(n)
    codes = set(db.scalars(select(HazardZone.volcano_code).where(HazardZone.kind != "official_rek")).all())
    return [v for v in vs if norm_name(v["name"]) in names or v["code"] in codes]


def refresh_all(db: Session) -> int:
    n = 0
    for v in relevant_volcanoes(db):
        if refresh_official(db, v) is not None:
            n += 1
    db.commit()
    return n


def ensure_official(db: Session, code: str) -> HazardZone | None:
    z = official_zone(db, code)
    fetched = (z.meta or {}).get("fetched_at") if z else None
    if z and fetched and datetime.now(timezone.utc) - datetime.fromisoformat(fetched.replace("Z", "+00:00")) \
            < timedelta(seconds=OFFICIAL_TTL_S):
        return z
    try:
        v = next((x for x in MagmaService(get_client()).volcanoes().data if x["code"] == code), None)
    except MagmaUnavailable:
        return z
    if not v:
        return z
    z = refresh_official(db, v)
    db.commit()
    return z


# ---------------- pembanding VAR ----------------
def latest_recommendation(db: Session, code: str, simulated: bool) -> dict | None:
    """Rekomendasi VAR terbaru: dari alert simulasi saat latihan, atau dari MAGMA (cache) saat normal."""
    if simulated:
        a = db.scalars(select(Alert).where(Alert.source_type == "VAR", Alert.volcano_code == code,
                                           Alert.simulated.is_(True),
                                           Alert.source_id.startswith("SIM-" + run_key(db) + "-"))
                       .order_by(Alert.detected_at.desc()).limit(1)).first()
        if a:
            return {"text": (a.meta or {}).get("recommendation") or a.text_verbatim,
                    "issued_at": a.source_issued_at or a.detected_at, "alert_id": str(a.id), "simulated": True}
    try:
        report = MagmaService(get_client()).var_latest_for(code)
        var = report.data if not report.stale else None
    except MagmaUnavailable:
        var = None
    if not var:
        return None
    lap = var.get("laporan_terakhir") or {}
    from app.alerts.normalize import var_issued
    try:
        issued = var_issued(lap["noticenumber"], "WIB") if lap.get("noticenumber") else None
    except (ValueError, TypeError):
        issued = None
    return {"text": lap.get("rekomendasi"), "issued_at": issued, "noticenumber": lap.get("noticenumber"),
            "alert_id": None, "simulated": False}


def compare(db: Session, code: str, simulated: bool = False) -> dict | None:
    """Peringatan bila radius VAR terbaru berbeda dengan RADUM zona resmi (kedua teks verbatim)."""
    z = official_zone(db, code)
    rec = latest_recommendation(db, code, simulated)
    if not z or not rec or not rec.get("text"):
        return None
    var_r = parse(rec["text"]).max_radius_km
    zone_r = float(z.radius_km) if z.radius_km is not None else None
    if var_r is None or zone_r is None or abs(var_r - zone_r) < 0.05:
        return None
    return {
        "var_radius_km": var_r, "zone_radius_km": zone_r,
        "message": f"Rekomendasi terbaru (VAR {fmt_wib(rec['issued_at'])}) berbeda dengan zona di peta. "
                   "Ikuti rekomendasi terbaru.",
        "var_text": rec["text"], "zone_text": (z.official_props or {}).get("REKOM"),
        "var_issued_at": iso(rec["issued_at"]), "zone_date": (z.official_props or {}).get("TIM"),
        "simulated": rec.get("simulated", False),
    }


# ---------------- zona kerja dari parser ----------------
def _work_geom(v: dict, p: ParsedZone) -> BaseGeometry:
    lat, lng = float(v["lat"]), float(v["lng"])
    if p.kind == "radius":
        return geo.circle(lat, lng, p.radius_km)
    return geo.sector(lat, lng, p.radius_km, p.from_deg or 0.0, p.to_deg or 0.0)


def suggest_from_alert(db: Session, alert: Alert, user_id: uuid.UUID | None = None,
                       only_if_wider: bool = False) -> list[HazardZone]:
    """Buat draf zona kerja dari rekomendasi alert VAR. Idempoten per (alert, bentuk)."""
    if alert.source_type != "VAR" or not alert.volcano_code:
        return []
    text = (alert.meta or {}).get("recommendation") or alert.text_verbatim
    res = parse(text)
    if not res.zones:
        return []
    off = official_zone(db, alert.volcano_code)
    if only_if_wider:
        zr = float(off.radius_km) if off and off.radius_km is not None else None
        if res.max_radius_km is None or (zr is not None and res.max_radius_km <= zr + 0.05):
            return []
    try:
        v = next((x for x in MagmaService(get_client()).volcanoes().data if x["code"] == alert.volcano_code), None)
    except MagmaUnavailable:
        v = None
    if not v:
        return []
    existing = db.scalars(select(HazardZone).where(HazardZone.source_alert_id == alert.id)).all()
    have = {(z.kind, float(z.radius_km or 0), (z.meta or {}).get("from_deg")) for z in existing}
    issued = alert.source_issued_at or alert.detected_at
    out: list[HazardZone] = []
    for p in res.zones:
        key = (p.kind, round(p.radius_km, 2), p.from_deg)
        if key in have:
            continue
        have.add(key)
        z = HazardZone(volcano_code=alert.volcano_code, kind=p.kind, status="draf",
                       geom=from_shape(geo.as_multi(_work_geom(v, p)), srid=4326), source_alert_id=alert.id,
                       source_sentence=p.sentence, simulated=alert.simulated, radius_km=p.radius_km,
                       created_by=user_id,
                       meta={"source_issued_at": iso(issued), "source_issued_at_wib": fmt_wib(issued),
                             "simulation_run": run_key(db) if alert.simulated else "",
                             "directions": p.directions, "from_deg": p.from_deg, "to_deg": p.to_deg,
                             "summary": describe(p), "rivers": p.rivers or res.rivers,
                             "needs_manual": res.needs_manual})
        db.add(z)
        out.append(z)
    db.flush()
    return out


def on_new_alerts(db: Session, alerts: list[Alert]) -> int:
    """Dipanggil setelah ingest: VAR yang radiusnya lebih luas dari zona resmi -> draf otomatis."""
    n = 0
    for a in alerts:
        if a.source_type == "VAR" and a.volcano_code:
            ensure_official(db, a.volcano_code)
            n += len(suggest_from_alert(db, a, only_if_wider=True))
    if n:
        db.commit()
        from app.evac.events import zones_changed
        zones_changed(db, reason="draf zona kerja baru")
    return n


def create_manual(db: Session, volcano_code: str, geometry: dict, note: str | None, user_id: uuid.UUID,
                  simulated: bool) -> HazardZone:
    g = shape(geometry)
    if not g.is_valid or g.is_empty or g.geom_type not in ("Polygon", "MultiPolygon"):
        raise ValueError("geometri harus Polygon/MultiPolygon yang sah")
    minx, miny, maxx, maxy = g.bounds
    if not (95 <= minx and maxx <= 141 and -11 <= miny and maxy <= 6):
        raise ValueError("geometri di luar wilayah Indonesia")
    if (maxx - minx) > 1.0 or (maxy - miny) > 1.0:
        raise ValueError("zona manual terlalu luas (maks. ±100 km)")
    z = HazardZone(volcano_code=volcano_code, kind="manual", status="draf", simulated=simulated,
                   geom=from_shape(geo.as_multi(g), srid=4326), source_sentence=None, created_by=user_id,
                   meta={"note": (note or "")[:500], "simulation_run": run_key(db) if simulated else ""})
    db.add(z)
    db.flush()
    return z


# ---------------- zona aktif (dipakai rute, pengungsian, pencocok) ----------------
def visible_in_context(db: Session, zone: HazardZone, simulated: bool) -> bool:
    if not zone.simulated:
        return True
    if not simulated:
        return False
    run = run_key(db)
    marker = (zone.meta or {}).get("simulation_run")
    if marker:
        return marker == run
    alert = db.get(Alert, zone.source_alert_id) if zone.source_alert_id else None
    return bool(alert and alert.source_id.startswith("SIM-" + run + "-"))


def active_zones(db: Session, simulated: bool, volcano_code: str | None = None) -> list[HazardZone]:
    q = select(HazardZone).where(HazardZone.status == "disetujui")
    if volcano_code:
        q = q.where(HazardZone.volcano_code == volcano_code)
    rows = db.scalars(q).all()
    return [z for z in rows if visible_in_context(db, z, simulated)]


def active_union(db: Session, simulated: bool, volcano_code: str | None = None) -> BaseGeometry | None:
    gs = [to_shape(z.geom) for z in active_zones(db, simulated, volcano_code) if z.geom is not None]
    return unary_union(gs) if gs else None


def point_in_active(db: Session, lat: float, lng: float, simulated: bool) -> bool:
    u = active_union(db, simulated)
    return bool(u is not None and u.contains(Point(lng, lat)))
