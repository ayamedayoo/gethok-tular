"""Kentongan Mesh (F13) dan lapor balik (F14), sisi backend.

- Tidak ada yang terkirim ke node tanpa konfirmasi operator (`confirm: true`).
- Node hanya MENAMPILKAN pesan dan berbunyi pola pendek. Pengeras suara/relay baru aktif bila perangkat
  desa menekan tombol "umumkan" di node, atau operator menekan tombol bunyi di dashboard (topik down/sound).
- Laporan "jalan putus" dari node menjadi road_block `perlu_verifikasi`; baru dipakai rute setelah disetujui.
"""
from __future__ import annotations

import hashlib
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone

from geoalchemy2.shape import from_shape
from shapely.geometry import Point
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.envelope import iso
from app.core.models import Alert, AlertDelivery, AlertTarget, MeshNode, MeshReport
from app.evac.context import run_key
from app.mesh import messages, mqtt

log = logging.getLogger("mesh.service")
ONLINE_MIN = 15
MESSAGE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_:-]{0,63}")


def _level(db: Session, a: Alert) -> int | None:
    if a.simulated:
        from app.simulation import service as sim
        ov = sim.state(db).get("status_override", {}).get(a.volcano_code or "")
        if ov:
            return ov.get("level")
    lv = (a.meta or {}).get("level_num")
    return lv if isinstance(lv, int) else None


def mesh_text(db: Session, a: Alert) -> str:
    return messages.alert_text(a.short_code, (a.meta or {}).get("volcano_name") or a.volcano_code, _level(db, a),
                               (a.meta or {}).get("recommendation") or a.text_verbatim,
                               a.source_issued_at or a.detected_at, a.simulated)


def target_regions(db: Session, a: Alert) -> list[str]:
    return list(db.scalars(select(AlertTarget.region_id).where(AlertTarget.alert_id == a.id)).all())


def announce(db: Session, a: Alert, region_ids: list[str], user_id: uuid.UUID) -> dict:
    text = mesh_text(db, a)
    now = datetime.now(timezone.utc)
    sent = []
    run = run_key(db) if a.simulated else ""
    for rid in region_ids:
        t = mqtt.topic(rid, "down", "alert")
        ok = mqtt.bus().publish(t, {"alert_id": str(a.id), "short_code": a.short_code[:4], "mesh_text": text,
                                    "node_group": rid, "simulated": a.simulated, "simulation_run": run,
                                    "by": str(user_id)})
        d = AlertDelivery(alert_id=a.id, channel="mesh", target=t, status="terkirim" if ok else "gagal")
        db.add(d)
        sent.append({"region_id": rid, "topic": t, "ok": ok})
    db.commit()
    return {"text": text, "bytes": len(text.encode()), "sent_at": iso(now), "targets": sent,
            "simulated": a.simulated,
            "note": "Node hanya menampilkan pesan. Pengeras suara berbunyi setelah perangkat desa menekan 'umumkan'."}


def sound(db: Session, a: Alert, region_id: str, node_id: str | None) -> bool:
    t = mqtt.topic(region_id, "down", "sound")
    ok = mqtt.bus().publish(t, {
        "alert_id": str(a.id), "short_code": a.short_code[:4], "node_id": node_id,
        "pattern": "umumkan", "simulated": a.simulated,
    })
    db.add(AlertDelivery(alert_id=a.id, channel="mesh", target=t, status="bunyi" if ok else "gagal"))
    db.commit()
    return ok


def _node(db: Session, node_id: str, region_id: str) -> MeshNode | None:
    seen = datetime.now(timezone.utc)
    stmt = insert(MeshNode).values(id=node_id, name=node_id, region_id=region_id, last_seen=seen)
    return db.scalar(
        stmt.on_conflict_do_update(
            index_elements=[MeshNode.id],
            set_={"last_seen": func.greatest(MeshNode.last_seen, seen), "region_id": region_id},
            where=MeshNode.region_id.is_(None) | (MeshNode.region_id == region_id),
        ).returning(MeshNode),
        execution_options={"populate_existing": True},
    )


