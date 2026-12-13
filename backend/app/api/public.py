"""Endpoint publik tanpa login (PRD 11.1) milik modul core/magma/alerts."""

import asyncio
import io
import json
import uuid
from datetime import datetime, timezone
from math import isfinite

import segno
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from geoalchemy2.shape import to_shape
from pydantic import BaseModel, Field, model_validator
from shapely.geometry import mapping
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.alerts import feeds
from app.alerts import verify as verify_mod
from app.alerts.push import broker, topic_for
from app.alerts.service import public_alert
from app.alerts.signer import public_key_b64
from app.core.config import get_settings
from app.core.db import get_db
from app.core.envelope import STALE_AFTER_S, attribution, envelope, iso
from app.core.kv import get_kv
from app.core.models import Alert, AlertTarget, Checkin, HazardZone, Region, Shelter, TransparencyLog
from app.core.ratelimit import limiter
from app.evac.context import run_key
from app.magma.client import MagmaUnavailable, get_client
from app.magma.service import MagmaService, norm_name
from app.simulation import service as sim

router = APIRouter(prefix="/api/public", tags=["publik"])
INDONESIA = {"lat": (-11.0, 6.0), "lng": (95.0, 141.0)}
POLL_INTERVAL = {"status": 300, "var": 600, "ven": 120, "vona": 120, "eq": 120, "gm": 300}


def svc() -> MagmaService:
    return MagmaService(get_client())


def _unavailable(exc: Exception):
    raise HTTPException(503, f"Data MAGMA belum tersedia: {exc}")


def last_ok(kind: str) -> datetime | None:
    v = get_kv().get(f"poll:last_ok:{kind}")
    return datetime.fromtimestamp(float(v), tz=timezone.utc) if v else None


# ---------------- status sistem ----------------
@router.get("/health")
def health():
    kv = get_kv()
    degraded = kv.get("magma:degraded")
    now = datetime.now(timezone.utc)
    lag = {}
    stale = False
    for kind, every in POLL_INTERVAL.items():
        t = last_ok(kind)
        lag[kind] = None if t is None else round((now - t).total_seconds())
        if get_settings().scheduler_enabled and (t is None or (now - t).total_seconds() > 2 * every + 60):
            stale = True
    status = "degraded" if degraded else ("stale" if stale else "ok")
    return {"status": status, "reason": degraded, "magma_mode": get_settings().magma_mode,
            "seconds_since_poll": lag, "time": now.isoformat()}


# ---------------- gunung api (F02) ----------------
@router.get("/volcanoes")
def volcanoes():
    try:
        f = svc().volcanoes()
    except MagmaUnavailable as exc:
        _unavailable(exc)
    return envelope(f.data, f.attribution())


@router.get("/volcanoes/{code}")
def volcano_detail(code: str, db: Session = Depends(get_db)):
    code = code.upper()
    if not code.isalnum() or len(code) > 5:
        raise HTTPException(422, "kode gunung tidak sah")
    s = svc()
    try:
        vs = s.volcanoes()
        var = s.var_latest_for(code)
        ven = s.ven_latest()
        vona = s.vona_latest()
    except MagmaUnavailable as exc:
        _unavailable(exc)
    v = next((x for x in vs.data if x["code"] == code), None)
    if not v:
        raise HTTPException(404, "gunung tidak ditemukan")
    recent = db.scalars(select(Alert).where(Alert.volcano_code == code, Alert.simulated.is_(False))
                        .order_by(Alert.detected_at.desc()).limit(10)).all()
    ven_report = ven.data.get("data")
    vona_report = vona.data.get("data")
    data = {
        **v,
        "var_latest": var.data,                                   # verbatim dari MAGMA
        "ven_latest": ven_report if ven_report and ven_report.get("code_ga") == code else None,
        "vona_latest": vona_report if vona_report and vona_report.get("code_id") == code else None,
        "recent_alerts": [public_alert(a) for a in recent],
        **_zone_fields(db, code),
    }
    attr = vs.attribution()
    reports = (("var_latest", var), ("ven_latest", ven), ("vona_latest", vona))
    stale_reports = [result.fetched_at for key, result in reports if data[key] and result.stale]
    if stale_reports:
        if attr["stale"]:
            stale_reports.append(vs.fetched_at)
        attr.update(stale=True, fetched_at=iso(min(stale_reports)))
    return envelope(data, attr)


