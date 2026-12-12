"""Klien Valkey (protokol Redis). Dipakai untuk kunci distribusi, kuota, cache singkat."""
from __future__ import annotations

from functools import lru_cache

import redis

from app.core.config import get_settings

_override: redis.Redis | None = None


@lru_cache
def _default() -> redis.Redis:
    return redis.Redis.from_url(get_settings().valkey_url, decode_responses=True)


def get_kv() -> redis.Redis:
    return _override or _default()


def set_kv_override(client: redis.Redis | None) -> None:
    """Untuk test (fakeredis)."""
    global _override
    _override = client
