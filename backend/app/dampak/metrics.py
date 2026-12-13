"""Ukuran keberhasilan yang bisa diperiksa siapa pun.

Semua angka dihitung dari tabel yang sudah ada, tanpa data pribadi:
- Jeda deteksi: waktu terbit di MAGMA (source_issued_at) sampai kabar terdeteksi backend (detected_at).
- Jeda kirim: kabar terdeteksi sampai pesan pertama terkirim, per kanal (ntfy, mesh, sse, feed).
- Ujung ke ujung: waktu terbit di MAGMA sampai pesan pertama terkirim ke warga.
- Konfirmasi kentongan: bagian pesan mesh yang dibalas ACK oleh node, beserta jedanya.
- Cakupan API: endpoint MAGMA yang terdaftar dan yang benar-benar dipanggil (dari pencatat kuota).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from statistics import median

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.models import Alert, AlertDelivery, MeshNode, QuotaUsage
from app.magma.whitelist import ENDPOINTS

WINDOW_DAYS = 30
MAX_LAG_S = 7 * 86400  # buang jeda tak wajar (jam sumber salah, kabar lama yang baru masuk)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _pct(values: list[float], q: float) -> float:
    s = sorted(values)
    k = (len(s) - 1) * q
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def summarize(values: list[float]) -> dict:
    """Ringkasan detik: n, median, p90, maks. Kosong bila belum ada data."""
    v = [x for x in values if 0 <= x <= MAX_LAG_S]
    if not v:
        return {"n": 0, "median_s": None, "p90_s": None, "max_s": None}
    return {"n": len(v), "median_s": round(median(v), 1), "p90_s": round(_pct(v, 0.9), 1),
            "max_s": round(max(v), 1)}


def compute(db: Session, simulated: bool, now: datetime | None = None, days: int = WINDOW_DAYS) -> dict:
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(days=days)
    alerts = db.scalars(select(Alert).where(Alert.simulated.is_(simulated), Alert.detected_at >= since)).all()
    by_id = {a.id: a for a in alerts}
    detect = [(_aware(a.detected_at) - _aware(a.source_issued_at)).total_seconds()
              for a in alerts if a.source_issued_at]
    by_type: dict[str, int] = {}
    for a in alerts:
        by_type[a.source_type] = by_type.get(a.source_type, 0) + 1

    deliveries = db.scalars(select(AlertDelivery).where(AlertDelivery.alert_id.in_(list(by_id)))).all() \
        if by_id else []
    first_sent: dict = {}
    per_channel: dict[str, list[float]] = {}
    mesh_total = mesh_acked = 0
    ack_lag: list[float] = []
    failures: dict[str, int] = {}
    # ACK node disimpan sebagai baris terpisah, bukan pengiriman baru.
    outgoing = [d for d in deliveries if d.channel == "mesh" and d.status in ("ok", "terkirim")]
    broadcasts: dict = {}
    confirmations: dict = {}
    for d in sorted(outgoing, key=lambda d: (_aware(d.sent_at), d.id)):
        key = (d.alert_id, d.target)
        broadcasts.setdefault(key, d)  # satu pesan unik per wilayah; pengiriman ulang bukan pesan baru
        if d.ack_at:
            at = _aware(d.ack_at)
            confirmations[key] = min(confirmations.get(key, at), at)
    node_regions = {n.id: n.region_id for n in db.scalars(select(MeshNode)).all()} if outgoing else {}
    for ack in deliveries:
        if ack.channel != "mesh" or ack.status != "ack" or not ack.ack_at or not ack.target.startswith("node:"):
            continue
        region = node_regions.get(ack.target[5:])
        if not region:
            continue
        at = _aware(ack.ack_at)
        key = (ack.alert_id, f"gt/v1/{region}/down/alert")
        first = broadcasts.get(key)
        if first and _aware(first.sent_at) <= at:
            confirmations[key] = min(confirmations.get(key, at), at)
    for d in deliveries:
        if d.status == "gagal":
            failures[d.channel] = failures.get(d.channel, 0) + 1
            continue
        if d.status in ("ack", "bunyi"):
            continue
        a = by_id[d.alert_id]
        sent = _aware(d.sent_at)
        per_channel.setdefault(d.channel, []).append((sent - _aware(a.detected_at)).total_seconds())
        if d.channel in ("ntfy", "mesh") and (d.alert_id not in first_sent or sent < first_sent[d.alert_id]):
            first_sent[d.alert_id] = sent
    mesh_total = len(broadcasts)
    for key, d in broadcasts.items():
        if key in confirmations:
            mesh_acked += 1
            ack_lag.append((confirmations[key] - _aware(d.sent_at)).total_seconds())
    end_to_end = [(t - _aware(by_id[aid].source_issued_at)).total_seconds()
                  for aid, t in first_sent.items() if by_id[aid].source_issued_at]

    called = db.execute(
        select(QuotaUsage.endpoint, func.sum(QuotaUsage.count))
        .where(QuotaUsage.day >= (now.date() - timedelta(days=days)))
        .group_by(QuotaUsage.endpoint)
    ).all()
    registered = sorted(e.name for e in ENDPOINTS if e.name != "login")
    used = {name: int(n) for name, n in called if name != "login"}

    return {
        "window_days": days,
        "simulated": simulated,
        "alerts": {"total": len(alerts), "by_type": by_type},
        "detect_lag": summarize(detect),
        "send_lag_by_channel": {ch: summarize(v) for ch, v in sorted(per_channel.items())},
        "end_to_end": summarize(end_to_end),
        "delivery_failures": failures,
        "kentongan_ack": {
            "sent": mesh_total, "acked": mesh_acked,
            "rate": round(mesh_acked / mesh_total, 3) if mesh_total else None,
            "lag": summarize(ack_lag),
        },
        "magma_endpoints": {
            "registered": len(registered),
            "called": len(used),
            "calls": dict(sorted(used.items(), key=lambda kv: -kv[1])),
            "not_called": [n for n in registered if n not in used],
        },
        "definitions": {
            "detect_lag": "terbit di MAGMA sampai terdeteksi backend Gethok Tular",
            "send_lag_by_channel": "terdeteksi sampai pesan terkirim, per kanal",
            "end_to_end": "terbit di MAGMA sampai pengiriman pertama tercatat berhasil (ntfy atau gateway kentongan); "
                          "bukan pengukuran penerimaan HP",
            "kentongan_ack": "pesan unik per wilayah tujuan yang dikonfirmasi setidaknya satu node; "
                             "pengiriman ulang dan ACK berulang dihitung sekali; jeda dari pengiriman pertama",
        },
        "computed_at": now.isoformat().replace("+00:00", "Z"),
        "since": since.date().isoformat(),
    }