def _zone_fields(db: Session, code: str, simulated: bool = False) -> dict:
    """F06: zona resmi ga_rek (cache 24 jam) + peringatan bila radius VAR terbaru berbeda."""
    try:
        from app.evac import zones
        z = zones.ensure_official(db, code)
        return {"official_zone": z.official_props if z else None,
                "official_zone_geometry": zones.zone_dict(z)["geometry"] if z else None,
                "official_zone_label": zones.label_for(z) if z else None,
                "zone_mismatch": zones.compare(db, code, simulated=simulated)}
    except Exception:  # noqa: BLE001 - detail gunung tetap tampil walau zona gagal diambil
        return {"official_zone": None, "official_zone_geometry": None, "official_zone_label": None,
                "zone_mismatch": None}


# ---------------- proksi layer peta resmi (F06) ----------------
_WMS_PATH = "/api/public/geohazard/map-layer/wms"
_WMS_BOLEH = {"GetMap", "GetLegendGraphic"}
_WMS_PARAMS = {"service", "version", "request", "layers", "layer", "styles", "format",
               "transparent", "srs", "width", "height", "tiled", "bbox"}
# Zona rekomendasi berubah mengikuti status gunung. Layer lain memakai cache 24 jam.
_WMS_SEGAR_S = {"pmbgi:ga_rek": 3600}
_WMS_SEGAR_LAIN_S = 86400


def _wms_params(request: Request) -> dict[str, str]:
    params: dict[str, str] = {}
    for key, value in request.query_params.multi_items():
        key = key.lower()
        if key not in _WMS_PARAMS or key in params or len(value) > 128:
            raise HTTPException(400, "Parameter WMS tidak didukung.")
        params[key] = value

    req = params.get("request")
    if req not in _WMS_BOLEH:
        raise HTTPException(400, "Hanya GetMap dan GetLegendGraphic")
    if params.get("format", "image/png") != "image/png":
        raise HTTPException(400, "Format hanya image/png")
    fixed = {"service": "WMS", "version": "1.1.1", "styles": "", "srs": "EPSG:3857", "tiled": "true"}
    if any(key in params and params[key] != value for key, value in fixed.items()):
        raise HTTPException(400, "Pengaturan gambar WMS tidak didukung.")
    if params.get("transparent", "true") not in {"true", "false"}:
        raise HTTPException(400, "Nilai transparent tidak sah.")
    for key in ("width", "height"):
        value = params.get(key, "256")
        if not value.isascii() or not value.isdigit() or len(value) > 3 or not 1 <= int(value) <= 512:
            raise HTTPException(400, "Ukuran gambar 1-512 piksel")
    if req == "GetMap":
        if "layer" in params or not all(params.get("layers", "").split(",")):
            raise HTTPException(400, "GetMap membutuhkan parameter layers yang sah.")
        try:
            bbox = [float(value) for value in params.get("bbox", "").split(",")]
            left, bottom, right, top = bbox
        except ValueError as exc:
            raise HTTPException(400, "Batas area peta tidak sah.") from exc
        if not all(isfinite(value) and abs(value) <= 20037509 for value in bbox) or not (left < right and bottom < top):
            raise HTTPException(400, "Batas area peta tidak sah.")
    elif not params.get("layer") or "," in params["layer"] or "layers" in params or "bbox" in params:
        raise HTTPException(400, "Legenda hanya menerima satu layer tanpa batas area.")
    return params


