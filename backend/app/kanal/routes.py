"""Endpoint kanal SMS/WA, papan videotron desa, dan langganan wisatawan per gunung."""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import logging
import uuid
from typing import Literal

import segno
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.alerts.push import topic_volcano
from app.auth.deps import Principal, ensure_region, require_roles
from app.core.config import get_settings
from app.core.db import get_db
from app.core.envelope import attribution, envelope
from app.core.models import Alert, AlertTarget, Region, Shelter, Subscriber
from app.core.ratelimit import limiter
from app.kanal import kirim, service

log = logging.getLogger("kanal.routes")

public_router = APIRouter(prefix="/api/public", tags=["kanal publik"])
hook_router = APIRouter(prefix="/api/kanal", tags=["kanal webhook"])
ops_router = APIRouter(prefix="/api/ops/kanal", tags=["kanal operator"])


# ---------------- info publik ----------------
@public_router.get("/kanal")
def kanal_info():
    st = get_settings()
    return envelope({
        "sms": {"aktif": kirim.sms_configured(), "nomor": st.kanal_sms_number_display or None},
        "whatsapp": {"aktif": kirim.wa_configured(), "nomor": st.kanal_wa_number_display or None},
        "perintah": [
            {"ketik": "DAFTAR <nama kecamatan>", "arti": "kabar untuk kecamatan, mis. DAFTAR CANGKRINGAN"},
            {"ketik": "DAFTAR GUNUNG <nama>", "arti": "kabar satu gunung, untuk wisatawan dan pendaki"},
            {"ketik": "BERHENTI", "arti": "berhenti berlangganan"},
            {"ketik": "CEK <kode>", "arti": "cek keaslian pesan yang diterima"},
        ],
        "catatan": "SMS bisa diterima HP biasa tanpa internet. Biaya kirim ditanggung pengelola gerbang (desa/BPBD).",
    })


# ---------------- webhook SMS (SMS Gateway for Android) ----------------
@hook_router.post("/sms/{token}")
@limiter.limit("120/minute")
async def sms_webhook(request: Request, token: str, db: Session = Depends(get_db)):
    st = get_settings()
    if not st.kanal_webhook_token or not hmac.compare_digest(token, st.kanal_webhook_token):
        raise HTTPException(404, "tidak ditemukan")
    try:
        body = json.loads(await request.body() or b"{}")
    except ValueError:
        raise HTTPException(400, "JSON tidak sah") from None
    if body.get("event") != "sms:received":
        return {"ok": True, "diabaikan": body.get("event")}
    p = body.get("payload") or {}
    sender, text = str(p.get("sender") or p.get("phoneNumber") or ""), str(p.get("message") or "")[:500]
    reply = service.handle_command(db, "sms", sender, text)
    if reply.action != "tolak" and kirim.sms_configured():
        kirim.send_sms([service.normalize_phone(sender)], reply.text)
    return {"ok": True, "aksi": reply.action}


# ---------------- webhook WhatsApp Cloud API ----------------
@hook_router.get("/wa")
def wa_verify(mode: str = Query("", alias="hub.mode"), token: str = Query("", alias="hub.verify_token"),
              challenge: str = Query("", alias="hub.challenge", max_length=200)):
    st = get_settings()
    if mode == "subscribe" and st.wa_verify_token and hmac.compare_digest(token, st.wa_verify_token):
        return Response(challenge, media_type="text/plain")
    raise HTTPException(403, "token salah")


@hook_router.post("/wa")
@limiter.limit("120/minute")
async def wa_webhook(request: Request, db: Session = Depends(get_db)):
    st = get_settings()
    raw = await request.body()
    sig = request.headers.get("x-hub-signature-256", "")
    if not st.wa_app_secret:
        raise HTTPException(404, "tidak ditemukan")
    expect = "sha256=" + hmac.new(st.wa_app_secret.encode(), raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expect):
        raise HTTPException(401, "tanda tangan salah")
    try:
        body = json.loads(raw or b"{}")
    except ValueError:
        raise HTTPException(400, "JSON tidak sah") from None
    n = 0
    for entry in body.get("entry", []):
        for ch in entry.get("changes", []):
            for m in (ch.get("value") or {}).get("messages", []) or []:
                if m.get("type") != "text":
                    continue
                phone = "+" + str(m.get("from", "")).lstrip("+")
                reply = service.handle_command(db, "wa", phone, str((m.get("text") or {}).get("body", ""))[:500])
                if reply.action != "tolak":
                    kirim.send_wa_text(phone, reply.text)
                n += 1
    return {"ok": True, "pesan": n}


