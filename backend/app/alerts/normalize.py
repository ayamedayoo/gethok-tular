"""Mengubah item MAGMA menjadi kandidat alert. Teks disalin apa adanya (byte-per-byte) dari satu field sumber.

| Jenis | text_verbatim berasal dari |
|---|---|
| VAR | laporan_terakhir.rekomendasi |
| VEN | deskripsi.visual (rekomendasi disimpan di meta) |
| VONA | description |
| EQ | rekomendasi |
| GM | rekomendasi (list baris) digabung "\\n" |
| LAPSUS | title |
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

TZ = {"WIB": 7, "WITA": 8, "WIT": 9}
TZ_IANA = {"Asia/Jakarta": "WIB", "Asia/Pontianak": "WIB", "Asia/Makassar": "WITA", "Asia/Jayapura": "WIT"}


@dataclass
class Candidate:
    source_type: str
    source_id: str
    title: str
    text_verbatim: str
    source_issued_at: datetime | None
    source_url: str | None
    volcano_code: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)


def _local(dt_str: str, tz: str = "WIB") -> datetime:
    dt = datetime.fromisoformat(dt_str)
    return dt.replace(tzinfo=timezone(timedelta(hours=TZ.get(tz, 7))))


def var_issued(noticenumber: str, tz: str = "WIB") -> datetime | None:
    """noticenumber VAR = yyyymmddHHMM (akhir periode, waktu lokal; 2400 = tengah malam)."""
    m = re.fullmatch(r"(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})", noticenumber or "")
    if not m:
        return None
    y, mo, d, h, mi = map(int, m.groups())
    base = datetime(y, mo, d, tzinfo=timezone(timedelta(hours=TZ.get(tz, 7))))
    return base + timedelta(hours=h, minutes=mi)


def from_var(item: dict, tz_by_code: dict[str, str] | None = None) -> Candidate:
    ga, lap = item["gunung_api"], item["laporan_terakhir"]
    tz = (tz_by_code or {}).get(ga["code"], "WIB")
    return Candidate(
        source_type="VAR", source_id=f"{ga['code']}:{lap['noticenumber']}",
        title=f"[Gunung {ga['nama']}] Laporan Aktivitas",
        text_verbatim=lap.get("rekomendasi") or "",
        source_issued_at=var_issued(lap["noticenumber"], tz),
        source_url=(item.get("share") or {}).get("url"), volcano_code=ga["code"],
        meta={"volcano_name": ga["nama"], "tz": tz, "level_num": ga.get("status"),
              "report_date": lap.get("tanggal"), "noticenumber": lap["noticenumber"]},
    )


def from_ven(payload: dict) -> Candidate:
    d = payload.get("data", payload)
    return Candidate(
        source_type="VEN", source_id=d["id"],
        title=f"[Gunung {d['nama_gunung_api']}] Kejadian Letusan",
        text_verbatim=(d.get("deskripsi") or {}).get("visual") or "",
        source_issued_at=_iso(d.get("iso_datetime")) or _local(d["local_datetime"], d.get("time_zone", "WIB")),
        source_url=(d.get("share") or {}).get("url"), volcano_code=d.get("code_ga"),
        meta={"volcano_name": d["nama_gunung_api"], "tz": d.get("time_zone", "WIB"),
              "status_text": d.get("tingkat_aktivitas"), "rekomendasi": d.get("rekomendasi")},
    )


def from_vona(payload: dict) -> Candidate:
    d = payload.get("data", payload)
    return Candidate(
        source_type="VONA", source_id=d["uuid"],
        title=f"[Gunung {d['volcano']}] VONA {d.get('noticenumber', '')}".strip(),
        text_verbatim=d.get("description") or "",
        source_issued_at=_iso(d.get("issued_utc")), source_url=(d.get("share") or {}).get("url"),
        volcano_code=d.get("code_id"),
        meta={"volcano_name": d["volcano"], "tz": "UTC", "color_code": d.get("cu_code"),
              "prev_color_code": d.get("prev_code"), "noticenumber": d.get("noticenumber"),
              "type": d.get("type")},
    )


def from_eq(payload: dict) -> Candidate:
    d = payload.get("data", payload)
    return Candidate(
        source_type="EQ", source_id=d["id"], title=d.get("judul") or "Kajian Gempa Bumi",
        text_verbatim=d.get("rekomendasi") or "",
        source_issued_at=_local(d["local_datetime"], d.get("time_zone", "WIB")) if d.get("local_datetime") else None,
        source_url=(d.get("share") or {}).get("url"),
        meta={"tz": d.get("time_zone", "WIB"), "place": d.get("lokasi"), "nearest": d.get("kota_terdekat"),
              "magnitude": d.get("magnitude"), "depth_km": d.get("kedalaman"),
              "tsunami_potential": d.get("berpotensi_tsunami"), "lat": d.get("latitude"), "lng": d.get("longitude")},
    )


_CITY_RX = re.compile(r"\b(Kabupaten|Kota)\s+([A-Za-z][A-Za-z .'\-]+?)(?=,|\.|$|\s+Provinsi)", re.I)


def cities_in(text: str) -> list[str]:
    return [f"{m.group(1).upper()} {m.group(2).strip().upper()}" for m in _CITY_RX.finditer(text or "")]


def from_gm(payload: dict) -> Candidate:
    d = payload.get("data", payload)
    lap = d["laporan"]
    rek = d.get("rekomendasi") or []
    return Candidate(
        source_type="GM", source_id=lap["id"], title=lap.get("judul") or "Tanggapan Gerakan Tanah",
        text_verbatim="\n".join(rek) if isinstance(rek, list) else str(rek),
        source_issued_at=_iso(lap.get("iso_datetime")), source_url=(d.get("share") or {}).get("url"),
        meta={"tz": lap.get("time_zone", "WIB"), "cities": cities_in(lap.get("judul", ""))},
    )


def from_press_release(item: dict) -> Candidate:
    v = item.get("volcano") or {}
    return Candidate(
        source_type="LAPSUS", source_id=item["id"], title=item["title"], text_verbatim=item["title"],
        source_issued_at=_iso(item.get("date")), source_url=item.get("detail_url"), volcano_code=v.get("code"),
        meta={"volcano_name": v.get("name"), "letter_number": item.get("letter_number"), "tz": "WIB"},
    )


def _iso(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
