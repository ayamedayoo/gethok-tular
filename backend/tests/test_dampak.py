"""Ukuran keberhasilan, edukasi warga, dan pengumuman suara."""
from __future__ import annotations

import io
import wave
from datetime import date, datetime, timedelta, timezone

import pytest

from app.core.models import Alert, AlertDelivery, MeshNode, QuotaUsage
from app.dampak import metrics, suara
from tests.conftest import login
from tests.test_api import merapi_alert  # noqa: F401  (fixture)
from tests.test_evac import valhalla  # noqa: F401  (fixture)

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def _alert(db, sid, issued_min_ago, detected_after_s, simulated=False):
    issued = NOW - timedelta(minutes=issued_min_ago)
    a = Alert(source_type="VAR", source_id=sid, volcano_code="MER", title="t", text_verbatim="x",
              source_issued_at=issued, detected_at=issued + timedelta(seconds=detected_after_s), simulated=simulated)
    db.add(a)
    db.flush()
    return a


def _deliv(db, a, channel, after_detect_s, ack_after_s=None):
    sent = a.detected_at + timedelta(seconds=after_detect_s)
    db.add(AlertDelivery(alert_id=a.id, channel=channel, target="t", status="ok", sent_at=sent,
                         ack_at=sent + timedelta(seconds=ack_after_s) if ack_after_s is not None else None))


# ---------------- ukuran keberhasilan ----------------
def test_summarize_percentiles_and_outliers():
    s = metrics.summarize([10, 20, 30, 40, 50, -5, 10 ** 9])
    assert s == {"n": 5, "median_s": 30, "p90_s": 46.0, "max_s": 50}
    assert metrics.summarize([])["n"] == 0


def test_impact_latencies_ack_and_api_coverage(db):
    a1 = _alert(db, "A1", 60, 90)
    a2 = _alert(db, "A2", 30, 150)
    _alert(db, "S1", 10, 5, simulated=True)                  # tidak ikut di mode biasa
    _deliv(db, a1, "ntfy", 4)
    _deliv(db, a1, "mesh", 6, ack_after_s=20)
    _deliv(db, a2, "ntfy", 2)
    _deliv(db, a2, "mesh", 8)                                # tanpa ACK
    db.add_all([QuotaUsage(day=date(2026, 12, 13), endpoint="var_latest", count=40),
                QuotaUsage(day=date(2026, 12, 13), endpoint="volcano_status_date", count=12),
                QuotaUsage(day=date(2026, 12, 13), endpoint="login", count=1)])
    db.commit()

    m = metrics.compute(db, False, now=NOW)
    assert m["alerts"] == {"total": 2, "by_type": {"VAR": 2}}
    assert m["detect_lag"]["n"] == 2 and m["detect_lag"]["median_s"] == 120.0
    assert m["send_lag_by_channel"]["ntfy"]["max_s"] == 4.0
    assert m["end_to_end"]["n"] == 2 and m["end_to_end"]["max_s"] == 152.0   # 150 dtk deteksi + 2 dtk kirim
    assert m["kentongan_ack"] == {"sent": 2, "acked": 1, "rate": 0.5,
                                  "lag": {"n": 1, "median_s": 20.0, "p90_s": 20.0, "max_s": 20.0}}
    ep = m["magma_endpoints"]
    assert ep["called"] == 2 and list(ep["calls"]) == ["var_latest", "volcano_status_date"]
    assert "login" not in ep["calls"] and ep["registered"] == len(ep["not_called"]) + 2

    assert metrics.compute(db, True, now=NOW)["alerts"]["total"] == 1


def test_impact_endpoint_public(api, db):
    r = api.get("/api/public/impact")
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["window_days"] == 30 and "end_to_end" in d and d["magma_endpoints"]["registered"] > 30
    assert api.get("/api/public/impact", params={"days": 0}).status_code == 422


