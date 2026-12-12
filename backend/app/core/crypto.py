"""Enkripsi kolom sensitif (Fernet). Kunci hanya dari env FERNET_KEY."""
from __future__ import annotations

from functools import lru_cache

from cryptography.fernet import Fernet

from app.core.config import get_settings


@lru_cache
def _fernet() -> Fernet:
    key = get_settings().fernet_key
    if not key:
        raise RuntimeError("FERNET_KEY belum diisi (lihat .env.example)")
    return Fernet(key.encode())


def encrypt(text: str) -> bytes:
    return _fernet().encrypt(text.encode("utf-8"))


def decrypt(blob: bytes) -> str:
    return _fernet().decrypt(bytes(blob)).decode("utf-8")
