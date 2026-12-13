"""Mode Simulasi (PRD F12).

- Hanya admin (atau env SIMULATION_ENABLED=true saat start) yang menyalakan.
- Kejadian skenario masuk tabel `sim_events`, lalu disuntik sebagai alert `simulated=True`.
- Push hanya ke topik `gt-sim-*`. Data simulasi hanya keluar lewat /api/public/sim/* dan hanya saat aktif.
"""
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.alerts import normalize
from app.alerts.service import ingest
from app.core.config import get_settings
from app.core.models import AppState, SimEvent

log = logging.getLogger("simulation")
KEY = "simulation"


def scenarios() -> list[dict]:
    out = []
    for p in sorted(Path(get_settings().simulation_dir).glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out.append({"name": p.stem, "title": d.get("title"), "events": len(d.get("events", []))})
    return out


def load_scenario(name: str) -> dict:
    if not name.replace("_", "").replace("-", "").isalnum():
        raise ValueError("nama skenario tidak sah")
    p = Path(get_settings().simulation_dir) / f"{name}.json"
    if not p.exists():
        raise FileNotFoundError(name)
    return json.loads(p.read_text(encoding="utf-8"))


def state(db: Session) -> dict:
    row = db.get(AppState, KEY)
    return row.value if row else {"enabled": False}


def is_enabled(db: Session) -> bool:
    return bool(state(db).get("enabled"))


def set_enabled(db: Session, enabled: bool, scenario: str | None, by: str | None) -> dict:
    now = datetime.now(timezone.utc)
    if enabled:
        sc = load_scenario(scenario or "merapi_naik_awas")
        run = uuid.uuid4().hex
        db.execute(delete(SimEvent).where(SimEvent.injected.is_(False)))
        for ev in sc["events"]:
            db.add(SimEvent(scenario=scenario or "merapi_naik_awas", injected=False,
                            inject_at=now + timedelta(seconds=int(ev.get("offset_s", 0))),
                            payload={**ev, "run": run}))
        value = {"enabled": True, "scenario": scenario or "merapi_naik_awas", "title": sc.get("title"),
                 "run": run, "started_at": now.isoformat(), "by": by,
                 "status_override": sc.get("status_override", {})}
    else:
        db.execute(delete(SimEvent).where(SimEvent.injected.is_(False)))
        value = {"enabled": False, "stopped_at": now.isoformat(), "by": by}
    row = db.get(AppState, KEY) or AppState(key=KEY, value={})
    row.value = value
    db.add(row)
    db.commit()
    log.warning("Mode simulasi %s oleh %s", "AKTIF" if enabled else "mati", by)
    return value


def _candidate(ev: dict) -> normalize.Candidate:
    kind, p, run = ev["kind"], ev["payload"], ev["run"]
    if kind == "VAR":
        c = normalize.from_var(p)
    elif kind == "VEN":
        c = normalize.from_ven(p)
    elif kind == "VONA":
        c = normalize.from_vona(p)
    elif kind == "EQ":
        c = normalize.from_eq(p)
    elif kind == "GM":
        c = normalize.from_gm(p)
    else:
        raise ValueError(kind)
    c.source_id = f"SIM-{run}-{c.source_id}"
    c.source_issued_at = datetime.now(timezone.utc)
    c.source_url = None
    c.meta = {**c.meta, "scenario_note": "Kejadian fiktif untuk latihan. Bukan data resmi."}
    return c


def inject_due(db: Session) -> int:
    if not is_enabled(db):
        return 0
    now = datetime.now(timezone.utc)
    due = db.scalars(select(SimEvent).where(SimEvent.injected.is_(False), SimEvent.inject_at <= now)
                     .order_by(SimEvent.inject_at)).all()
    if not due:
        return 0
    cands = [_candidate(e.payload) for e in due]
    for e in due:
        e.injected = True
    db.commit()
    res = ingest(db, cands, simulated=True)
    return res.created


def bootstrap_from_env(db: Session) -> None:
    if get_settings().simulation_enabled and not is_enabled(db):
        set_enabled(db, True, None, "env SIMULATION_ENABLED")
