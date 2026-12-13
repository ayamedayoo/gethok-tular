"""Penjaga kuota MAGMA: 50/menit (di bawah batas 60), penghitung harian, dan Retry-After.

Batas harian MAGMA di-reset pukul 07.00 WIB = 00.00 UTC, jadi kunci hari memakai tanggal UTC.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime, timezone

import redis

DAILY_LIMIT = 5000


class QuotaBlocked(RuntimeError):
    def __init__(self, reason: str, retry_in_s: float):
        super().__init__(f"{reason} (coba lagi {retry_in_s:.0f} dtk)")
        self.reason = reason
        self.retry_in_s = retry_in_s


def quota_day(now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    return now.astimezone(timezone.utc).strftime("%Y-%m-%d")


@dataclass
class QuotaGuard:
    kv: redis.Redis
    per_minute: int = 50
    daily_soft_limit: int = 4500
    clock: callable = time.time  # type: ignore[valid-type]

    # ---- Retry-After global ----
    def block_until(self, epoch_s: float) -> None:
        cur = float(self.kv.get("magma:blocked_until") or 0)
        if epoch_s > cur:
            self.kv.set("magma:blocked_until", epoch_s, ex=max(1, int(epoch_s - self.clock()) + 5))

    def blocked_for(self) -> float:
        return max(0.0, float(self.kv.get("magma:blocked_until") or 0) - self.clock())

    # ---- izin satu panggilan ----
    def acquire(self, endpoint: str, priority: int) -> None:
        wait = self.blocked_for()
        if wait > 0:
            raise QuotaBlocked("MAGMA meminta jeda (429 Retry-After)", wait)
        day = quota_day(datetime.fromtimestamp(self.clock(), tz=timezone.utc))
        daily_key = f"quota:{day}:total"
        total = int(self.kv.get(daily_key) or 0)
        until_reset = 86400 - self.clock() % 86400
        if total >= DAILY_LIMIT:
            raise QuotaBlocked("Batas harian MAGMA tercapai", until_reset)
        if total >= self.daily_soft_limit and priority > 1:
            raise QuotaBlocked("Kuota harian hampir habis, hanya endpoint prioritas tinggi", 3600)
        minute = int(self.clock() // 60)
        key = f"rl:{minute}"
        n = self.kv.incr(key)
        if n == 1:
            self.kv.expire(key, 120)
        if n > self.per_minute:
            raise QuotaBlocked("Batas lokal per menit tercapai", 60 - self.clock() % 60)
        total = self.kv.incr(daily_key)
        if total > DAILY_LIMIT:
            self.kv.decr(daily_key)
            raise QuotaBlocked("Batas harian MAGMA tercapai", until_reset)
        pipe = self.kv.pipeline()
        pipe.hincrby(f"quota:{day}:by_endpoint", endpoint, 1)
        pipe.expire(daily_key, 3 * 86400)
        pipe.expire(f"quota:{day}:by_endpoint", 3 * 86400)
        pipe.execute()

    def usage(self, day: str | None = None) -> dict:
        day = day or quota_day(datetime.fromtimestamp(self.clock(), tz=timezone.utc))
        total = int(self.kv.get(f"quota:{day}:total") or 0)
        per = {k: int(v) for k, v in (self.kv.hgetall(f"quota:{day}:by_endpoint") or {}).items()}
        return {
            "day_utc": day,
            "reset": "07.00 WIB (00.00 UTC)",
            "used": total,
            "limit": DAILY_LIMIT,
            "soft_limit": self.daily_soft_limit,
            "remaining": max(0, DAILY_LIMIT - total),
            "by_endpoint": dict(sorted(per.items(), key=lambda kv: -kv[1])),
            "blocked_for_s": round(self.blocked_for(), 1),
        }