def test_failed_deliveries_and_separate_duplicate_ack_do_not_inflate_impact(db):
    a = _alert(db, "ACK-REGRESSION", 60, 90)
    region = "3404170"
    db.add(MeshNode(id="audit-node", name="Node uji", region_id=region))
    _deliv(db, a, "ntfy", 4)
    sent = a.detected_at + timedelta(seconds=6)
    db.add_all([
        AlertDelivery(alert_id=a.id, channel="ntfy", target="gagal", status="gagal",
                      sent_at=a.detected_at + timedelta(seconds=1)),
        AlertDelivery(alert_id=a.id, channel="mesh", target=f"gt/v1/{region}/down/alert", status="terkirim",
                      sent_at=sent),
        AlertDelivery(alert_id=a.id, channel="mesh", target=f"gt/v1/{region}/down/alert", status="terkirim",
                      sent_at=sent + timedelta(seconds=10)),
        AlertDelivery(alert_id=a.id, channel="mesh", target="gagal", status="gagal", sent_at=sent),
        *[AlertDelivery(alert_id=a.id, channel="mesh", target="node:audit-node", status="ack",
                        sent_at=sent + timedelta(seconds=n), ack_at=sent + timedelta(seconds=n)) for n in (20, 25)],
    ])
    db.commit()
    m = metrics.compute(db, False, now=NOW)
    assert m["end_to_end"]["median_s"] == 94
    assert m["send_lag_by_channel"]["ntfy"]["median_s"] == 4
    assert m["delivery_failures"] == {"ntfy": 1, "mesh": 1}
    assert m["kentongan_ack"] == {"sent": 1, "acked": 1, "rate": 1,
                                  "lag": {"n": 1, "median_s": 20.0, "p90_s": 20.0, "max_s": 20.0}}


def test_ack_for_another_region_or_before_delivery_does_not_confirm_broadcast(db):
    a = _alert(db, "ACK-SCOPE", 60, 90)
    sent = a.detected_at + timedelta(seconds=6)
    db.add_all([
        MeshNode(id="other-node", name="Wilayah lain", region_id="9999999"),
        MeshNode(id="early-node", name="ACK lama", region_id="3404170"),
        AlertDelivery(alert_id=a.id, channel="mesh", target="gt/v1/3404170/down/alert", status="terkirim",
                      sent_at=sent),
        AlertDelivery(alert_id=a.id, channel="mesh", target="node:other-node", status="ack", sent_at=sent,
                      ack_at=sent + timedelta(seconds=20)),
        AlertDelivery(alert_id=a.id, channel="mesh", target="node:early-node", status="ack", sent_at=sent,
                      ack_at=sent - timedelta(seconds=10)),
    ])
    db.commit()
    m = metrics.compute(db, False, now=NOW)
    assert m["kentongan_ack"]["sent"] == 1 and m["kentongan_ack"]["acked"] == 0


# ---------------- edukasi ----------------
def test_edukasi_content(api, db):
    d = api.get("/api/public/edukasi").json()["data"]
    assert [t["status"] for t in d["tingkat_aktivitas"]] == ["Normal", "Waspada", "Siaga", "Awas"]
    assert "bukan peringatan" in d["label"] and d["rujukan_status"].startswith("https://magma.esdm.go.id")
    assert all(0 <= q["jawaban"] < len(q["pilihan"]) for q in d["kuis"])
    assert any("Masker" in i["item"] for i in d["tas_siaga"])


def test_latihan_rute_avoids_fictional_zone(api, db, valhalla):  # noqa: F811
    r = api.get("/api/public/edukasi/latihan-rute", params={"from": "-7.58,110.44", "volcano": "MER",
                                                            "radius_km": 7})
    assert r.status_code == 200, r.text
    body = r.json()
    d = body["data"]
    assert body["simulated"] is True and "LATIHAN" in d["latihan"]["label"]
    assert d["origin_in_zone"] is True and d["exit_point"] is not None
    assert d["latihan"]["zone"]["type"] == "Polygon" and d["destination"]["name"]
    first = valhalla[0]
    assert first["locations"][0]["lat"] == -7.58


