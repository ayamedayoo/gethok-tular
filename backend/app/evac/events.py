"""Siaran SSE modul evakuasi: `route_update` (zona/jalan putus berubah) dan `shelter_update` (okupansi).

Memakai broker SSE yang sama dengan kabar (kanal per kecamatan + kanal `*`), sehingga halaman warga
cukup berlangganan /api/public/stream sekali.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.alerts.push import broker
from app.core.models import Region
from app.simulation import service as sim


def _channels(db: Session, sim_on: bool) -> list[str]:
    ids = db.scalars(select(Region.id).where(Region.level == "district")).all()
    pre = "sim:" if sim_on else ""
    return [pre + "*", *(pre + i for i in ids)]


def zones_changed(db: Session, reason: str) -> int:
    """Zona disetujui/ditolak atau jalan putus berubah: semua rute aktif perlu dihitung ulang di klien."""
    from app.evac.progress import sync_all
    sync_all(db)
    sim_on = sim.is_enabled(db)
    data = {"reason": reason, "at": datetime.now(timezone.utc).isoformat(), "simulated": sim_on,
            "action": "recompute_route"}
    return sum(broker.publish(ch, "route_update", data) for ch in _channels(db, sim_on))


def shelter_changed(db: Session, shelter: dict) -> int:
    sim_on = sim.is_enabled(db)
    pre = "sim:" if sim_on else ""
    n = broker.publish(pre + "*", "shelter_update", shelter)
    if shelter.get("region_id"):
        n += broker.publish(pre + shelter["region_id"], "shelter_update", shelter)
    return n
