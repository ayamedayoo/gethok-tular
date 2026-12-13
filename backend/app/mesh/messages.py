"""Format pesan Kentongan Mesh (PRD F13/F14, Bagian 12). Fungsi murni, mudah diuji.

Turun (≤ 200 byte, payload teks Meshtastic):
    GT|A1F3|MERAPI L3|Radius 3km dr puncak|10/12 12:00|MAGMA-PVMBG bukan kanal resmi
Naik (dari tombol/canned message node):
    GTR|{node_id}|{kode}|{n}|{lat,lng opsional}     kode 1 = evakuasi selesai, 2 = butuh jemput, 3 = jalan putus
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timedelta, timezone

MAX_BYTES = 200
FOOTER = "MAGMA-PVMBG bukan kanal resmi"
SIM_PREFIX = "[SIMULASI] "
WIB = timezone(timedelta(hours=7))
REPORT_CODES = {1: "Evakuasi selesai", 2: "Butuh jemput", 3: "Jalan putus"}

_ABBR = [(r"\bdari\b", "dr"), (r"\bkilometer\b", "km"), (r"\s*km\b", "km"), (r"\bmasyarakat\b", "warga"),
         (r"\btidak\b", "tdk"), (r"\bdengan\b", "dg"), (r"\byang\b", "yg"), (r"\bpuncak\b", "puncak"),
         (r"\bGunung\b", "G."), (r"\bsektor\b", "sektor")]


def _ascii(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")


def summarize(recommendation: str, limit: int) -> str:
    """Ambil inti rekomendasi: kalimat pertama yang menyebut radius/sektor/jarak, disingkat."""
    t = _ascii(re.sub(r"\s+", " ", recommendation or "")).replace("[SIMULASI]", "").strip()
    sentences = re.split(r"(?<=[.;])\s+", t)
    pick = next((s for s in sentences if re.search(r"(radius|sektor|km)", s, re.I)), sentences[0] if sentences else "")
    m = re.search(r"((?:dalam |pada )?(?:radius|sektor)[^.;]*)", pick, re.I)
    core = (m.group(1) if m else pick).strip()
    for pat, rep in _ABBR:
        core = re.sub(pat, rep, core, flags=re.I)
    core = core[0].upper() + core[1:] if core else core
    core = core.replace("|", "/")
    if len(core.encode()) > limit:
        core = core.encode()[: max(0, limit - 3)].decode("ascii", "ignore").rstrip() + "..."
    return core


def alert_text(short_code: str, volcano_name: str | None, level: int | None, recommendation: str,
               issued_at: datetime | None, simulated: bool) -> str:
    when = (issued_at or datetime.now(timezone.utc)).astimezone(WIB).strftime("%d/%m %H:%M")
    head = (volcano_name or "").upper().replace("|", " ")[:18].strip()
    lvl = f" L{level}" if level else ""
    prefix = SIM_PREFIX if simulated else ""
    fixed = f"{prefix}GT|{short_code[:4].upper()}|{_ascii(head)}{lvl}||{when}|{FOOTER}"
    room = MAX_BYTES - len(fixed.encode())
    body = summarize(recommendation, room)
    text = f"{prefix}GT|{short_code[:4].upper()}|{_ascii(head)}{lvl}|{body}|{when}|{FOOTER}"
    assert len(text.encode()) <= MAX_BYTES and FOOTER in text
    return text


_REPORT = re.compile(r"^GTR\|([A-Za-z0-9!_\-]{1,20})\|([123])\|(\d{0,3})(?:\|(-?\d{1,2}\.\d+),(-?\d{1,3}\.\d+))?\s*$")


def parse_report(raw: str) -> dict | None:
    m = _REPORT.match((raw or "").strip())
    if not m:
        return None
    node, code, n, lat, lng = m.groups()
    out = {"node_id": node, "code": int(code), "people": int(n) if n else None, "lat": None, "lng": None}
    if lat and lng:
        la, lo = float(lat), float(lng)
        if -11 <= la <= 6 and 95 <= lo <= 141:
            out["lat"], out["lng"] = la, lo
    return out