@pytest.mark.parametrize("params,code", [
    ({"from": "x"}, 422),
    ({"from": "-7.58,110.44", "radius_km": 50}, 422),
    ({"from": "-6.20,106.80"}, 422),                       # Jakarta: terlalu jauh dari Merapi
    ({"from": "-7.58,110.44", "volcano": "ZZZ"}, 404),
])
def test_latihan_rute_validation(api, db, params, code):
    assert api.get("/api/public/edukasi/latihan-rute", params=params).status_code == code


# ---------------- pengumuman suara ----------------
def _wav(seconds=1.0) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(b"\x00\x00" * int(8000 * seconds))
    return buf.getvalue()


@pytest.fixture
def fake_tts(tmp_path, monkeypatch):
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "tts_dir", tmp_path)
    texts = []

    def synth(text):
        texts.append(text)
        return _wav()

    suara.set_synth(synth)
    yield texts
    suara.set_synth(None)


def test_announcement_audio_same_text_cached(api, merapi_alert, fake_tts):  # noqa: F811
    h = login(api, "desa.cangkringan")
    p = {"alert_id": str(merapi_alert.id), "region_id": "3404170"}
    script = api.get("/api/ops/announcement-script", params=p, headers=h).json()["data"]["text"]
    r = api.get("/api/ops/announcement-audio", params=p, headers=h)
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
    assert r.headers["x-tts-cached"] == "0" and r.content.startswith(b"RIFF")
    assert fake_tts == [" ".join(script.split())]                # naskah dibacakan apa adanya
    assert suara.duration_s(r.content) == 1.0
    r2 = api.get("/api/ops/announcement-audio", params=p, headers=h)
    assert r2.headers["x-tts-cached"] == "1" and len(fake_tts) == 1


def test_announcement_audio_rbac_and_region(api, merapi_alert, fake_tts):  # noqa: F811
    p = {"alert_id": str(merapi_alert.id), "region_id": "3404170"}
    assert api.get("/api/ops/announcement-audio", params=p).status_code == 401
    assert api.get("/api/ops/announcement-audio", params=p, headers=login(api, "posko.pakem")).status_code == 403
    other = {**p, "region_id": "3308010"}
    assert api.get("/api/ops/announcement-audio", params=other,
                   headers=login(api, "desa.cangkringan")).status_code == 403


def test_announcement_audio_unavailable(api, merapi_alert, tmp_path, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "tts_dir", tmp_path)
    monkeypatch.setattr(get_settings(), "tts_engine", "none")
    r = api.get("/api/ops/announcement-audio", params={"alert_id": str(merapi_alert.id), "region_id": "3404170"},
                headers=login(api, "bpbd.sleman"))
    assert r.status_code == 503 and "naskah teks" in r.json()["error"]["message"]


# ---------------- paket adopsi: data wilayah sendiri ----------------
def test_seed_dir_for_other_region(db, tmp_path, monkeypatch):
    import json

    from app.core.config import get_settings
    from app.core.models import Region, Shelter
    from app.seed import seed_regions, seed_shelters
    (tmp_path / "regions_demo.json").write_text(json.dumps({
        "provinces": [{"id": "35", "name": "JAWA TIMUR"}],
        "cities": [{"id": "3599", "parent_id": "35", "name": "KABUPATEN CONTOH"}],
        "districts": [{"id": "3599010", "parent_id": "3599", "name": "CONTOH", "ref": [-7.93, 112.30]}],
    }), encoding="utf-8")
    (tmp_path / "shelters_demo.json").write_text(json.dumps({"shelters": [
        {"name": "Balai Contoh", "region_id": "3599010", "lat": -7.95, "lng": 112.25, "capacity": 80}]}),
        encoding="utf-8")
    monkeypatch.setattr(get_settings(), "seed_dir", tmp_path)
    assert seed_regions(db) == 3 and seed_shelters(db) == 1
    db.commit()
    assert db.get(Region, "3599010").name == "CONTOH"
    assert db.query(Shelter).filter_by(region_id="3599010").one().capacity == 80
