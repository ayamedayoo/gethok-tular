"""Kanal SMS/WhatsApp, papan videotron, dan topik wisatawan."""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets

import pytest
from sqlalchemy import select

from app.alerts import formats, normalize
from app.alerts.service import ingest
from app.core.config import get_settings
from app.core.models import AlertDelivery, Subscriber
from app.kanal import kirim, service
from tests.conftest import login
from tests.test_alerts import fx, merapi_var


@pytest.fixture
def gateway(monkeypatch):
    """SMS dan WA aktif, pengiriman ditangkap tanpa jaringan."""
    st = get_settings()
    for k, v in {"sms_gateway_url": "http://hp-desa.test:8080", "sms_gateway_user": "u", "sms_gateway_password": "p",
                 "wa_phone_number_id": "123", "wa_access_token": "t", "wa_app_secret": "rahasia-wa",
                 "wa_verify_token": "verif", "kanal_webhook_token": secrets.token_urlsafe(18),
                 "kanal_sim_numbers": "081200000001"}.items():
        monkeypatch.setattr(st, k, v)
    sent = {"sms": [], "wa": [], "wa_text": []}

    def sms(phones, text):
        sent["sms"].append((list(phones), text))
        return kirim.HasilKirim(ok=len(phones))

    def wa(phones, params):
        sent["wa"].append((list(phones), params))
        return kirim.HasilKirim(ok=len(phones))

    kirim.set_sender("sms", sms)
    kirim.set_sender("wa_template", wa)
    kirim.set_sender("wa_text", lambda p, t: sent["wa_text"].append((p, t)) or True)
    yield sent
    for n in ("sms", "wa_template", "wa_text"):
        kirim.set_sender(n, None)


def test_normalize_phone():
    assert service.normalize_phone("0812-3456-7890") == "+6281234567890"
    assert service.normalize_phone("62 812 3456 7890") == "+6281234567890"
    assert service.normalize_phone("+6281234567890") == "+6281234567890"
    for bad in ("12345", "+15551234567", "abc"):
        with pytest.raises(service.NomorTidakSah):
            service.normalize_phone(bad)


def test_sms_text_gsm7_and_length():
    class A:
        simulated = False
        meta = {"volcano_name": "Merapi", "tz": "WIB"}
        source_type = "VAR"
        source_issued_at = None
        short_code = "A1F3C2D4"
        text_verbatim = "<p>Potensi bahaya sektor selatan–barat daya sejauh 7 km. " + "Kalimat panjang. " * 40 + "</p>"
    t = formats.sms_text(A())
    assert len(t) <= formats.SMS_MAX
    t.encode("ascii")  # tidak memaksa UCS-2
    assert "Kode cek: A1F3C2D4" in t and "Bukan kanal peringatan resmi PVMBG" in t


def test_sms_commands_and_privacy(db, gateway):
    r = service.handle_command(db, "sms", "081234567890", "daftar cangkringan")
    assert r.action == "daftar" and "CANGKRINGAN" in r.text.upper()
    s = db.scalar(select(Subscriber))
    assert s.topic == "3404170" and s.phone_tail == "7890"
    assert b"0812" not in bytes(s.phone_enc) and "81234567890" not in s.phone_hash  # terenkripsi dan di-hash
    assert service.handle_command(db, "sms", "081234567890", "DAFTAR GUNUNG MERAPI").action == "daftar"
    assert service.handle_command(db, "sms", "081234567890", "DAFTAR ANTAHBERANTAH").action == "gagal"
    assert service.handle_command(db, "sms", "081234567890", "halo").action == "bantuan"
    assert service.handle_command(db, "sms", "081234567890", "BERHENTI").action == "berhenti"
    assert db.scalar(select(Subscriber).where(Subscriber.active.is_(True))) is None


def test_ingest_sends_sms_and_wa(hazards, ntfy, gateway):
    db = hazards
    service.subscribe(db, "sms", "081111111111", "3404170", "sms")          # Cangkringan
    service.subscribe(db, "sms", "081111111111", "G:MER", "sms")            # nomor sama -> satu SMS saja
    service.subscribe(db, "wa", "082222222222", "G:MER", "wa")              # wisatawan via WA
    service.subscribe(db, "sms", "083333333333", "3508020", "sms")          # kecamatan lain, tidak dikirimi
    ingest(db, [normalize.from_var(i) for i in fx("var_latest")], volcano_names={"MER": "Merapi"})  # baseline
    item = merapi_var()
    item = {**item, "laporan_terakhir": {**item["laporan_terakhir"], "noticenumber": "202612051201"}}
    ingest(db, [normalize.from_var(item)], volcano_names={"MER": "Merapi"})
    assert len(gateway["sms"]) == 1
    phones, text = gateway["sms"][0]
    assert phones == ["+6281111111111"] and "MAGMA Indonesia, PVMBG" in text
    assert gateway["wa"][0][0] == ["+6282222222222"] and len(gateway["wa"][0][1]) == 3
    chans = {d.channel for d in db.scalars(select(AlertDelivery)).all()}
    assert {"sms", "wa", "ntfy"} <= chans
    topics = {json.loads(c.request.content)["topic"] for c in ntfy.calls}
    assert "gt-kec-g-mer" in topics


