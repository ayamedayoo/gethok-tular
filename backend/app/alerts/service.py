"""Alur kabar: kandidat -> alert (idempoten) -> target kecamatan -> tanda tangan + log -> kirim."""
from __future__ import annotations

import logging
from dataclasses import dataclass

from geoalchemy2.shape import to_shape
from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.alerts import formats, signer
from app.alerts.matcher import District, Zone, match
from app.alerts.normalize import Candidate
from app.alerts.push import broker, ntfy_publish, topic_for, topic_volcano
from app.core.config import get_settings
from app.core.models import Alert, AlertDelivery, AlertTarget, HazardZone, Region, Shelter, TransparencyLog

log = logging.getLogger("alerts.service")


@dataclass
class IngestResult:
    created: int = 0
    duplicates: int = 0
    targets: int = 0
    pushed: int = 0


def load_districts(db: Session) -> list[District]:
    regions = db.scalars(select(Region)).all()
    by_id = {r.id: r for r in regions}
    out = []
    for r in regions:
        if r.level != "district":
            continue
        city = by_id.get(r.parent_id or "")
        pt = to_shape(r.ref_point) if r.ref_point is not None else None
        out.append(District(id=r.id, name=r.name, city_id=r.parent_id or "", city_name=city.name if city else "",
                            province_id=(city.parent_id if city else "") or "",
                            ref=(pt.y, pt.x) if pt else None, hazard=(r.hazard or None)))
    by_d = {d.id: d for d in out}
    for s in db.scalars(select(Shelter)).all():
        d = by_d.get(s.region_id)
        if d and s.geom is not None:
            p = to_shape(s.geom)
            d.points.append((p.y, p.x))
    return out


def load_zones(db: Session) -> list[Zone]:
    rows = db.scalars(select(HazardZone).where(
        (HazardZone.kind == "official_rek") | (HazardZone.status == "disetujui"))).all()
    return [Zone(z.volcano_code, to_shape(z.geom)) for z in rows if z.geom is not None]


def _append_log(db: Session, alert: Alert) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(424242)"))  # satu penulis log pada satu waktu
    last = db.scalar(select(TransparencyLog).order_by(TransparencyLog.seq.desc()).limit(1))
    prev = last.hash if last else signer.GENESIS
    canon = signer.canonical(alert_dict(alert))
    alert.signature = signer.sign(canon)
    db.add(TransparencyLog(alert_id=alert.id, canonical_json=canon, prev_hash=prev,
                           hash=signer.chain_hash(prev, canon)))


def alert_dict(a: Alert) -> dict:
    return {"id": str(a.id), "source_type": a.source_type, "source_id": a.source_id,
            "volcano_code": a.volcano_code, "title": a.title, "text_verbatim": a.text_verbatim,
            "source_issued_at": a.source_issued_at.isoformat() if a.source_issued_at else None,
            "source_url": a.source_url, "simulated": a.simulated}


def public_alert(a: Alert, targets: list[str] | None = None) -> dict:
    d = alert_dict(a)
    d.update({"short_code": a.short_code, "headline": formats.headline(a),
              "detected_at": a.detected_at.isoformat() if a.detected_at else None,
              "meta": a.meta or {}, "regions": targets})
    return d


def ingest(db: Session, candidates: list[Candidate], *, simulated: bool = False, deliver: bool = True,
           volcano_names: dict[str, str] | None = None) -> IngestResult:
    """Idempoten berdasarkan (source_type, source_id, simulated)."""
    res = IngestResult()
    if not candidates:
        return res
    districts = load_districts(db)
    zones = load_zones(db)
    dist_by_id = {d.id: d for d in districts}
    # baseline: saat jenis ini belum pernah tersimpan, simpan tanpa push supaya start pertama tidak membanjiri
    baseline_types = set()
    for st in {c.source_type for c in candidates}:
        n = db.scalar(select(func.count()).select_from(Alert).where(Alert.source_type == st,
                                                                    Alert.simulated == simulated))
        if n == 0 and not simulated:
            baseline_types.add(st)
    new_alerts: list[tuple[Alert, list[tuple[str, str]]]] = []
    for c in candidates:
        stmt = insert(Alert).values(
            source_type=c.source_type, source_id=c.source_id, volcano_code=c.volcano_code, title=c.title,
            text_verbatim=c.text_verbatim, source_issued_at=c.source_issued_at, source_url=c.source_url,
            simulated=simulated, meta={**c.meta, "baseline": c.source_type in baseline_types},
        ).on_conflict_do_nothing(constraint="uq_alerts_source").returning(Alert.id)
        new_id = db.execute(stmt).scalar()
        if new_id is None:
            res.duplicates += 1
            continue
        alert = db.get(Alert, new_id)
        targets = match(c, districts, zones, volcano_names or {})
        for rid, reason in targets:
            db.add(AlertTarget(alert_id=alert.id, region_id=rid, reason=reason))
        _append_log(db, alert)
        res.created += 1
        res.targets += len(targets)
        if c.source_type not in baseline_types:
            new_alerts.append((alert, targets))
    db.commit()
    created_var = [a for a, _ in new_alerts if a.source_type == "VAR"]
    if created_var:
        try:  # modul evakuasi: VAR yang lebih luas dari zona resmi -> draf zona kerja (F06)
            from app.evac.zones import on_new_alerts
            on_new_alerts(db, created_var)
        except Exception as exc:  # noqa: BLE001 - kegagalan saran zona tidak boleh menghentikan penerusan kabar
            log.error("saran zona gagal: %s", exc)
            db.rollback()
    if deliver:
        for alert, targets in new_alerts:
            res.pushed += deliver_alert(db, alert, [rid for rid, _ in targets], dist_by_id)
        db.commit()
    return res


def deliver_alert(db: Session, alert: Alert, region_ids: list[str], dist_by_id: dict | None = None) -> int:
    st = get_settings()
    title, body = formats.push_text(alert, st.app_base_url)
    sent = 0
    payload = public_alert(alert, region_ids)
    for rid in region_ids:
        topic = topic_for(rid, alert.simulated)
        ok = ntfy_publish(topic, title, body, formats.detail_url(st.app_base_url, alert), alert.simulated)
        db.add(AlertDelivery(alert_id=alert.id, channel="ntfy", target=topic, status="ok" if ok else "gagal"))
        n = broker.publish(("sim:" if alert.simulated else "") + rid, "alert", payload)
        db.add(AlertDelivery(alert_id=alert.id, channel="sse", target=rid, status=f"{n} pelanggan"))
        sent += int(ok)
    broker.publish("sim:*" if alert.simulated else "*", "alert", payload)
    if alert.volcano_code and region_ids:  # topik gunung untuk wisatawan/pendaki
        vt = topic_volcano(alert.volcano_code, alert.simulated)
        ok = ntfy_publish(vt, title, body, formats.detail_url(st.app_base_url, alert), alert.simulated)
        db.add(AlertDelivery(alert_id=alert.id, channel="ntfy", target=vt, status="ok" if ok else "gagal"))
    try:  # SMS dan WhatsApp untuk warga tanpa internet/aplikasi
        from app.kanal import service as kanal
        kanal.deliver(db, alert, region_ids)
    except Exception as exc:  # noqa: BLE001 - kegagalan SMS/WA tidak boleh menghentikan kanal lain
        log.error("kanal SMS/WA gagal: %s", exc)
    return sent
