"""Cek Keaslian (PRD F15): tanda tangan Ed25519 + log transparansi tambah-saja.

hash_n = SHA256(prev_hash || canonical_json_n); prev_hash entri pertama = 64 nol.
Tanda tangan ini milik Gethok Tular, BUKAN tanda tangan PVMBG.
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Iterable

from nacl.encoding import RawEncoder
from nacl.exceptions import BadSignatureError
from nacl.signing import SigningKey, VerifyKey

from app.core.config import get_settings

log = logging.getLogger("alerts.signer")
GENESIS = "0" * 64


def canonical(alert: dict) -> str:
    keys = ("id", "source_type", "source_id", "volcano_code", "title", "text_verbatim", "source_issued_at",
            "source_url", "simulated")
    obj = {k: alert.get(k) for k in keys}
    for k, v in obj.items():
        if isinstance(v, datetime):
            obj[k] = v.isoformat()
        elif v is not None and not isinstance(v, (str, bool, int)):
            obj[k] = str(v)
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def chain_hash(prev_hash: str, canonical_json: str) -> str:
    return hashlib.sha256(prev_hash.encode("ascii") + canonical_json.encode("utf-8")).hexdigest()


def verify_chain(entries: Iterable[dict]) -> tuple[bool, int | None]:
    """entries urut seq: {seq, canonical_json, prev_hash, hash}. Return (ok, seq_rusak_pertama)."""
    prev = GENESIS
    for e in entries:
        if e["prev_hash"] != prev or chain_hash(prev, e["canonical_json"]) != e["hash"]:
            return False, e["seq"]
        prev = e["hash"]
    return True, None


@lru_cache
def signing_key() -> SigningKey:
    st = get_settings()
    path = Path(st.ed25519_private_key_path)
    if path.exists():
        return SigningKey(base64.b64decode(path.read_text().strip()), encoder=RawEncoder)
    if not st.is_dev:
        raise RuntimeError(f"Kunci Ed25519 tidak ada di {path}; buat dengan scripts/gen_keys.py")
    key = SigningKey.generate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(base64.b64encode(bytes(key)).decode())
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    log.warning("Kunci Ed25519 dev dibuat di %s (jangan di-commit)", path)
    return key


def public_key_b64() -> str:
    return base64.b64encode(bytes(signing_key().verify_key)).decode()


def sign(canonical_json: str) -> bytes:
    return signing_key().sign(canonical_json.encode("utf-8")).signature


def verify_signature(canonical_json: str, signature: bytes, pubkey_b64: str | None = None) -> bool:
    vk = VerifyKey(base64.b64decode(pubkey_b64)) if pubkey_b64 else signing_key().verify_key
    try:
        vk.verify(canonical_json.encode("utf-8"), bytes(signature))
        return True
    except BadSignatureError:
        return False
