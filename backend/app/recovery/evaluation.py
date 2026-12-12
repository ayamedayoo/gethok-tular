"""Laporan evaluasi otomatis satu kejadian (PRD F21).

Linimasa: alert terbit -> push terkirim -> konfirmasi kentongan -> ACK node -> laporan balik ->
check-in pertama/terakhir per pengungsian -> semua rentan terjemput.
"""
from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.alerts import formats
from app.core.models import (
    Alert,
    AlertDelivery,
    Checkin,
    MeshNode,
    MeshReport,
    Region,
    RoadBlock,
    Shelter,
    VulnerablePerson,
)

REPORT_CODES = {1: "Evakuasi selesai", 2: "Butuh jemput", 3: "Jalan putus"}


def build(db: Session, start: datetime, end: datetime, include_simulated: bool = True) -> dict:
    tl: list[dict] = []
    aq = select(Alert).where(Alert.detected_at >= start, Alert.detected_at <= end)
    if not include_simulated:
        aq = aq.where(Alert.simulated.is_(False))
    alerts = db.scalars(aq).all()
    alert_ids = {a.id for a in alerts}
    for a in alerts:
        tl.append({"t": a.detected_at, "jenis": "alert", "teks": ("[SIMULASI] " if a.simulated else "")
                   + formats.headline(a), "alert_id": str(a.id)})
    deliveries = db.scalars(select(AlertDelivery).where(AlertDelivery.alert_id.in_(alert_ids))).all() if alert_ids else []
    push_by_alert: dict = defaultdict(list)
    ack_delays = []
    for d in deliveries:
        if d.channel == "ntfy":
            push_by_alert[d.alert_id].append(d)
        if d.channel == "mesh":
            tl.append({"t": d.sent_at, "jenis": "kentongan_dikonfirmasi", "teks": f"Dikirim ke mesh {d.target}",
                       "alert_id": str(d.alert_id)})
            if d.ack_at:
                tl.append({"t": d.ack_at, "jenis": "ack_node", "teks": f"ACK dari {d.target}",
                           "alert_id": str(d.alert_id)})
                ack_delays.append((d.ack_at - _alert_time(alerts, d.alert_id)).total_seconds())
    for aid, ds in push_by_alert.items():
        first = min(d.sent_at for d in ds)
        ok = sum(1 for d in ds if d.status == "ok")
        tl.append({"t": first, "jenis": "push", "teks": f"Push ke {ok}/{len(ds)} topik kecamatan", "alert_id": str(aid)})

    reports = db.scalars(select(MeshReport).where(MeshReport.received_at >= start, MeshReport.received_at <= end)).all()
    nodes = {n.id: n for n in db.scalars(select(MeshNode)).all()}
    evac_done: dict[str, datetime] = {}
    for r in reports:
        tl.append({"t": r.received_at, "jenis": "laporan_balik",
                   "teks": f"{REPORT_CODES.get(r.code, r.code)} dari node {r.node_id}"
                           + (f" ({r.people} orang)" if r.people else "")})
        if r.code == 1:
            region = (nodes.get(r.node_id).region_id if nodes.get(r.node_id) else None) or r.node_id
            evac_done[region] = min(evac_done.get(region, r.received_at), r.received_at)

    shelters = {s.id: s for s in db.scalars(select(Shelter)).all()}
    checkins = db.scalars(select(Checkin).where(Checkin.checked_in_at >= start, Checkin.checked_in_at <= end)).all()
    per_shelter: dict = defaultdict(list)
    for c in checkins:
        per_shelter[c.shelter_id].append(c.checked_in_at)
    shelter_rows = []
    for sid, times in per_shelter.items():
        name = shelters[sid].name if sid in shelters else str(sid)
        tl.append({"t": min(times), "jenis": "checkin_pertama", "teks": f"Check-in pertama di {name}"})
        tl.append({"t": max(times), "jenis": "checkin_terakhir", "teks": f"Check-in terakhir di {name}"})
        shelter_rows.append({"pengungsian": name, "pertama": min(times), "terakhir": max(times),
                             "jumlah_checkin": len(times)})

    vul = db.scalars(select(VulnerablePerson)).all()
    picked = [v.picked_up_at for v in vul if v.picked_up_at and start <= v.picked_up_at <= end]
    all_picked = bool(vul) and all(v.picked_up_at for v in vul)
    if all_picked and picked:
        tl.append({"t": max(picked), "jenis": "rentan_terjemput", "teks": f"Semua {len(vul)} warga rentan terjemput"})

    blocks = db.scalars(select(RoadBlock).where(RoadBlock.created_at >= start, RoadBlock.created_at <= end)).all()
    tl.sort(key=lambda e: e["t"])
    first_alert = min((a.detected_at for a in alerts), default=None)
    regions = {r.id: r.name for r in db.scalars(select(Region)).all()}
    return {
        "range": {"from": start, "to": end},
        "timeline": tl,
        "metrics": {
            "jumlah_alert": len(alerts),
            "median_alert_ke_ack_detik": statistics.median(ack_delays) if ack_delays else None,
            "evakuasi_selesai_per_desa": [
                {"wilayah": regions.get(k, k), "waktu": v,
                 "menit_sejak_alert_pertama": round((v - first_alert).total_seconds() / 60, 1) if first_alert else None}
                for k, v in sorted(evac_done.items(), key=lambda kv: kv[1])],
            "pengungsian": shelter_rows,
            "rentan_terjemput": f"{sum(1 for v in vul if v.picked_up_at)}/{len(vul)}",
            "titik_jalan_putus": [{"id": str(b.id), "status": b.status, "catatan": b.note} for b in blocks],
        },
    }


