"""Halaman /cek (PRD F15): cocokkan teks atau kode dengan log Gethok Tular.

Hasil: `asli` (✅), `berubah` (⚠️ + selisih), `tidak_ditemukan` (❌).
Kata "resmi PVMBG" sengaja tidak dipakai: tanda tangan ini milik Gethok Tular.
"""
from __future__ import annotations

import difflib
import re

from sqlalchemy import String, cast, func, select
from sqlalchemy.orm import Session

from app.alerts import formats, signer
from app.core.config import get_settings
from app.core.models import Alert

CODE_RX = re.compile(r"(?:Kode cek:\s*|GT\|)([0-9A-Fa-f]{4,8})\b")


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip()


def renderings(a: Alert) -> list[str]:
    base = get_settings().app_base_url
    title, body = formats.push_text(a, base)
    return [f"{title}\n{body}", body, formats.mesh_text(a), formats.sms_text(a), a.text_verbatim]


def _diff(expected: str, got: str) -> list[dict]:
    sm = difflib.SequenceMatcher(a=expected.split(), b=got.split(), autojunk=False)
    out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal":
            out.append({"op": op, "asli": " ".join(expected.split()[i1:i2]), "diterima": " ".join(got.split()[j1:j2])})
    return out


def _by_code(db: Session, code: str) -> list[Alert]:
    code = code.lower()
    return list(db.scalars(select(Alert).where(func.replace(cast(Alert.id, String), "-", "").like(f"{code}%"))
                           .limit(5)).all())


def _ok(a: Alert) -> dict:
    canon = signer.canonical(_d(a))
    sig_ok = a.signature is not None and signer.verify_signature(canon, a.signature)
    return {
        "result": "asli",
        "message": (f"Pesan ini benar dikirim Gethok Tular pada {a.detected_at:%d/%m/%Y %H:%M} UTC dan isinya sama "
                    f"dengan laporan MAGMA ({a.source_type} {a.source_id})."),
        "alert_id": str(a.id), "source_url": a.source_url, "signature_valid": sig_ok, "simulated": a.simulated,
    }


def _d(a: Alert) -> dict:
    from app.alerts.service import alert_dict
    return alert_dict(a)


NOT_FOUND = {"result": "tidak_ditemukan",
             "message": "Tidak ditemukan di log Gethok Tular. Periksa langsung di MAGMA Indonesia "
                        "(https://magma.esdm.go.id)."}


def verify(db: Session, text: str | None = None, code: str | None = None) -> dict:
    if code and not text:
        hits = _by_code(db, code.strip())
        if len(hits) == 1:
            return _ok(hits[0])
        return NOT_FOUND if not hits else {"result": "ambigu", "message": "Kode cocok dengan beberapa kabar; "
                                           "tempel teks lengkap pesan.", "candidates": [str(h.id) for h in hits]}
    if not text:
        return NOT_FOUND
    m = CODE_RX.search(text)
    candidates = _by_code(db, m.group(1)) if m else []
    if not candidates:
        recent = db.scalars(select(Alert).order_by(Alert.detected_at.desc()).limit(300)).all()
        scored = sorted(((difflib.SequenceMatcher(None, _norm(a.text_verbatim)[:600], _norm(text)[:600]).ratio(), a)
                         for a in recent if a.text_verbatim), key=lambda x: -x[0])
        candidates = [a for score, a in scored[:1] if score >= 0.6]
    got = _norm(text)
    best = None
    for a in candidates:
        for r in renderings(a):
            if _norm(r) == got:
                return _ok(a)
            ratio = difflib.SequenceMatcher(None, _norm(r), got).ratio()
            if not best or ratio > best[0]:
                best = (ratio, a, r)
    if best and best[0] >= 0.6:
        ratio, a, r = best
        return {"result": "berubah",
                "message": "Mirip pesan Gethok Tular, tetapi ada perubahan. Bandingkan dengan teks asli di bawah.",
                "alert_id": str(a.id), "similarity": round(ratio, 3), "original": r, "diff": _diff(r, text),
                "source_url": a.source_url}
    return NOT_FOUND
