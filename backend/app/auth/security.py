"""Argon2id + JWT (PRD F11)."""
from __future__ import annotations

import logging
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import get_settings

log = logging.getLogger("auth")
_ph = PasswordHasher()  # argon2id, parameter bawaan argon2-cffi (RFC 9106 low-memory)

ACCESS_TTL = timedelta(minutes=30)
REFRESH_TTL = timedelta(days=7)
ROLES = ("admin", "bpbd", "desa", "posko", "pengamat")


def hash_password(pw: str) -> str:
    return _ph.hash(pw)


def verify_password(hash_: str, pw: str) -> bool:
    try:
        return _ph.verify(hash_, pw)
    except (VerifyMismatchError, InvalidHashError):
        return False


@lru_cache
def _secret() -> str:
    st = get_settings()
    if st.jwt_secret:
        return st.jwt_secret
    if not st.is_dev:
        raise RuntimeError("JWT_SECRET wajib diisi di staging/produksi")
    log.warning("JWT_SECRET kosong: memakai kunci acak sementara (hanya dev)")
    return secrets.token_urlsafe(48)


def make_access(user_id: uuid.UUID, role: str, scope: list[str]) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user_id), "role": role, "scope": scope, "typ": "access",
                       "iat": now, "exp": now + ACCESS_TTL}, _secret(), algorithm="HS256")


def make_refresh(user_id: uuid.UUID) -> tuple[str, str]:
    now = datetime.now(timezone.utc)
    jti = secrets.token_urlsafe(16)
    tok = jwt.encode({"sub": str(user_id), "typ": "refresh", "jti": jti, "iat": now,
                      "exp": now + REFRESH_TTL}, _secret(), algorithm="HS256")
    return tok, jti


def decode(token: str, typ: str) -> dict:
    data = jwt.decode(token, _secret(), algorithms=["HS256"], options={"require": ["exp", "sub", "typ"]})
    if data.get("typ") != typ:
        raise jwt.InvalidTokenError("jenis token salah")
    return data
