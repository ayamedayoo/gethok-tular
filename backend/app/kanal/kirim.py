"""Pengirim pesan keluar.

- SMS: SMS Gateway for Android (Apache-2.0, https://github.com/capcom6/android-sms-gateway). Satu HP Android
  dengan kartu SIM biasa di kantor desa/BPBD menjadi gerbang SMS; API lokal `POST /message` (Basic auth),
  atau server cloud/privat dengan API yang sama. Tidak perlu kontrak operator.
- WhatsApp: WhatsApp Business Cloud API (Meta, layanan proprietary, opsional). Pesan pertama ke warga wajib
  memakai templat yang disetujui Meta; balasan dalam 24 jam setelah warga mengirim pesan boleh teks bebas.

Kedua pengirim bisa diganti lewat `set_sender` (dipakai test) sehingga test tidak pernah menyentuh jaringan.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Callable

import httpx

from app.core.config import get_settings

log = logging.getLogger("kanal.kirim")

SMS_BATCH = 50


@dataclass
class HasilKirim:
    ok: int = 0
    gagal: int = 0


def sms_configured() -> bool:
    st = get_settings()
    return bool(st.sms_gateway_url and st.sms_gateway_user and st.sms_gateway_password)


def wa_configured() -> bool:
    st = get_settings()
    return bool(st.wa_phone_number_id and st.wa_access_token)


def _sms_http(phones: list[str], text: str) -> HasilKirim:
    st = get_settings()
    url = st.sms_gateway_url.rstrip("/") + "/message"
    res = HasilKirim()
    with httpx.Client(timeout=15, auth=(st.sms_gateway_user, st.sms_gateway_password)) as cl:
        for i in range(0, len(phones), SMS_BATCH):
            batch = phones[i:i + SMS_BATCH]
            try:
                r = cl.post(url, json={"textMessage": {"text": text}, "phoneNumbers": batch})
                if r.status_code < 300:
                    res.ok += len(batch)
                else:
                    log.error("gateway SMS menolak: %s", r.status_code)
                    res.gagal += len(batch)
            except httpx.HTTPError as exc:
                log.error("gateway SMS gagal: %s", exc)
                res.gagal += len(batch)
    return res


def _wa_post(payload: dict) -> bool:
    st = get_settings()
    url = f"https://graph.facebook.com/{st.wa_api_version}/{st.wa_phone_number_id}/messages"
    try:
        r = httpx.post(url, json={"messaging_product": "whatsapp", **payload}, timeout=15,
                       headers={"Authorization": f"Bearer {st.wa_access_token}"})
        if r.status_code >= 300:
            log.error("WhatsApp menolak: %s", r.status_code)
        return r.status_code < 300
    except httpx.HTTPError as exc:
        log.error("WhatsApp gagal: %s", exc)
        return False


def _wa_template_http(phones: list[str], params: list[str]) -> HasilKirim:
    st = get_settings()
    res = HasilKirim()
    comp = [{"type": "body", "parameters": [{"type": "text", "text": p} for p in params]}]
    for ph in phones:
        ok = _wa_post({"to": ph.lstrip("+"), "type": "template",
                       "template": {"name": st.wa_template, "language": {"code": "id"}, "components": comp}})
        res.ok += int(ok)
        res.gagal += int(not ok)
    return res


def _wa_text_http(phone: str, text: str) -> bool:
    return _wa_post({"to": phone.lstrip("+"), "type": "text", "text": {"body": text, "preview_url": False}})


_senders: dict[str, Callable] = {"sms": _sms_http, "wa_template": _wa_template_http, "wa_text": _wa_text_http}


def set_sender(name: str, fn: Callable | None) -> None:
    """Ganti pengirim (test). `None` mengembalikan pengirim HTTP asli."""
    default = {"sms": _sms_http, "wa_template": _wa_template_http, "wa_text": _wa_text_http}
    _senders[name] = fn or default[name]


def send_sms(phones: list[str], text: str) -> HasilKirim:
    if not phones:
        return HasilKirim()
    return _senders["sms"](phones, text)


def send_wa_template(phones: list[str], params: list[str]) -> HasilKirim:
    if not phones:
        return HasilKirim()
    return _senders["wa_template"](phones, params)


def send_wa_text(phone: str, text: str) -> bool:
    return bool(_senders["wa_text"](phone, text))