@router.get("/peta/wms")
@limiter.limit("240/minute")
def peta_wms(request: Request):
    """Gambar layer WMS resmi lewat server kita: browser tidak memanggil MAGMA langsung (CORS, kuota, cache)."""
    from app.magma.whitelist import EndpointNotAllowed

    params = _wms_params(request)
    layer = params.get("layers") or params["layer"]
    segar = min(_WMS_SEGAR_S.get(name, _WMS_SEGAR_LAIN_S) for name in layer.split(","))
    try:
        image = get_client().get_image(_WMS_PATH, params, ttl_s=segar)
    except EndpointNotAllowed as exc:
        raise HTTPException(400, str(exc)) from exc
    except MagmaUnavailable as exc:
        _unavailable(exc)
    if image.stale and params["request"] == "GetLegendGraphic":
        raise HTTPException(503, "Gambar legenda terdahulu sudah kedaluwarsa.")
    return Response(image.content, media_type=image.media_type, headers={
        "Cache-Control": "no-store" if image.stale else "no-cache",
        "X-Sumber": "MAGMA Indonesia, PVMBG",
        "X-Data-Basi": "1" if image.stale else "0",
        "X-Data-Diambil": image.fetched_at.isoformat(),
    })


# ---------------- lokasi (F03) ----------------
@router.get("/location-check")
def location_check(lat: float = Query(..., ge=-11, le=6), lng: float = Query(..., ge=95, le=141),
                   db: Session = Depends(get_db)):
    try:
        f = svc().my_location(lat, lng)
    except MagmaUnavailable as exc:
        _unavailable(exc)
    hz = f.data or {}
    vname = norm_name(((hz.get("volcano") or {}).get("namobj")))
    related = []
    if vname:
        rows = db.scalars(select(Alert).where(Alert.simulated.is_(False), Alert.volcano_code.is_not(None))
                          .order_by(Alert.detected_at.desc()).limit(200)).all()
        related = [public_alert(a) for a in rows if norm_name((a.meta or {}).get("volcano_name")) == vname][:5]
    data = {"rounded": {"lat": round(lat, 3), "lng": round(lng, 3)}, "hazard": hz, "related_alerts": related}
    return envelope(data, f.attribution(stale_after_s=86400 + STALE_AFTER_S))


# ---------------- wilayah (F03/F05) ----------------
def _area(fn, *args):
    try:
        f = fn(*args)
    except MagmaUnavailable as exc:
        _unavailable(exc)
    return envelope(f.data.get("data", f.data), f.attribution(stale_after_s=8 * 86400))


def _digits(x: str, n: int) -> str:
    if not x.isdigit() or len(x) > n:
        raise HTTPException(422, "id wilayah tidak sah")
    return x


@router.get("/regions/provinces")
def provinces():
    return _area(svc().provinces)


@router.get("/regions/provinces/{province_id}/cities")
def cities(province_id: str):
    return _area(svc().cities, _digits(province_id, 2))


@router.get("/regions/cities/{city_id}/districts")
def districts(city_id: str):
    return _area(svc().districts, _digits(city_id, 4))


@router.get("/regions/demo")
def demo_regions(db: Session = Depends(get_db)):
    """Kecamatan yang punya titik referensi di server ini (bisa berlangganan dengan pencocokan penuh)."""
    rows = db.scalars(select(Region).where(Region.level == "district").order_by(Region.id)).all()
    out = []
    for r in rows:
        p = to_shape(r.ref_point) if r.ref_point is not None else None
        out.append({"id": r.id, "name": r.name, "city_id": r.parent_id,
                    "ref_point": {"lat": p.y, "lng": p.x} if p else None,
                    "volcano_zone": ((r.hazard or {}).get("volcano") or {}).get("namobj")})
    return envelope(out, None)


