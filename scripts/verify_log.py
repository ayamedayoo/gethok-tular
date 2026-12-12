#!/usr/bin/env python3
"""Verifikasi independen log transparansi Gethok Tular (PRD F15).

Hanya memakai pustaka standar Python + PyNaCl (untuk tanda tangan, opsional).
    python scripts/verify_log.py https://<server-gethok-tular>
Memeriksa: (1) rantai hash_n = SHA256(prev_hash || canonical_json_n), (2) tanda tangan Ed25519 tiap entri
terhadap kunci publik di /api/public/keys.
"""
import base64
import hashlib
import json
import sys
import urllib.request

GENESIS = "0" * 64


def get(url):
    with urllib.request.urlopen(url, timeout=20) as r:  # noqa: S310 - URL diberikan pengguna
        return json.loads(r.read().decode("utf-8"))["data"]


def main(base: str) -> int:
    base = base.rstrip("/")
    entries, after = [], 0
    while True:
        page = get(f"{base}/api/public/log?after_seq={after}&limit=1000")
        entries += page["entries"]
        if not page["entries"] or page["entries"][-1]["seq"] >= (page["head_seq"] or 0):
            break
        after = page["entries"][-1]["seq"]
    prev = GENESIS
    for e in entries:
        h = hashlib.sha256(prev.encode("ascii") + e["canonical_json"].encode("utf-8")).hexdigest()
        if e["prev_hash"] != prev or e["hash"] != h:
            print(f"RANTAI RUSAK di seq {e['seq']}")
            return 1
        prev = h
    print(f"Rantai utuh: {len(entries)} entri, head {prev[:16]}…")
    try:
        from nacl.exceptions import BadSignatureError
        from nacl.signing import VerifyKey
    except ImportError:
        print("PyNaCl tidak terpasang; tanda tangan tidak diperiksa (pip install pynacl).")
        return 0
    vk = VerifyKey(base64.b64decode(get(f"{base}/api/public/keys")["public_key_b64"]))
    bad = 0
    for e in entries:
        if not e.get("signature_b64"):
            bad += 1
            continue
        try:
            vk.verify(e["canonical_json"].encode("utf-8"), base64.b64decode(e["signature_b64"]))
        except BadSignatureError:
            bad += 1
            print(f"Tanda tangan tidak sah di seq {e['seq']}")
    print("Semua tanda tangan sah." if not bad else f"{bad} tanda tangan bermasalah.")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
