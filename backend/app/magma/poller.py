"""Penjadwal polling MAGMA (PRD 9.2). Interval >= 2 menit; tidak ada polling < 3 detik.

| Job | Interval | Endpoint |
|---|---|---|
| status | 5 menit | volcano/list/status-date (+ list, cache 24 jam) |
| var | 10 menit | volcano/var |
| ven, vona, eq | 2 menit | */latest |
| gm | 5 menit | ground-movement/latest |
| press | 30 menit | press-release |
| dashboard | 30 menit | geohazard-dashboard/rektek + statistics |
| hazards | 24 jam | my-location di titik referensi kecamatan demo + pengungsian |
| visual | 10 menit | volcano/visual/{id}/detail (P2, mati bawaan) |
| simulation | 30 detik | tanpa MAGMA (sim_events lokal) |
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from geoalchemy2.shape import to_shape
from sqlalchemy import select

from app.alerts import normalize
from app.alerts.service import IngestResult, ingest
from app.core.db import session_scope
from app.core.models import Region
from app.magma.client import MagmaUnavailable, get_client
from app.magma.service import MagmaService

log = logging.getLogger("magma.poller")


def _svc() -> MagmaService:
    return MagmaService(get_client())


def _tz_by_code(svc: MagmaService) -> dict[str, str]:
    out = {}
    for v in svc.c.get("/api/v2/volcano/list", ttl_s=86400).payload:
        iana = ((v.get("since") or {}).get("timezone")) or "Asia/Jakarta"
        out[v["ga_code"]] = normalize.TZ_IANA.get(iana, "WIB")
    return out


def _names(svc: MagmaService) -> dict[str, str]:
    return {v["ga_code"]: v["ga_nama_gapi"] for v in svc.c.get("/api/v2/volcano/list", ttl_s=86400).payload}


def poll(kind: str) -> IngestResult | None:
    svc = _svc()
    try:
        if kind == "status":
            svc.volcanoes()
            _mark_ok(kind)
            return None
        if kind == "dashboard":
            svc.rektek()
            svc.statistics()
            _mark_ok(kind)
            return None
        if kind == "var":
            tz = _tz_by_code(svc)
            cands = [normalize.from_var(i, tz) for i in svc.var_latest_all().data]
        elif kind == "ven":
            cands = [normalize.from_ven(svc.ven_latest().data)]
        elif kind == "vona":
            cands = [normalize.from_vona(svc.vona_latest().data)]
        elif kind == "eq":
            cands = [normalize.from_eq(svc.eq_latest().data)]
        elif kind == "gm":
            cands = [normalize.from_gm(svc.gm_latest().data)]
        elif kind == "press":
            cands = [normalize.from_press_release(i) for i in svc.press_releases().data.get("data", [])]
        else:
            raise ValueError(kind)
    except MagmaUnavailable as exc:
        log.warning("poll %s dilewati: %s", kind, exc)
        return None
    with session_scope() as db:
        res = ingest(db, cands, volcano_names=_names(svc))
    _mark_ok(kind)
    if res.created:
        log.info("poll %s: %d alert baru, %d target, %d push", kind, res.created, res.targets, res.pushed)
    return res


def _mark_ok(kind: str) -> None:
    import time

    from app.core.kv import get_kv
    get_kv().set(f"poll:last_ok:{kind}", time.time(), ex=7 * 86400)


def refresh_region_hazards() -> int:
    """my-location di titik referensi kecamatan (maks 1 per kecamatan, bukan grid). Cache 24 jam."""
    svc = _svc()
    n = 0
    with session_scope() as db:
        for r in db.scalars(select(Region).where(Region.level == "district", Region.ref_point.is_not(None))).all():
            p = to_shape(r.ref_point)
            try:
                f = svc.my_location(p.y, p.x)
            except MagmaUnavailable:
                continue
            r.hazard = f.data
            r.fetched_at = datetime.now(timezone.utc)
            n += 1
    return n


def run_simulation_tick() -> int:
    from app.simulation.service import inject_due
    with session_scope() as db:
        return inject_due(db)


def run_visual() -> int:
    from app.visual.service import cleanup
    from app.visual.service import poll as vpoll
    with session_scope() as db:
        n = vpoll(db, get_client())
        cleanup(db)
        return n


def refresh_official_zones() -> int:
    """F06: satu GetFeatureInfo ga_rek per gunung relevan per hari (cache 24 jam)."""
    from app.evac.zones import refresh_all
    with session_scope() as db:
        return refresh_all(db)


def start_scheduler():
    from apscheduler.schedulers.background import BackgroundScheduler

    from app.visual.service import cameras

    sch = BackgroundScheduler(timezone="UTC", job_defaults={"coalesce": True, "max_instances": 1,
                                                            "misfire_grace_time": 60})
    jobs = [("status", 300), ("var", 600), ("ven", 120), ("vona", 120), ("eq", 120), ("gm", 300),
            ("press", 1800), ("dashboard", 1800)]
    for i, (kind, every) in enumerate(jobs):
        # jitter awal supaya tidak semua job menembak di detik yang sama
        sch.add_job(poll, "interval", seconds=every, args=[kind], id=f"poll_{kind}", jitter=10,
                    next_run_time=datetime.now(timezone.utc).replace(microsecond=0) + _delta(5 + i * 7))
    sch.add_job(refresh_region_hazards, "interval", hours=24, id="hazards",
                next_run_time=datetime.now(timezone.utc) + _delta(3))
    sch.add_job(run_simulation_tick, "interval", seconds=30, id="simulation")
    sch.add_job(refresh_official_zones, "interval", hours=24, id="zones_official",
                next_run_time=datetime.now(timezone.utc) + _delta(20))
    if cameras():
        sch.add_job(run_visual, "interval", minutes=10, id="visual")
    sch.start()
    log.info("penjadwal MAGMA aktif (%d job)", len(sch.get_jobs()))
    return sch


def _delta(s: int):
    from datetime import timedelta
    return timedelta(seconds=s)