def handle_up(db: Session, topic_: str, data: dict) -> str | None:
    """Pesan naik dari gateway. Kembalikan jenis yang diproses, atau None bila ditolak."""
    parts = topic_.split("/")
    if (len(parts) not in (5, 6) or parts[:2] != ["gt", "v1"]
            or parts[3] != "up" or not parts[2].isascii() or not parts[2].isdigit()):
        return None
    region_id, kind = parts[2], parts[4]
    node_id = str(data.get("node_id") or "")[:20]
    if not node_id or not node_id.replace("!", "").replace("-", "").replace("_", "").isalnum():
        return None
    if len(parts) == 6 and data.get("node_id") != parts[5]:
        return None
    run = ""
    message_id = None
    if kind == "report":
        if "message_id" in data:
            message_id = data["message_id"]
            if not isinstance(message_id, str) or not MESSAGE_ID.fullmatch(message_id):
                return None
        elif isinstance(rx_at := data.get("rx_at"), str) and 1 <= len(rx_at) <= 64:
            # Gateway lama menyertakan waktu penerimaan sebelum MQTT dapat mengirim ulang.
            message_id = "legacy:" + hashlib.sha256(rx_at.encode()).hexdigest()[:48]
        if data.get("simulated") is True:
            run = run_key(db)
            if not run or data.get("simulation_run") != run:
                return None
    elif kind not in ("node", "ack"):
        return None
    n = _node(db, node_id, region_id)
    if n is None:
        return None
    if kind == "node":
        b = data.get("battery")
        n.battery = int(b) if isinstance(b, (int, float)) and 0 <= b <= 101 else n.battery
    elif kind == "ack":
        try:
            aid = uuid.UUID(str(data.get("alert_id")))
        except ValueError:
            return None
        if db.get(Alert, aid):
            db.add(AlertDelivery(alert_id=aid, channel="mesh", target=f"node:{node_id}", status="ack",
                                 ack_at=datetime.now(timezone.utc)))
    elif kind == "report":
        rep = messages.parse_report(data.get("raw") or "") or {}
        code = data.get("code", rep.get("code"))
        if code not in (1, 2, 3):
            return None
        people = data.get("people", rep.get("people"))
        lat, lng = data.get("lat", rep.get("lat")), data.get("lng", rep.get("lng"))
        pt = None
        if isinstance(lat, (int, float)) and isinstance(lng, (int, float)) and -11 <= lat <= 6 and 95 <= lng <= 141:
            pt = from_shape(Point(lng, lat), srid=4326)
        stmt = insert(MeshReport).values(
            node_id=node_id, message_id=message_id, code=int(code),
            people=int(people) if isinstance(people, int) else None,
            geom=pt, raw=str(data.get("raw") or "")[:240], simulation_run=run,
        )
        report = db.scalar(
            stmt.on_conflict_do_nothing(constraint="uq_mesh_reports_node_message").returning(MeshReport)
        )
        if report is not None and int(code) == 3 and pt is not None:
            from app.evac import roadblocks
            b = roadblocks.create(db, None, float(lat), float(lng), f"Laporan node {node_id}",
                                  source="mesh", simulation_run=run)
            report.road_block_id = b.id
    db.commit()
    return kind


def nodes(db: Session, can_access) -> list[dict]:
    now = datetime.now(timezone.utc)
    last_mesh = db.scalar(select(AlertDelivery).where(AlertDelivery.channel == "mesh",
                                                      AlertDelivery.status == "terkirim")
                          .order_by(AlertDelivery.sent_at.desc()).limit(1))
    acks = set()
    if last_mesh:
        acks = {d.target[5:] for d in db.scalars(select(AlertDelivery).where(
            AlertDelivery.alert_id == last_mesh.alert_id, AlertDelivery.status == "ack")).all()}
    out = []
    for n in db.scalars(select(MeshNode).order_by(MeshNode.name)).all():
        if n.region_id and not can_access(n.region_id):
            continue
        online = bool(n.last_seen and now - n.last_seen < timedelta(minutes=ONLINE_MIN))
        out.append({"id": n.id, "name": n.name, "region_id": n.region_id, "online": online, "battery": n.battery,
                    "last_seen": iso(n.last_seen), "ack": n.id in acks,
                    "last_alert_id": str(last_mesh.alert_id) if last_mesh else None})
    return out


def report_dict(r: MeshReport, node: MeshNode | None) -> dict:
    from geoalchemy2.shape import to_shape
    p = to_shape(r.geom) if r.geom is not None else None
    return {"id": str(r.id), "node_id": r.node_id, "node_name": node.name if node else r.node_id,
            "region_id": node.region_id if node else None, "code": r.code, "label": messages.REPORT_CODES[r.code],
            "people": r.people, "lat": round(p.y, 6) if p else None, "lng": round(p.x, 6) if p else None,
            "raw": r.raw, "received_at": iso(r.received_at), "handled_at": iso(r.handled_at),
            "road_block_id": str(r.road_block_id) if r.road_block_id else None}


def reports(db: Session, can_access, open_only: bool = False, limit: int = 100,
            *, simulation_run: str = "") -> list[dict]:
    q = (select(MeshReport, MeshNode)
         .join(MeshNode, MeshNode.id == MeshReport.node_id)
         .where(MeshReport.simulation_run == simulation_run))
    if open_only:
        q = q.where(MeshReport.handled_at.is_(None))
    out = []
    for r, n in db.execute(q.order_by(MeshReport.received_at.desc()).limit(limit)).all():
        if n.region_id and not can_access(n.region_id):
            continue
        out.append(report_dict(r, n))
    return out


# ---------------- pelanggan MQTT di proses backend ----------------
def start_listener() -> None:
    from app.core.config import get_settings
    if not get_settings().mqtt_enabled:
        return

    def on_message(t: str, data: dict) -> None:
        from app.core.db import session_scope
        with session_scope() as db:
            kind = handle_up(db, t, data)
            if kind is None:
                log.warning("pesan mesh ditolak: %s", t)

    mqtt.bus().start(on_message)
    log.info("pendengar MQTT mesh aktif")
