"""Endpoint operator (PRD 11.2) milik modul core/magma/alerts/recovery/visual. JWT + peran."""

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.alerts import formats
from app.auth.deps import Principal, ensure_region, require_roles
from app.core.db import get_db
from app.core.envelope import attribution, envelope
from app.core.kv import get_kv
from app.core.models import Alert, AlertTarget, Checkin, MeshNode, Region, Shelter
from app.evac.context import alert_in_context, run_key
from app.magma.client import MagmaUnavailable, get_client
from app.magma.quota import QuotaGuard
from app.magma.service import MagmaService, norm_name
from app.recovery import evaluation, logistics
from app.simulation import service as sim
from app.visual import service as visual

router = APIRouter(prefix="/api/ops", tags=["operator"])


# ---------------- F01 kuota ----------------
@router.get("/quota")
def quota(user: Principal = Depends(require_roles("admin"))):
    from app.core.config import get_settings

    st = get_settings()
    kv = get_kv()
    q = QuotaGuard(kv, st.magma_per_minute, st.magma_daily_soft_limit).usage()
    q["magma_mode"] = st.magma_mode
    q["token_days_remaining"] = kv.get("magma:days_remaining")
    q["degraded"] = kv.get("magma:degraded")
    return envelope(q, None)


# ---------------- F10 ringkasan dashboard ----------------
@router.get("/dashboard/summary")
def dashboard_summary(user: Principal = Depends(require_roles("bpbd", "admin")), db: Session = Depends(get_db)):
    s = MagmaService(get_client())
    try:
        vs = s.volcanoes()
    except MagmaUnavailable as exc:
        raise HTTPException(503, str(exc)) from None
    regions = db.scalars(select(Region).where(Region.level == "district")).all()
    in_scope = [r for r in regions if user.can_access_region(r.id)]
    zone_names = {norm_name(((r.hazard or {}).get("volcano") or {}).get("namobj")) for r in in_scope} - {""}
    volc = [v for v in vs.data if norm_name(v["name"]) in zone_names and (v["level"] or 0) >= 2]
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    ids = [r.id for r in in_scope]
    alerts24 = db.scalar(select(func.count(func.distinct(Alert.id))).join(AlertTarget).where(
        AlertTarget.region_id.in_(ids), Alert.detected_at >= since, Alert.simulated.is_(False))) if ids else 0
    refugees = db.scalar(select(func.coalesce(func.sum(Checkin.people), 0)).join(
        Shelter, Shelter.id == Checkin.shelter_id).where(
        Checkin.checked_out_at.is_(None), Checkin.simulation_run == run_key(db), Shelter.region_id.in_(ids)))
    from app.evac.pickups import vulnerable_list
    waiting = len(vulnerable_list(db, user.can_access_region, bool(run_key(db))))
    online = db.scalar(select(func.count()).select_from(MeshNode).where(
        MeshNode.last_seen >= datetime.now(timezone.utc) - timedelta(minutes=15)))
    from app.api.public import health
    return envelope({
        "volcanoes_level_ge_2": volc, "alerts_24h": alerts24, "refugees_registered": int(refugees or 0),
        "vulnerable_waiting": waiting, "mesh_nodes_online": online, "system": health(),
        "simulation": sim.state(db).get("enabled", False),
    }, attribution(vs.fetched_at, vs.source_updated_at))


# ---------------- F12 simulasi ----------------
class SimBody(BaseModel):
    model_config = {"extra": "forbid"}
    enabled: bool
    scenario: str | None = Field(None, max_length=64, pattern=r"^[a-z0-9_\-]+$")