# ---------------- kabar (F04) ----------------
def _alerts(db: Session, simulated: bool, region_id: str | None, limit: int) -> list[dict]:
    q = select(Alert).where(Alert.simulated.is_(simulated))
    if simulated:
        q = q.where(Alert.source_id.startswith("SIM-" + run_key(db) + "-"))
    if region_id:
        q = q.join(AlertTarget, AlertTarget.alert_id == Alert.id).where(AlertTarget.region_id == region_id)
    rows = db.scalars(q.order_by(Alert.detected_at.desc()).limit(limit)).all()
    tmap: dict = {}
    if rows:
        for t in db.scalars(select(AlertTarget).where(AlertTarget.alert_id.in_([a.id for a in rows]))).all():
            tmap.setdefault(t.alert_id, []).append(t.region_id)
    return [public_alert(a, tmap.get(a.id, [])) for a in rows]


@router.get("/alerts")
def alerts(region_id: str | None = Query(None, max_length=10), limit: int = Query(20, ge=1, le=100),
           db: Session = Depends(get_db)):
    return envelope(_alerts(db, False, region_id, limit), attribution(last_ok("var") or last_ok("status")))


@router.get("/alerts/{alert_id}")
def alert_detail(alert_id: uuid.UUID, db: Session = Depends(get_db)):
    a = db.get(Alert, alert_id)
    if not a or a.simulated:
        raise HTTPException(404, "kabar tidak ditemukan")
    return _alert_response(db, a)


def _alert_response(db: Session, a: Alert):
    targets = db.scalars(select(AlertTarget).where(AlertTarget.alert_id == a.id)).all()
    data = public_alert(a, [t.region_id for t in targets])
    data["target_reasons"] = {t.region_id: t.reason for t in targets}
    return envelope(data, attribution(a.detected_at, a.source_issued_at, stale_after_s=10 ** 9), a.simulated)


# ---------------- langganan (F05) ----------------
@router.get("/subscribe/{region_id}")
def subscribe(region_id: str, simulated: bool = False):
    region_id = _digits(region_id, 10)
    st = get_settings()
    topic = topic_for(region_id, simulated)
    url = f"{st.ntfy_public_url.rstrip('/')}/{topic}"
    return envelope({"topic": topic, "ntfy_url": url, "app_link": f"ntfy://{url.split('://', 1)[-1]}",
                     "qr_png": f"/api/public/subscribe/{region_id}/qr.png" + ("?simulated=true" if simulated else ""),
                     "fdroid": "https://f-droid.org/packages/io.heckel.ntfy/",
                     "petunjuk": ["Pasang aplikasi ntfy dari F-Droid (tanpa Firebase).",
                                  "Tekan 'Buka di aplikasi ntfy' atau pindai QR.",
                                  "Tidak perlu akun; tidak ada data pribadi yang disimpan."]}, None, simulated)


@router.get("/subscribe/{region_id}/qr.png")
def subscribe_qr(region_id: str, simulated: bool = False):
    region_id = _digits(region_id, 10)
    st = get_settings()
    buf = io.BytesIO()
    segno.make(f"{st.ntfy_public_url.rstrip('/')}/{topic_for(region_id, simulated)}", error="m").save(
        buf, kind="png", scale=8, border=2)
    return Response(buf.getvalue(), media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})


@router.get("/stream")
async def stream(request: Request, region_id: str | None = Query(None, max_length=10), simulated: bool = False):
    """SSE: event `alert` (dan `route_update`/`shelter_update` dari modul evac)."""
    channel = ("sim:" if simulated else "") + (region_id or "*")
    q = broker.subscribe(channel)

    async def gen():
        try:
            yield "retry: 5000\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=20)
                    yield f"event: {msg['event']}\ndata: {json.dumps(msg['data'], ensure_ascii=False, default=str)}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            broker.unsubscribe(channel, q)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ---------------- cek keaslian (F15) ----------------
class VerifyBody(BaseModel):
    model_config = {"extra": "forbid"}
    text: str | None = Field(None, max_length=5000)
    code: str | None = Field(None, min_length=4, max_length=8, pattern=r"^[0-9A-Fa-f]{4,8}$")

    @model_validator(mode="after")
    def one(self):
        if not self.text and not self.code:
            raise ValueError("isi teks atau kode")
        return self