# ---------------- operator: daftar warga ----------------
class PelangganBody(BaseModel):
    model_config = {"extra": "forbid"}
    phone: str = Field(..., min_length=8, max_length=20)
    channel: Literal["sms", "wa"] = "sms"
    topic: str = Field(..., pattern=r"^([0-9]{7}|G:[A-Z]{3,4})$")
    consent: bool


def _check_topic(db: Session, user: Principal, topic: str) -> None:
    if topic.startswith(service.VOLCANO_PREFIX):
        return
    ensure_region(user, topic)
    r = db.get(Region, topic)
    if not r or r.level != "district":
        raise HTTPException(404, "Kecamatan tidak ditemukan")


@ops_router.post("/pelanggan", status_code=201)
@limiter.limit("60/minute")
def add_subscriber(request: Request, body: PelangganBody, db: Session = Depends(get_db),
                   user: Principal = Depends(require_roles("desa", "bpbd", "admin"))):
    if not body.consent:
        raise HTTPException(422, "Warga harus setuju dahulu (persetujuan lisan dicatat petugas)")
    _check_topic(db, user, body.topic)
    try:
        s = service.subscribe(db, body.channel, body.phone, body.topic, "petugas", created_by=user.id)
    except service.NomorTidakSah as exc:
        raise HTTPException(422, str(exc)) from None
    return envelope({"id": str(s.id), "nomor": service.mask(s.phone_tail), "topic": s.topic, "channel": s.channel})


@ops_router.get("/pelanggan")
def list_subscribers(topic: str = Query(..., pattern=r"^([0-9]{7}|G:[A-Z]{3,4})$"), db: Session = Depends(get_db),
                     user: Principal = Depends(require_roles("desa", "bpbd", "admin"))):
    _check_topic(db, user, topic)
    subs = db.scalars(select(Subscriber).where(Subscriber.topic == topic, Subscriber.active.is_(True))
                      .order_by(Subscriber.created_at.desc()).limit(500)).all()
    return envelope([{"id": str(s.id), "nomor": service.mask(s.phone_tail), "channel": s.channel,
                      "sumber": s.source, "sejak": s.consent_at.isoformat() if s.consent_at else None,
                      "terakhir_dikirim": s.last_sent_at.isoformat() if s.last_sent_at else None} for s in subs])


@ops_router.delete("/pelanggan/{sub_id}")
def remove_subscriber(sub_id: uuid.UUID, db: Session = Depends(get_db),
                      user: Principal = Depends(require_roles("desa", "bpbd", "admin"))):
    s = db.get(Subscriber, sub_id)
    if not s:
        raise HTTPException(404, "tidak ditemukan")
    _check_topic(db, user, s.topic)
    s.active = False
    db.commit()
    return envelope({"id": str(s.id), "active": False})


@ops_router.get("/status")
def kanal_status(db: Session = Depends(get_db), user: Principal = Depends(require_roles("desa", "bpbd", "admin"))):
    scope = () if user.role == "admin" else user.scope
    return envelope({"sms_aktif": kirim.sms_configured(), "wa_aktif": kirim.wa_configured(),
                     "nomor_uji_simulasi": len(service.sim_numbers()), "pelanggan": service.stats(db, scope)})


@ops_router.post("/uji")
@limiter.limit("5/minute")
def kanal_test(request: Request, channel: Literal["sms", "wa"] = "sms",
               user: Principal = Depends(require_roles("bpbd", "admin"))):
    """Kirim pesan uji hanya ke nomor uji tim (KANAL_SIM_NUMBERS), bukan ke warga."""
    phones = service.sim_numbers()
    if not phones:
        raise HTTPException(409, "KANAL_SIM_NUMBERS belum diisi")
    text = "[UJI] Gethok Tular: kanal SMS/WA berfungsi. Bukan kabar gunung api."
    if channel == "sms":
        if not kirim.sms_configured():
            raise HTTPException(503, "Gerbang SMS belum diatur")
        res = kirim.send_sms(phones, text)
    else:
        if not kirim.wa_configured():
            raise HTTPException(503, "WhatsApp belum diatur")
        res = kirim.HasilKirim(ok=sum(kirim.send_wa_text(p, text) for p in phones))
        res.gagal = len(phones) - res.ok
    return envelope({"ok": res.ok, "gagal": res.gagal})


