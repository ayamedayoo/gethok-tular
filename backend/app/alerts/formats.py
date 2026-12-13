"""Format pesan keluar: push (F05), mesh (F13), naskah pengumuman (F17).

Semua format memuat sumber, waktu, dan keterangan bukan kanal resmi. Teks rekomendasi tidak diubah,
hanya dipotong rapi di batas kalimat bila terlalu panjang (tautan detail selalu ada).
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from app.alerts.normalize import TZ
from app.magma.service import strip_html

FOOTER = "Sumber: MAGMA Indonesia, PVMBG · Bukan kanal peringatan resmi PVMBG"
PUSH_MAX = 400
MESH_MAX = 200
SIM_PREFIX = "[SIMULASI] "

KIND_LABEL = {"VAR": "Laporan Aktivitas", "VEN": "Kejadian Letusan", "VONA": "VONA",
              "EQ": "Kajian Gempa Bumi", "GM": "Tanggapan Gerakan Tanah", "LAPSUS": "Laporan Khusus"}


def local_time(dt: datetime | None, tz: str = "WIB") -> str:
    if dt is None:
        return "waktu tidak tercantum"
    if tz == "UTC":
        return dt.astimezone(timezone.utc).strftime("%d/%m %H:%M UTC")
    offs = TZ.get(tz, 7)
    return dt.astimezone(timezone(timedelta(hours=offs))).strftime("%d/%m %H:%M ") + (tz if tz in TZ else "WIB")


def cut_at_sentence(text: str, limit: int) -> tuple[str, bool]:
    text = text.strip()
    if len(text) <= limit:
        return text, False
    window = text[:limit]
    # batas kalimat: titik/tanda seru/tanya diikuti spasi/baris baru, atau akhir butir bernomor
    ends = [m.end() for m in re.finditer(r"[.!?](?=\s)|\n", window)]
    cut = ends[-1] if ends and ends[-1] > limit * 0.4 else window.rfind(" ")
    if cut <= 0:
        cut = limit
    return text[:cut].rstrip() + " …", True


def headline(alert) -> str:
    tz = (alert.meta or {}).get("tz", "WIB")
    kind = KIND_LABEL.get(alert.source_type, alert.source_type)
    vname = (alert.meta or {}).get("volcano_name")
    head = f"[Gunung {vname}] {kind}" if vname else kind
    return f"{head} {local_time(alert.source_issued_at, tz)}"


def detail_url(base_url: str, alert) -> str:
    return f"{base_url.rstrip('/')}/kabar/{alert.id}"


def push_text(alert, base_url: str) -> tuple[str, str]:
    """Return (judul, isi) untuk ntfy."""
    body, cut = cut_at_sentence(strip_html(alert.text_verbatim), PUSH_MAX)
    title = (SIM_PREFIX if alert.simulated else "") + headline(alert)
    msg = "\n".join([
        body,
        f"Selengkapnya: {detail_url(base_url, alert)}",
        f"Kode cek: {alert.short_code} ({base_url.rstrip('/')}/cek)",
        FOOTER,
    ])
    return title, msg


SMS_MAX = 306          # 2 SMS GSM-7 bersambung
SMS_FOOTER = "Sumber: MAGMA Indonesia, PVMBG. Bukan kanal peringatan resmi PVMBG."
_GSM = str.maketrans({"·": "-", "…": "...", "–": "-", "—": "-", "“": '"', "”": '"', "‘": "'", "’": "'",
                      "°": " derajat", "²": "2", "³": "3"})


def gsm7(text: str) -> str:
    """Ganti karakter yang memaksa SMS ke UCS-2 (70 karakter per SMS)."""
    return text.translate(_GSM).encode("ascii", "ignore").decode("ascii")


def sms_text(alert) -> str:
    """Kabar untuk HP biasa tanpa internet: judul, ringkas, kode cek, sumber. Teks rekomendasi tidak diubah."""
    head = gsm7(("SIMULASI " if alert.simulated else "") + headline(alert))
    tail = f"Kode cek: {alert.short_code}. {SMS_FOOTER}"
    room = SMS_MAX - len(head) - len(tail) - 2
    body, _ = cut_at_sentence(gsm7(strip_html(alert.text_verbatim)), max(40, room))
    return "\n".join([head, gsm7(body), tail])


def wa_params(alert) -> list[str]:
    """Parameter templat WhatsApp {{1}} judul, {{2}} isi, {{3}} kode cek (tanpa baris baru, aturan Meta)."""
    one_line = lambda t: re.sub(r"\s+", " ", t).strip()  # noqa: E731
    body, _ = cut_at_sentence(strip_html(alert.text_verbatim), 700)
    head = ("[SIMULASI] " if alert.simulated else "") + headline(alert)
    return [one_line(head), one_line(body), alert.short_code]


def mesh_text(alert, level_label: str | None = None) -> str:
    """GT|A1F3|MERAPI L3|<ringkas>|10/12 12:00|MAGMA-PVMBG bukan kanal resmi  (<= 200 byte)."""
    vname = ((alert.meta or {}).get("volcano_name") or alert.source_type).upper()
    lvl = f" {level_label}" if level_label else ""
    when = local_time(alert.source_issued_at, (alert.meta or {}).get("tz", "WIB")).rsplit(" ", 1)[0]
    prefix = "SIM|" if alert.simulated else ""
    fixed = [f"{prefix}GT", alert.short_code[:4], f"{vname}{lvl}", "", when, "MAGMA-PVMBG bukan kanal resmi"]
    room = MESH_MAX - len("|".join(fixed).encode("utf-8"))
    rec = re.sub(r"\s+", " ", strip_html(alert.text_verbatim)).strip().replace("|", "/")
    if len(rec.encode("utf-8")) > room:
        rec = rec.encode("utf-8")[: max(0, room - 3)].decode("utf-8", "ignore").rstrip() + "…"
    fixed[3] = rec
    out = "|".join(fixed)
    assert len(out.encode("utf-8")) <= MESH_MAX
    return out


def announcement(alert, district_name: str, status_text: str | None) -> str:
    """Naskah ±30 detik untuk pengeras suara/HT (F17). Template, bukan AI."""
    tz = (alert.meta or {}).get("tz", "WIB")
    when = local_time(alert.source_issued_at, tz)
    vname = (alert.meta or {}).get("volcano_name")
    rec = strip_html(alert.text_verbatim)
    lines = [f"Perhatian, warga Kecamatan {district_name.title()}."]
    if vname:
        st = f", Gunung {vname} berstatus {status_text}" if status_text else f", ada kabar tentang Gunung {vname}"
        lines.append(f"Menurut MAGMA Indonesia dari PVMBG, pada {when}{st}.")
    else:
        lines.append(f"Menurut MAGMA Indonesia dari PVMBG, pada {when}, terbit {KIND_LABEL.get(alert.source_type)}.")
    lines.append(f"Rekomendasi resmi: {rec}")
    lines.append("Ikuti arahan petugas desa dan BPBD. Pengumuman ini diteruskan, bukan peringatan resmi PVMBG.")
    if alert.simulated:
        lines.insert(0, "INI LATIHAN SIMULASI, BUKAN KEJADIAN NYATA.")
    return "\n".join(lines)
