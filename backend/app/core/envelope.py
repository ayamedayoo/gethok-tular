"""Amplop respons standar (PRD Bagian 11)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

SOURCE = "MAGMA Indonesia, PVMBG"
DISCLAIMER = "Gethok Tular bukan kanal peringatan resmi PVMBG."
STALE_AFTER_S = 600  # 2x interval polling 5 menit


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def attribution(fetched_at: datetime | None, source_updated_at: datetime | None = None,
                stale_after_s: int = STALE_AFTER_S) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    stale = fetched_at is None or (now - _aware(fetched_at)).total_seconds() > stale_after_s
    return {
        "source": SOURCE,
        "fetched_at": iso(fetched_at),
        "source_updated_at": iso(source_updated_at),
        "stale": stale,
        "disclaimer": DISCLAIMER,
    }


def envelope(data: Any, attr: dict[str, Any] | None = None, simulated: bool = False) -> dict[str, Any]:
    return {"data": data, "attribution": attr, "simulated": simulated}


def error(code: str, message: str) -> dict[str, Any]:
    return {"error": {"code": code, "message": message}}


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
