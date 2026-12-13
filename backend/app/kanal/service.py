"""Pelanggan SMS/WhatsApp, perintah warga lewat SMS/WA, dan penerusan kabar.

Warga mendaftar sendiri dengan SMS/WA ke nomor gerbang desa:
    DAFTAR CANGKRINGAN      -> kabar untuk kecamatan itu
    DAFTAR GUNUNG MERAPI    -> kabar untuk gunung itu (wisatawan, pendaki, sopir jip)
    BERHENTI                -> berhenti semua langganan
    CEK A1F3C2D4            -> cek keaslian pesan yang diterima
    INFO                    -> bantuan
Perangkat desa juga bisa mendaftarkan warga yang tidak bisa mengetik (lansia) setelah warga setuju lisan.

Privasi: nomor disimpan terenkripsi (Fernet). Pencarian memakai HMAC-SHA256 nomor, bukan nomor asli.
Kabar simulasi tidak pernah dikirim ke pelanggan; hanya ke nomor uji di `KANAL_SIM_NUMBERS`.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.alerts import formats
from app.core import crypto
from app.core.config import get_settings
from app.core.models import Alert, AlertDelivery, Region, Subscriber
from app.kanal import kirim

log = logging.getLogger("kanal")

PHONE_RX = re.compile(r"^\+62[0-9]{8,13}$")
VOLCANO_PREFIX = "G:"


class NomorTidakSah(ValueError):
    pass


def normalize_phone(raw: str) -> str:
    """08xx / 628xx / +62 8xx -> +628xx. Hanya nomor Indonesia."""
    s = re.sub(r"[\s\-().]", "", raw or "")
    if s.startswith("00"):
        s = "+" + s[2:]
    if s.startswith("0"):
        s = "+62" + s[1:]
    elif s.startswith("62"):
        s = "+" + s
    if not PHONE_RX.match(s):
        raise NomorTidakSah("Nomor harus nomor HP Indonesia, mis. 0812xxxxxxx")
    return s


def phone_hash(phone: str) -> str:
    key = (get_settings().jwt_secret or "gethok-dev").encode()
    return hmac.new(key, phone.encode(), hashlib.sha256).hexdigest()


def mask(tail: str) -> str:
    return f"+62•••••{tail}"


# ---------------- langganan ----------------
def subscribe(db: Session, channel: str, phone: str, topic: str, source: str, created_by=None) -> Subscriber:
    phone = normalize_phone(phone)
    h = phone_hash(phone)
    stmt = insert(Subscriber).values(
        channel=channel, phone_enc=crypto.encrypt(phone), phone_hash=h, phone_tail=phone[-4:], topic=topic,
        source=source, active=True, created_by=created_by,
    ).on_conflict_do_update(constraint="uq_subscribers",
                            set_={"active": True, "consent_at": func.now(), "source": source})
    db.execute(stmt)
    db.commit()
    return db.scalar(select(Subscriber).where(Subscriber.channel == channel, Subscriber.phone_hash == h,
                                              Subscriber.topic == topic))


def unsubscribe_all(db: Session, channel: str, phone: str) -> int:
    h = phone_hash(normalize_phone(phone))
    subs = db.scalars(select(Subscriber).where(Subscriber.channel == channel, Subscriber.phone_hash == h,
                                               Subscriber.active.is_(True))).all()
    for s in subs:
        s.active = False
    db.commit()
    return len(subs)


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def find_district(db: Session, text: str) -> Region | None:
    """Cocokkan nama kecamatan atau kode 7 digit. Nama ambigu (lebih dari satu) -> None."""
    text = text.strip()
    if re.fullmatch(r"[0-9]{7}", text):
        r = db.get(Region, text)
        return r if r and r.level == "district" else None
    key = _norm(text.removeprefix("KEC ").removeprefix("KECAMATAN "))
    if not key:
        return None
    hits = [r for r in db.scalars(select(Region).where(Region.level == "district")).all() if _norm(r.name) == key]
    return hits[0] if len(hits) == 1 else None


def find_volcano(text: str) -> tuple[str, str] | None:
    from app.magma.client import MagmaUnavailable, get_client
    from app.magma.service import MagmaService
    key = _norm(text)
    try:
        vs = MagmaService(get_client()).volcanoes().data
    except MagmaUnavailable:
        return None
    for v in vs:
        if _norm(v["name"]) == key or v["code"].lower() == key:
            return v["code"], v["name"]
    return None


def topic_label(db: Session, topic: str) -> str:
    if topic.startswith(VOLCANO_PREFIX):
        return f"Gunung {topic[2:]}"
    r = db.get(Region, topic)
    return f"Kec. {r.name.title()}" if r else topic


HELP = ("Gethok Tular: kabar gunung api dari MAGMA Indonesia (PVMBG). Ketik: DAFTAR <nama kecamatan>, "
        "DAFTAR GUNUNG <nama gunung>, BERHENTI, atau CEK <kode>. Bukan kanal peringatan resmi PVMBG.")


@dataclass
class Balasan:
    text: str
    action: str


def handle_command(db: Session, channel: str, phone: str, text: str) -> Balasan:
    """Proses SMS/WA masuk dari warga. Selalu mengembalikan balasan singkat (GSM-7 untuk SMS)."""
    msg = re.sub(r"\s+", " ", (text or "").strip()).upper()
    words = msg.split(" ", 1)
    cmd, arg = words[0], (words[1] if len(words) > 1 else "")
    try:
        normalize_phone(phone)
    except NomorTidakSah:
        return Balasan("Nomor tidak dikenali.", "tolak")
    if cmd in ("DAFTAR", "REG", "LANGGANAN"):
        if not arg:
            return Balasan("Ketik DAFTAR <nama kecamatan>, mis. DAFTAR CANGKRINGAN.", "bantuan")
        if arg.startswith("GUNUNG "):
            v = find_volcano(arg[7:])
            if not v:
                return Balasan("Nama gunung tidak dikenal. Contoh: DAFTAR GUNUNG MERAPI.", "gagal")
            subscribe(db, channel, phone, VOLCANO_PREFIX + v[0], channel)
            return Balasan(f"Terdaftar: kabar Gunung {v[1].title()}. Ketik BERHENTI untuk berhenti. "
                           "Sumber: MAGMA Indonesia, PVMBG. Bukan kanal resmi PVMBG.", "daftar")
        r = find_district(db, arg)
        if not r:
            return Balasan("Kecamatan tidak ditemukan atau ada lebih dari satu. Coba kode kecamatan 7 digit "
                           "atau hubungi perangkat desa.", "gagal")
        subscribe(db, channel, phone, r.id, channel)
        return Balasan(f"Terdaftar: kabar gunung api untuk Kec. {r.name.title()}. Ketik BERHENTI untuk "
                       "berhenti. Sumber: MAGMA Indonesia, PVMBG. Bukan kanal resmi PVMBG.", "daftar")
    if cmd in ("BERHENTI", "STOP", "UNREG"):
        n = unsubscribe_all(db, channel, phone)
        return Balasan("Langganan dihentikan." if n else "Nomor ini belum berlangganan.", "berhenti")
    if cmd == "CEK" and arg:
        from app.alerts.verify import verify
        res = verify(db, code=arg.strip()[:8]) if re.fullmatch(r"[0-9A-F]{4,8}", arg.strip()) else None
        if res and res["result"] == "asli":
            return Balasan(formats.gsm7("ASLI. " + res["message"]), "cek")
        return Balasan("Kode tidak ditemukan di log Gethok Tular. Periksa di magma.esdm.go.id.", "cek")
    return Balasan(HELP, "bantuan")


# ---------------- penerusan kabar ----------------
def _recipients(db: Session, channel: str, topics: list[str], limit: int) -> list[tuple[Subscriber, str]]:
    subs = db.scalars(select(Subscriber).where(Subscriber.channel == channel, Subscriber.active.is_(True),
                                               Subscriber.topic.in_(topics))
                      .order_by(Subscriber.created_at)).all()
    seen: set[str] = set()
    out = []
    for s in subs:
        if s.phone_hash in seen:
            continue
        seen.add(s.phone_hash)
        out.append((s, crypto.decrypt(s.phone_enc)))
        if len(out) >= limit:
            break
    return out


def sim_numbers() -> list[str]:
    out = []
    for raw in (get_settings().kanal_sim_numbers or "").split(","):
        if raw.strip():
            try:
                out.append(normalize_phone(raw))
            except NomorTidakSah:
                log.warning("nomor uji simulasi tidak sah diabaikan")
    return out


def deliver(db: Session, alert: Alert, region_ids: list[str]) -> dict[str, int]:
    """Kirim kabar ke pelanggan SMS/WA kecamatan sasaran dan pelanggan gunungnya. Dicatat di alert_deliveries."""
    st = get_settings()
    topics = list(region_ids) + ([VOLCANO_PREFIX + alert.volcano_code] if alert.volcano_code else [])
    sent: dict[str, int] = {}
    now = datetime.now(timezone.utc)
    for channel, configured in (("sms", kirim.sms_configured()), ("wa", kirim.wa_configured())):
        if not configured:
            continue
        if alert.simulated:
            recips: list[tuple[Subscriber | None, str]] = [(None, p) for p in sim_numbers()]
        else:
            recips = list(_recipients(db, channel, topics, st.kanal_max_per_alert))
        if not recips:
            continue
        phones = [p for _, p in recips]
        if channel == "sms":
            res = kirim.send_sms(phones, formats.sms_text(alert))
        else:
            res = kirim.send_wa_template(phones, formats.wa_params(alert))
        for s, _ in recips:
            if s is not None:
                s.last_sent_at = now
        db.add(AlertDelivery(alert_id=alert.id, channel=channel, target=f"{len(phones)} nomor",
                             status=f"{res.ok} ok, {res.gagal} gagal"))
        sent[channel] = res.ok
    return sent


def stats(db: Session, scope_prefixes: tuple[str, ...] = ()) -> list[dict]:
    rows = db.execute(select(Subscriber.topic, Subscriber.channel, func.count())
                      .where(Subscriber.active.is_(True)).group_by(Subscriber.topic, Subscriber.channel)).all()
    agg: dict[str, dict] = {}
    for topic, channel, n in rows:
        if scope_prefixes and not topic.startswith(VOLCANO_PREFIX) and \
                not any(topic.startswith(p) for p in scope_prefixes):
            continue
        a = agg.setdefault(topic, {"topic": topic, "label": topic_label(db, topic), "sms": 0, "wa": 0})
        a[channel] = n
    return sorted(agg.values(), key=lambda x: x["topic"])