def test_simulated_alert_only_to_test_numbers(db, gateway):
    from app.core.models import Alert
    service.subscribe(db, "sms", "081111111111", "3404170", "sms")
    a = Alert(source_type="VAR", source_id="sim-1", volcano_code="MER", title="x", text_verbatim="uji",
              simulated=True, meta={"volcano_name": "Merapi"})
    db.add(a)
    db.flush()
    service.deliver(db, a, ["3404170"])
    assert [p for p, _ in gateway["sms"]] == [["+6281200000001"]]


def test_sms_webhook(api, db, gateway):
    body = {"event": "sms:received", "payload": {"sender": "+6281234567890", "message": "DAFTAR CANGKRINGAN"}}
    assert api.post("/api/kanal/sms/salah", json=body).status_code == 404
    r = api.post(f"/api/kanal/sms/{get_settings().kanal_webhook_token}", json=body)
    assert r.status_code == 200 and r.json()["aksi"] == "daftar"
    assert gateway["sms"][-1][0] == ["+6281234567890"]


def test_wa_webhook_signature(api, db, gateway):
    assert api.get("/api/kanal/wa", params={"hub.mode": "subscribe", "hub.verify_token": "verif",
                                            "hub.challenge": "42"}).text == "42"
    assert api.get("/api/kanal/wa", params={"hub.mode": "subscribe", "hub.verify_token": "x",
                                            "hub.challenge": "42"}).status_code == 403
    payload = json.dumps({"entry": [{"changes": [{"value": {"messages": [
        {"from": "6281234567890", "type": "text", "text": {"body": "DAFTAR GUNUNG MERAPI"}}]}}]}]}).encode()
    sig = "sha256=" + hmac.new(b"rahasia-wa", payload, hashlib.sha256).hexdigest()
    assert api.post("/api/kanal/wa", content=payload, headers={"x-hub-signature-256": "sha256=00"}).status_code == 401
    r = api.post("/api/kanal/wa", content=payload, headers={"x-hub-signature-256": sig,
                                                            "content-type": "application/json"})
    assert r.status_code == 200 and r.json()["pesan"] == 1
    assert gateway["wa_text"][0][0] == "+6281234567890"


def test_ops_register_scope_and_mask(api, db, gateway):
    h = login(api, "desa.cangkringan")
    body = {"phone": "081234567890", "channel": "sms", "topic": "3404170", "consent": True}
    assert api.post("/api/ops/kanal/pelanggan", json={**body, "consent": False}, headers=h).status_code == 422
    r = api.post("/api/ops/kanal/pelanggan", json=body, headers=h)
    assert r.status_code == 201 and r.json()["data"]["nomor"].endswith("7890")
    assert "81234567890" not in r.text
    assert api.post("/api/ops/kanal/pelanggan", json={**body, "topic": "3508020"}, headers=h).status_code == 403
    lst = api.get("/api/ops/kanal/pelanggan", params={"topic": "3404170"}, headers=h).json()["data"]
    assert len(lst) == 1 and "81234567890" not in json.dumps(lst)
    st = api.get("/api/ops/kanal/status", headers=h).json()["data"]
    assert st["sms_aktif"] and st["pelanggan"][0]["sms"] == 1
    assert api.post("/api/ops/kanal/pelanggan", json=body).status_code == 401


def test_papan_and_wisata(api, db):
    r = api.get("/api/public/papan/3404170")
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["wilayah"]["id"] == "3404170" and "Bukan kanal peringatan resmi PVMBG" in d["disclaimer"]
    assert d["langganan"]["ketik"].startswith("DAFTAR ")
    assert api.get("/api/public/papan/99").status_code == 422
    w = api.get("/api/public/wisata/mer").json()["data"]
    assert w["topic"] == "gt-kec-g-mer" and w["sms"]["ketik"] == "DAFTAR GUNUNG MER"
    q = api.get("/api/public/wisata/MER/qr.png")
    assert q.status_code == 200 and q.content[:4] == b"\x89PNG"
    assert api.get("/api/public/kanal").json()["data"]["perintah"]
