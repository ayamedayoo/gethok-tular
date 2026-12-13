"""Pengelola token MAGMA (PRD F01).

Aturan MAGMA: login maksimal 1x per jam, token berlaku sepanjang masa langganan.
- Token dibaca dari penyimpanan dulu; login hanya bila belum ada.
- Respons 401/403: login ulang hanya bila login terakhir >= 60 menit lalu; selain itu sistem `degraded`.
- Kunci distribusi (SET NX) supaya hanya satu proses yang login.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Protocol

import redis

log = logging.getLogger("magma.token")

LOGIN_COOLDOWN_S = 3600


class TokenStore(Protocol):
    def load(self) -> tuple[str | None, datetime | None]: ...
    def save(self, token: str | None, logged_in_at: datetime, days_remaining: int | None) -> None: ...


class LoginFn(Protocol):
    def __call__(self) -> tuple[str, int | None]: ...


class TokenUnavailable(RuntimeError):
    pass


@dataclass
class MemoryTokenStore:
    token: str | None = None
    logged_in_at: datetime | None = None
    days_remaining: int | None = None

    def load(self):
        return self.token, self.logged_in_at

    def save(self, token, logged_in_at, days_remaining):
        self.token, self.logged_in_at, self.days_remaining = token, logged_in_at, days_remaining


class DbTokenStore:
    """Token disimpan terenkripsi (Fernet) di tabel magma_token."""

    def load(self):
        from app.core.crypto import decrypt
        from app.core.db import session_scope
        from app.core.models import MagmaToken

        with session_scope() as s:
            row = s.get(MagmaToken, 1)
            if not row or not row.token_enc:
                return None, row.logged_in_at if row else None
            return decrypt(row.token_enc), row.logged_in_at

    def save(self, token, logged_in_at, days_remaining):
        from app.core.crypto import encrypt
        from app.core.db import session_scope
        from app.core.models import MagmaToken

        with session_scope() as s:
            row = s.get(MagmaToken, 1) or MagmaToken(id=1)
            row.token_enc = encrypt(token) if token is not None else None
            row.logged_in_at = logged_in_at
            row.days_remaining = days_remaining
            s.add(row)


@dataclass
class TokenManager:
    store: TokenStore
    login_fn: LoginFn
    kv: redis.Redis
    clock: callable = time.time  # type: ignore[valid-type]
    _token: str | None = field(default=None, init=False)
    _logged_in_at: datetime | None = field(default=None, init=False)
    login_count: int = field(default=0, init=False)

    def _now(self) -> datetime:
        return datetime.fromtimestamp(self.clock(), tz=timezone.utc)

    def _since_login_s(self) -> float:
        if self._logged_in_at is None:
            return float("inf")
        return (self._now() - self._logged_in_at).total_seconds()

    def get(self) -> str:
        if self._token:
            return self._token
        self._token, self._logged_in_at = self.store.load()
        if self._token:
            return self._token
        return self._login("token belum ada")

    def on_unauthorized(self) -> str:
        """Dipanggil saat MAGMA membalas 401/403."""
        self._token, self._logged_in_at = self.store.load()  # mungkin proses lain sudah login
        if self._since_login_s() < LOGIN_COOLDOWN_S:
            self.kv.set("magma:degraded", "token ditolak; login ulang ditahan < 60 menit", ex=900)
            log.error("MAGMA menolak token dan login terakhir < 60 menit; sistem degraded")
            raise TokenUnavailable("login ditahan (batas 1x/jam)")
        return self._login("token ditolak")

    def _login(self, reason: str) -> str:
        if self._since_login_s() < LOGIN_COOLDOWN_S:
            raise TokenUnavailable("login ditahan (batas 1x/jam)")
        if not self.kv.set("magma:login_lock", "1", nx=True, ex=60):
            raise TokenUnavailable("proses lain sedang login")
        try:
            # DB tetap menyimpan percobaan yang gagal walaupun Valkey kosong setelah restart.
            _, persisted_attempt = self.store.load()
            if persisted_attempt and (self._now() - persisted_attempt).total_seconds() < LOGIN_COOLDOWN_S:
                raise TokenUnavailable("login ditahan; percobaan tersimpan < 60 menit lalu")
            last = self.kv.get("magma:last_login_epoch")
            if last and self.clock() - float(last) < LOGIN_COOLDOWN_S:
                raise TokenUnavailable("login ditahan; proses lain login < 60 menit lalu")
            attempted_at = self._now()
            self.store.save(None, attempted_at, None)
            self._token, self._logged_in_at = None, attempted_at
            self.kv.set("magma:last_login_epoch", self.clock(), ex=2 * LOGIN_COOLDOWN_S)
            log.warning("Login MAGMA (%s)", reason)
            token, days = self.login_fn()
            self.login_count += 1
            self._token, self._logged_in_at = token, self._now()
            self.store.save(token, self._logged_in_at, days)
            self.kv.delete("magma:degraded")
            if days is not None:
                self.kv.set("magma:days_remaining", days)
            return token
        finally:
            self.kv.delete("magma:login_lock")