@router.post("/verify")
@limiter.limit("20/minute")
def verify(request: Request, body: VerifyBody, db: Session = Depends(get_db)):
    return envelope(verify_mod.verify(db, body.text, body.code), None)


@router.get("/log")
def transparency_log(after_seq: int = Query(0, ge=0), limit: int = Query(500, ge=1, le=1000),
                     db: Session = Depends(get_db)):
    rows = db.scalars(select(TransparencyLog).where(TransparencyLog.seq > after_seq)
                      .order_by(TransparencyLog.seq).limit(limit)).all()
    head = db.scalar(select(func.max(TransparencyLog.seq)))
    sigs = {a.id: a.signature for a in db.scalars(select(Alert).where(Alert.id.in_([r.alert_id for r in rows])))} \
        if rows else {}
    import base64
    return envelope({
        "head_seq": head, "algorithm": "sha256(prev_hash || canonical_json)", "genesis_prev_hash": "0" * 64,
        "entries": [{"seq": r.seq, "alert_id": str(r.alert_id), "canonical_json": r.canonical_json,
                     "prev_hash": r.prev_hash, "hash": r.hash, "created_at": r.created_at.isoformat(),
                     "signature_b64": base64.b64encode(sigs[r.alert_id]).decode() if sigs.get(r.alert_id) else None}
                    for r in rows]}, None)


@router.get("/keys")
def keys():
    return envelope({"alg": "Ed25519", "public_key_b64": public_key_b64(),
                     "owner": "Gethok Tular (bukan kunci PVMBG)"}, None)


# ---------------- feed (F16) ----------------
def _region(db: Session, region_id: str) -> Region:
    r = db.get(Region, _digits(region_id, 10))
    if not r:
        raise HTTPException(404, "kecamatan belum terdaftar di server ini")
    return r


def _region_alerts(db: Session, region_id: str, limit: int = 20) -> list[Alert]:
    return list(db.scalars(select(Alert).join(AlertTarget, AlertTarget.alert_id == Alert.id)
                           .where(AlertTarget.region_id == region_id, Alert.simulated.is_(False))
                           .order_by(Alert.detected_at.desc()).limit(limit)).all())


FEED_CACHE = {"Cache-Control": "public, max-age=60"}


@router.get("/feeds/{region_id}.rss")
def feed_rss(region_id: str, db: Session = Depends(get_db)):
    r = _region(db, region_id)
    body = feeds.rss(r.id, r.name, _region_alerts(db, r.id), get_settings().app_base_url)
    return Response(body, media_type="application/rss+xml; charset=utf-8", headers=FEED_CACHE)


@router.get("/feeds/{region_id}.cap.xml")
def feed_cap(region_id: str, db: Session = Depends(get_db)):
    r = _region(db, region_id)
    st = get_settings()
    latest = _region_alerts(db, r.id, 1)
    body = feeds.cap(latest[0], r.name, st.sender_domain, st.app_base_url) if latest \
        else feeds.empty_cap(r.name, st.sender_domain)
    return Response(body, media_type="application/cap+xml; charset=utf-8", headers=FEED_CACHE)


@router.get("/feeds/{region_id}.geojson")
def feed_geojson(region_id: str, db: Session = Depends(get_db)):
    r = _region(db, region_id)
    shelters = []
    for s in db.scalars(select(Shelter).where(Shelter.region_id == r.id)).all():
        p = to_shape(s.geom)
        occ = db.scalar(select(func.coalesce(func.sum(Checkin.people), 0)).where(
            Checkin.shelter_id == s.id, Checkin.checked_out_at.is_(None), Checkin.simulation_run == ""))
        shelters.append({"name": s.name, "lat": p.y, "lng": p.x, "capacity": s.capacity, "occupied": int(occ)})
    zones = []
    vname = norm_name(((r.hazard or {}).get("volcano") or {}).get("namobj"))
    names = {}
    if vname:
        try:
            names = {norm_name(v["name"]): v["code"] for v in svc().volcanoes().data}
        except MagmaUnavailable:
            names = {}
    code = names.get(vname)
    if code:
        for z in db.scalars(select(HazardZone).where(HazardZone.volcano_code == code)).all():
            if z.kind != "official_rek" and z.status != "disetujui":
                continue
            label = (f"Zona Rekomendasi PVMBG per {(z.official_props or {}).get('TIM')}" if z.kind == "official_rek"
                     else "Zona kerja operator, turunan dari rekomendasi VAR, bukan peta resmi")
            zones.append({"geometry": mapping(to_shape(z.geom)), "props": {"volcano_code": code, "label": label}})
    return Response(json.dumps(feeds.geojson(_region_alerts(db, r.id, 5), shelters, zones), ensure_ascii=False,
                               default=str),
                    media_type="application/geo+json", headers=FEED_CACHE)


