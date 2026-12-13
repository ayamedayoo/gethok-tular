"""Isolasi catatan operasional per latihan; string kosong adalah operasi biasa."""
from sqlalchemy.orm import Session

from app.core.models import Alert
from app.simulation import service as sim


def run_key(db: Session) -> str:
    state = sim.state(db)
    return str(state.get("run") or state.get("started_at") or "latihan") if state.get("enabled") else ""


def alert_in_context(db: Session, alert: Alert) -> bool:
    run = run_key(db)
    if alert.simulated:
        return bool(run and alert.source_id.startswith("SIM-" + run + "-"))
    return not run