# ---------------- papan videotron desa ----------------
@public_router.get("/papan/{region_id}")
@limiter.limit("60/minute")
def papan(request: Request, region_id: str, simulated: bool = False, db: Session = Depends(get_db)):
    """Data ringkas untuk layar videotron/TV desa: kabar terakhir, status gunung terkait, pengungsian terdekat.

    Status gunung diteruskan apa adanya dari MAGMA (tidak ditafsirkan ulang). Halaman `/papan/<id>` di frontend
    memperbarui diri lewat SSE dan cocok dijalankan di mini-PC/Android box yang tersambung ke videotron.
    """
    if not region_id.isdigit() or len(region_id) != 7:
        raise HTTPException(422, "Kode kecamatan 7 digit")
    r = db.get(Region, region_id)
    if not r or r.level != "district":
        raise HTTPException(404, "Kecamatan tidak ditemukan")
    rows = db.scalars(select(Alert).join(AlertTarget, AlertTarget.alert_id == Alert.id)
                      .where(AlertTarget.region_id == region_id, Alert.simulated.is_(simulated))
                      .order_by(Alert.source_issued_at.desc()).limit(5)).all()
    from app.alerts import formats
    from app.magma.service import strip_html
    kabar = [{"id": str(a.id), "judul": formats.headline(a), "ringkas": formats.cut_at_sentence(
        strip_html(a.text_verbatim), 280)[0], "kode_cek": a.short_code,
        "gunung": a.volcano_code, "waktu": a.source_issued_at.isoformat() if a.source_issued_at else None}
        for a in rows]
    codes = sorted({a.volcano_code for a in rows if a.volcano_code})
    gunung = []
    status_attribution = None
    if codes and not simulated:
        try:
            from app.magma.client import get_client
            from app.magma.service import MagmaService
            status = MagmaService(get_client()).volcanoes()
            status_attribution = status.attribution()
            for v in status.data:
                if v["code"] in codes:
                    gunung.append({"kode": v["code"], "nama": v["name"], "level": v.get("level"),
                                   "status": v["status_text"], "sejak": v["level_since"]})
        except Exception as exc:  # noqa: BLE001 - papan tetap tampil walau MAGMA tak terjangkau
            log.warning("status gunung untuk papan gagal: %s", exc)
    shelters = db.scalars(select(Shelter).where(Shelter.region_id == region_id).order_by(Shelter.name)
                          .limit(4)).all()
    pengungsian = [{"nama": s.name, "kapasitas": s.capacity, "titik_kumpul": s.is_assembly_point}
                   for s in shelters]
    st = get_settings()
    return envelope({
        "wilayah": {"id": r.id, "nama": r.name.title()},
        "kabar": kabar, "gunung": gunung, "status_attribution": status_attribution, "pengungsian": pengungsian,
        "langganan": {"sms": st.kanal_sms_number_display or None, "wa": st.kanal_wa_number_display or None,
                      "ketik": f"DAFTAR {r.name.upper()}"},
        "disclaimer": "Sumber: MAGMA Indonesia, PVMBG. Bukan kanal peringatan resmi PVMBG. "
                      "Ikuti arahan BPBD dan perangkat desa.",
    }, attribution(rows[0].detected_at if rows else None, stale_after_s=10 ** 9), simulated)


# ---------------- wisatawan per gunung (topik ntfy + SMS) ----------------
@public_router.get("/wisata/{code}")
def wisata(code: str):
    code = code.upper()
    if not code.isalpha() or not 3 <= len(code) <= 4:
        raise HTTPException(422, "Kode gunung 3-4 huruf")
    st = get_settings()
    topic = topic_volcano(code, False)
    url = f"{st.ntfy_public_url.rstrip('/')}/{topic}"
    return envelope({"gunung": code, "topic": topic, "ntfy_url": url, "qr_png": f"/api/public/wisata/{code}/qr.png",
                     "sms": {"nomor": st.kanal_sms_number_display or None, "ketik": f"DAFTAR GUNUNG {code}"},
                     "petunjuk": ["Pindai QR di basecamp, loket tiket, atau jip wisata.",
                                  "Tanpa akun, tanpa data pribadi. Berhenti kapan saja dari aplikasi ntfy.",
                                  "Tidak punya internet? Kirim SMS DAFTAR GUNUNG ke nomor gerbang desa."]})


@public_router.get("/wisata/{code}/qr.png")
def wisata_qr(code: str):
    code = code.upper()
    if not code.isalpha() or not 3 <= len(code) <= 4:
        raise HTTPException(422, "Kode gunung 3-4 huruf")
    st = get_settings()
    buf = io.BytesIO()
    segno.make(f"{st.ntfy_public_url.rstrip('/')}/{topic_volcano(code, False)}", error="m").save(
        buf, kind="png", scale=8, border=2)
    return Response(buf.getvalue(), media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})