# ---------------- simulasi (F12) — terpisah dari data resmi ----------------
def _require_sim(db: Session) -> dict:
    stt = sim.state(db)
    if not stt.get("enabled"):
        raise HTTPException(404, "mode simulasi tidak aktif")
    return stt


@router.get("/sim/state")
def sim_state(db: Session = Depends(get_db)):
    stt = sim.state(db)
    return envelope({"enabled": bool(stt.get("enabled")), "title": stt.get("title"),
                     "started_at": stt.get("started_at"),
                     "watermark": "SIMULASI — BUKAN DATA RESMI" if stt.get("enabled") else None},
                    None, bool(stt.get("enabled")))


@router.get("/sim/alerts")
def sim_alerts(region_id: str | None = Query(None, max_length=10), limit: int = Query(20, ge=1, le=100),
               db: Session = Depends(get_db)):
    _require_sim(db)
    return envelope(_alerts(db, True, region_id, limit), None, True)


@router.get("/sim/volcanoes")
def sim_volcanoes(db: Session = Depends(get_db)):
    stt = _require_sim(db)
    try:
        f = svc().volcanoes()
    except MagmaUnavailable as exc:
        _unavailable(exc)
    ov = stt.get("status_override", {})
    out = []
    for v in f.data:
        v = dict(v)
        if v["code"] in ov:
            v.update({"level": ov[v["code"]]["level"], "status_text": ov[v["code"]]["status"],
                      "simulated_override": True})
        out.append(v)
    out.sort(key=lambda x: (-(x["level"] or 0), x["name"]))
    return envelope(out, None, True)


@router.get("/sim/alerts/{alert_id}")
def sim_alert_detail(alert_id: uuid.UUID, db: Session = Depends(get_db)):
    _require_sim(db)
    a = db.get(Alert, alert_id)
    if not a or not a.simulated or not a.source_id.startswith("SIM-" + run_key(db) + "-"):
        raise HTTPException(404, "Kabar tidak tersedia pada sesi latihan ini.")
    return _alert_response(db, a)


@router.get("/sim/volcanoes/{code}")
def sim_volcano_detail(code: str, db: Session = Depends(get_db)):
    _require_sim(db)
    response = volcano_detail(code, db)
    data = response["data"]
    data.update(_zone_fields(db, code.upper(), simulated=True))
    simulated = sim_volcanoes(db)["data"]
    override = next((v for v in simulated if v["code"] == code.upper()), None)
    if override:
        data.update(override)
    recent = db.scalars(select(Alert).where(
        Alert.volcano_code == code.upper(), Alert.simulated.is_(True),
        Alert.source_id.startswith("SIM-" + run_key(db) + "-"),
    ).order_by(Alert.detected_at.desc())).all()
    data["recent_alerts"] = [public_alert(a) for a in recent]
    var = next((a for a in recent if a.source_type == "VAR"), None)
    if var:
        data["var_latest"] = {
            "noticenumber": var.source_id, "issued_at": var.source_issued_at.isoformat() if var.source_issued_at else None,
            "recommendation": (var.meta or {}).get("recommendation") or var.text_verbatim,
            "period": None, "visual": None, "seismic": None, "url": None,
        }
    return envelope(data, response["attribution"], True)