def _alert_time(alerts, aid) -> datetime:
    for a in alerts:
        if a.id == aid:
            return a.detected_at
    raise KeyError(aid)


def to_markdown(rep: dict) -> str:
    f = lambda dt: dt.strftime("%d/%m/%Y %H:%M:%S UTC") if isinstance(dt, datetime) else str(dt)  # noqa: E731
    m = rep["metrics"]
    lines = [
        "# Laporan Evaluasi Kejadian — Gethok Tular",
        "",
        f"Rentang: {f(rep['range']['from'])} s.d. {f(rep['range']['to'])}",
        "",
        "> Data kejadian bersumber dari MAGMA Indonesia, PVMBG. Gethok Tular bukan kanal peringatan resmi PVMBG. "
        "Entri bertanda [SIMULASI] adalah latihan.",
        "",
        "## Ringkasan",
        f"- Jumlah alert: {m['jumlah_alert']}",
        "- Median waktu alert → ACK node: "
        + (f"{m['median_alert_ke_ack_detik']:.0f} detik" if m["median_alert_ke_ack_detik"] is not None else "belum ada ACK"),
        f"- Warga rentan terjemput: {m['rentan_terjemput']}",
        f"- Titik jalan putus: {len(m['titik_jalan_putus'])}",
        "",
        "## Evakuasi selesai per desa",
    ]
    lines += [f"- {e['wilayah']}: {f(e['waktu'])} ({e['menit_sejak_alert_pertama']} menit sejak alert pertama)"
              for e in m["evakuasi_selesai_per_desa"]] or ["- Belum ada laporan evakuasi selesai"]
    lines += ["", "## Pengungsian", "| Pengungsian | Check-in pertama | Check-in terakhir | Jumlah |", "|---|---|---|---|"]
    lines += [f"| {s['pengungsian']} | {f(s['pertama'])} | {f(s['terakhir'])} | {s['jumlah_checkin']} |"
              for s in m["pengungsian"]]
    lines += ["", "## Linimasa", "| Waktu | Kejadian | Keterangan |", "|---|---|---|"]
    lines += [f"| {f(e['t'])} | {e['jenis']} | {e['teks'].replace('|', '/')} |" for e in rep["timeline"]]
    return "\n".join(lines) + "\n"