@router.get("/simulation")
def sim_get(user: Principal = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    return envelope({"state": sim.state(db), "scenarios": sim.scenarios()}, None, sim.is_enabled(db))


@router.post("/simulation")
def sim_set(body: SimBody, user: Principal = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    try:
        st = sim.set_enabled(db, body.enabled, body.scenario, str(user.id))
    except FileNotFoundError:
        raise HTTPException(404, "skenario tidak ditemukan") from None
    if body.enabled:
        sim.inject_due(db)  # kejadian offset 0 langsung masuk
    return envelope(st, None, body.enabled)


# ---------------- F17 naskah pengumuman ----------------
@router.get("/announcement-script")
def announcement_script(alert_id: uuid.UUID, region_id: str = Query(..., max_length=10),
                        user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                        db: Session = Depends(get_db)):
    ensure_region(user, region_id)
    a, text = announcement_text(db, alert_id, region_id)
    words = len(text.split())
    return envelope({"text": text, "words": words, "approx_seconds": round(words / 2.3),
                     "note": "Template tetap, bukan AI. Teks rekomendasi disalin apa adanya."},
                    attribution(a.detected_at, a.source_issued_at, stale_after_s=10 ** 9), a.simulated)


def announcement_text(db: Session, alert_id: uuid.UUID, region_id: str) -> tuple[Alert, str]:
    """Naskah F17 untuk satu kabar dan kecamatan; dipakai juga oleh pengumuman suara."""
    a = db.get(Alert, alert_id)
    r = db.get(Region, region_id)
    if not a or not r or not alert_in_context(db, a):
        raise HTTPException(404, "kabar atau kecamatan tidak ditemukan")
    status_text = (a.meta or {}).get("status_text")
    if not status_text and a.volcano_code:
        try:
            v = next((x for x in MagmaService(get_client()).volcanoes().data if x["code"] == a.volcano_code), None)
            status_text = v["status_text"] if v else None
        except MagmaUnavailable:
            status_text = None
        if a.simulated:
            ov = sim.state(db).get("status_override", {}).get(a.volcano_code)
            status_text = ov["status"] if ov else status_text
    return a, formats.announcement(a, r.name, status_text)


# ---------------- F20 kebutuhan logistik ----------------
@router.get("/recovery/needs")
def recovery_needs(shelter_id: uuid.UUID | None = None, days: int = Query(1, ge=1, le=30),
                   user: Principal = Depends(require_roles("bpbd", "admin")), db: Session = Depends(get_db)):
    return envelope(logistics.needs(db, shelter_id, days, user.can_access_region), None, sim.is_enabled(db))


@router.get("/recovery/needs.csv", response_class=PlainTextResponse)
def recovery_needs_csv(shelter_id: uuid.UUID | None = None, days: int = Query(1, ge=1, le=30),
                       user: Principal = Depends(require_roles("bpbd", "admin")), db: Session = Depends(get_db)):
    return PlainTextResponse(logistics.to_csv(logistics.needs(db, shelter_id, days, user.can_access_region)),
                             media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="kebutuhan-logistik.csv"'})


# ---------------- F21 laporan evaluasi ----------------
def _range(frm: datetime | None, to: datetime | None) -> tuple[datetime, datetime]:
    to = to or datetime.now(timezone.utc)
    frm = frm or to - timedelta(hours=24)
    if frm.tzinfo is None:
        frm = frm.replace(tzinfo=timezone.utc)
    if to.tzinfo is None:
        to = to.replace(tzinfo=timezone.utc)
    if frm >= to or to - frm > timedelta(days=31):
        raise HTTPException(422, "rentang waktu tidak sah (maks 31 hari)")
    return frm, to


@router.get("/reports/evaluation")
def report_evaluation(from_: datetime | None = Query(None, alias="from"), to: datetime | None = None,
                      user: Principal = Depends(require_roles("bpbd", "admin")), db: Session = Depends(get_db)):
    frm, to = _range(from_, to)
    return envelope(evaluation.build(db, frm, to), None)


@router.get("/reports/evaluation.md", response_class=PlainTextResponse)
def report_evaluation_md(from_: datetime | None = Query(None, alias="from"), to: datetime | None = None,
                         user: Principal = Depends(require_roles("bpbd", "admin")), db: Session = Depends(get_db)):
    frm, to = _range(from_, to)
    return PlainTextResponse(evaluation.to_markdown(evaluation.build(db, frm, to)), media_type="text/markdown",
                             headers={"Content-Disposition": 'attachment; filename="laporan-evaluasi.md"'})


# ---------------- F23 Mata Kedua ----------------
@router.get("/visual/cameras")
def visual_cameras(user: Principal = Depends(require_roles("pengamat", "admin"))):
    return envelope({"cameras": visual.cameras(), "max": visual.MAX_CAMERAS,
                     "note": "Khusus pengamat. Penanda hanya 'perubahan visual pada frame ini', bukan status."}, None)


@router.get("/visual/{camera_id}/timelapse")
def visual_timelapse(camera_id: str, hours: int = Query(24, ge=1, le=72),
                     user: Principal = Depends(require_roles("pengamat", "admin")), db: Session = Depends(get_db)):
    if camera_id not in visual.cameras():
        raise HTTPException(404, "kamera tidak dipantau")
    return envelope({"camera_id": camera_id, "frames": visual.timelapse(db, camera_id, hours)},
                    attribution(datetime.now(timezone.utc)))
