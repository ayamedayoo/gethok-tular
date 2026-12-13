"""Uji lewat HTTP: F02, F03, F11, F12, F15, F16, F17, F20, F21."""
from __future__ import annotations

import json
import logging
from dataclasses import replace
from datetime import datetime, timezone

import pytest
from sqlalchemy import select, text

from app.alerts import normalize
from app.alerts.service import ingest
from app.core.config import get_settings
from app.core.models import Alert, Checkin, Shelter, User
from app.magma.service import MagmaService
from tests.conftest import login

FX = get_settings().fixtures_dir


def _var(notice="202612051200"):
    items = json.loads((FX / "var_latest.json").read_text(encoding="utf-8"))
    it = next(i for i in items if i["gunung_api"]["code"] == "MER")
    return {**it, "laporan_terakhir": {**it["laporan_terakhir"], "noticenumber": notice}}


@pytest.fixture
def merapi_alert(hazards, ntfy):
    ingest(hazards, [normalize.from_var(_var("202612040000"))])  # baseline
    ingest(hazards, [normalize.from_var(_var())], volcano_names={"MER": "Merapi"})
    return hazards.scalar(select(Alert).where(Alert.source_id == "MER:202612051200"))


# ---------- F11 ----------
@pytest.mark.parametrize("path", ["/api/ops/quota", "/api/ops/simulation", "/api/ops/recovery/needs",
                                  "/api/ops/reports/evaluation", "/api/ops/me", "/api/ops/dashboard/summary"])
def test_ops_requires_token(api, db, path):
    assert api.get(path).status_code == 401


def test_wrong_role_403(api, db):
    h = login(api, "posko.pakem")
    assert api.get("/api/ops/quota", headers=h).status_code == 403
    assert api.get("/api/ops/recovery/needs", headers=h).status_code == 403
    assert api.get("/api/ops/visual/cameras", headers=h).status_code == 403
    assert api.get("/api/ops/me", headers=h).json()["data"]["role"] == "posko"


def test_admin_quota(api, db):
    h = login(api, "admin")
    r = api.get("/api/ops/quota", headers=h)
    assert r.status_code == 200 and r.json()["data"]["limit"] == 5000


def test_no_plaintext_password(db):
    pw = get_settings().seed_demo_password
    for u in db.scalars(select(User)).all():
        assert u.password_hash.startswith("$argon2id$") and pw not in u.password_hash


def test_lockout_after_10_failures(api, db):
    from app.core.ratelimit import limiter
    for _ in range(10):
        limiter.reset()
        assert api.post("/api/auth/login", json={"username": "bpbd.sleman", "password": "salah"}).status_code == 401
    limiter.reset()
    r = api.post("/api/auth/login", json={"username": "bpbd.sleman", "password": get_settings().seed_demo_password})
    assert r.status_code == 423


def test_login_rate_limit(api, db):
    codes = [api.post("/api/auth/login", json={"username": "x", "password": "y"}).status_code for _ in range(6)]
    assert codes[-1] == 429


def test_refresh_rotation_and_logout(api, db):
    login(api, "admin")
    r1 = api.post("/api/auth/refresh")
    assert r1.status_code == 200 and r1.json()["role"] == "admin"
    api.post("/api/auth/logout")
    assert api.post("/api/auth/refresh").status_code == 401


# ---------- F02 / F03 ----------
def test_volcanoes_verbatim_and_attribution(api, db):
    body = api.get("/api/public/volcanoes").json()
    mer = next(v for v in body["data"] if v["code"] == "MER")
    assert mer["status_text"] == "Level III (Siaga)"
    assert body["attribution"]["source"] == "MAGMA Indonesia, PVMBG"
    assert "bukan kanal peringatan resmi" in body["attribution"]["disclaimer"]
    assert body["simulated"] is False


def test_volcano_detail_has_var_verbatim(api, merapi_alert):
    d = api.get("/api/public/volcanoes/MER").json()["data"]
    assert d["var_latest"]["laporan_terakhir"]["rekomendasi"].startswith("1. Potensi bahaya saat ini")
    assert d["recent_alerts"][0]["source_id"] == "MER:202612051200"


def test_volcano_detail_marks_stale_report_with_its_fetch_time(api, merapi_alert, monkeypatch):
    original = MagmaService.var_latest_all
    fetched_at = datetime(2026, 12, 13, 10, tzinfo=timezone.utc)

    def stale_var(service):
        return replace(original(service), stale=True, fetched_at=fetched_at)

    monkeypatch.setattr(MagmaService, "var_latest_all", stale_var)
    body = api.get("/api/public/volcanoes/MER").json()
    assert body["data"]["var_latest"]
    assert body["attribution"]["stale"] is True
    assert body["attribution"]["fetched_at"] == "2026-12-13T10:00:00Z"
    assert body["data"]["zone_mismatch"] is None


def test_location_check_and_no_raw_coords_in_logs(api, db, caplog):
    caplog.set_level(logging.INFO)
    from app.core.logging import JsonFormatter
    r = api.get("/api/public/location-check", params={"lat": -7.54213, "lng": 110.44587})
    d = r.json()["data"]
    assert d["rounded"] == {"lat": -7.542, "lng": 110.446}
    assert d["hazard"]["volcano"]["namobj"] == "MERAPI"
    fmt = JsonFormatter()
    for rec in caplog.records:
        line = fmt.format(rec)
        assert "-7.54213" not in line and "110.44587" not in line and "lat=-7" not in line
    assert api.get("/api/public/location-check", params={"lat": 40, "lng": 110}).status_code == 422


def test_regions_and_alerts_by_region(api, merapi_alert):
    assert any(p["id"] == "34" for p in api.get("/api/public/regions/provinces").json()["data"])
    assert [d["name"] for d in api.get("/api/public/regions/cities/3404/districts").json()["data"]][0] == "CANGKRINGAN"
    a = api.get("/api/public/alerts", params={"region_id": "3404170"}).json()["data"]
    assert [x["source_id"] for x in a] == ["MER:202612051200", "MER:202612040000"]
    assert api.get("/api/public/alerts", params={"region_id": "3508020"}).json()["data"] == []


def test_subscribe(api, db):
    d = api.get("/api/public/subscribe/3404170").json()["data"]
    assert d["topic"] == "gt-kec-3404170"
    assert api.get("/api/public/subscribe/3404170/qr.png").headers["content-type"] == "image/png"


# ---------- F15 ----------
def test_verify_ok_changed_notfound(api, merapi_alert):
    from app.alerts import formats
    title, body = formats.push_text(merapi_alert, get_settings().app_base_url)
    full = f"{title}\n{body}"
    ok = api.post("/api/public/verify", json={"text": full}).json()["data"]
    assert ok["result"] == "asli" and ok["signature_valid"] is True
    assert "resmi PVMBG" not in ok["message"]
    tampered = full.replace("5 km", "15 km", 1)
    bad = api.post("/api/public/verify", json={"text": tampered}).json()["data"]
    assert bad["result"] == "berubah"
    assert {"op": "replace", "asli": "5", "diterima": "15"} in bad["diff"]
    code = api.post("/api/public/verify", json={"code": merapi_alert.short_code[:6]}).json()["data"]
    assert code["result"] == "asli"
    nf = api.post("/api/public/verify", json={"text": "Gunung Krakatau meletus besok, segera mengungsi!"}).json()
    assert nf["data"]["result"] == "tidak_ditemukan"


def test_public_log_and_keys(api, merapi_alert):
    from app.alerts.signer import verify_chain
    log = api.get("/api/public/log").json()["data"]
    assert log["head_seq"] == len(log["entries"]) == 2
    assert verify_chain(log["entries"]) == (True, None)
    assert api.get("/api/public/keys").json()["data"]["alg"] == "Ed25519"


# ---------- F16 ----------
def test_feeds(api, merapi_alert):
    r = api.get("/api/public/feeds/3404170.rss")
    assert r.status_code == 200 and "max-age=60" in r.headers["cache-control"] and b"<rss" in r.content
    cap = api.get("/api/public/feeds/3404170.cap.xml")
    assert b"urn:oasis:names:tc:emergency:cap:1.2" in cap.content
    gj = api.get("/api/public/feeds/3404170.geojson").json()
    assert gj["type"] == "FeatureCollection"
    assert any(f["properties"]["kind"] == "pengungsian" for f in gj["features"])
    assert api.get("/api/public/feeds/9999999.rss").status_code == 404


# ---------- F12 ----------
def test_simulation_isolated(api, hazards, ntfy):
    assert api.get("/api/public/sim/alerts").status_code == 404
    h = login(api, "admin")
    r = api.post("/api/ops/simulation", json={"enabled": True, "scenario": "merapi_naik_awas"}, headers=h)
    assert r.status_code == 200 and r.json()["simulated"] is True
    sim = api.get("/api/public/sim/alerts").json()
    assert sim["simulated"] is True and len(sim["data"]) == 1
    assert sim["data"][0]["text_verbatim"].startswith("[SIMULASI]")
    assert api.get("/api/public/alerts").json()["data"] == []  # data resmi tidak tercampur
    topics = {json.loads(c.request.content)["topic"] for c in ntfy.calls}
    assert topics and all(t.startswith("gt-sim-") for t in topics)
    sv = api.get("/api/public/sim/volcanoes").json()["data"]
    assert next(v for v in sv if v["code"] == "MER")["status_text"] == "Level IV (Awas)"
    assert next(v for v in api.get("/api/public/volcanoes").json()["data"] if v["code"] == "MER")["level"] == 3
    api.post("/api/ops/simulation", json={"enabled": False}, headers=h)
    assert api.get("/api/public/sim/alerts").status_code == 404
    sid = sim["data"][0]["id"]
    assert api.get(f"/api/public/alerts/{sid}").status_code == 404


def test_simulation_admin_only(api, db):
    h = login(api, "bpbd.sleman")
    assert api.post("/api/ops/simulation", json={"enabled": True}, headers=h).status_code == 403


# ---------- F17 ----------
def test_announcement_script(api, merapi_alert):
    h = login(api, "desa.cangkringan")
    r = api.get("/api/ops/announcement-script", params={"alert_id": str(merapi_alert.id), "region_id": "3404170"},
                headers=h)
    d = r.json()["data"]
    assert d["text"].startswith("Perhatian, warga Kecamatan Cangkringan.")
    assert "Level III (Siaga)" in d["text"]
    other = api.get("/api/ops/announcement-script", params={"alert_id": str(merapi_alert.id),
                                                           "region_id": "3308060"}, headers=h)
    assert other.status_code == 403  # di luar cakupan wilayah akun desa


# ---------- F20 / F21 ----------
def test_logistics_and_evaluation(api, merapi_alert):
    db = merapi_alert and api  # noqa: F841
    from app.core.db import session_scope
    with session_scope() as s:
        sh = s.scalar(select(Shelter).where(Shelter.region_id == "3404170"))
        s.add(Checkin(shelter_id=sh.id, people=4, composition={"balita": 1, "lansia": 1}))
        s.add(Checkin(shelter_id=sh.id, people=3, composition={"ibu_hamil": 1}))
    h = login(api, "bpbd.sleman")
    needs = api.get("/api/ops/recovery/needs", headers=h).json()["data"]
    row = next(x for x in needs["shelters"] if x["region_id"] == "3404170")
    items = {i["key"]: i["jumlah"] for i in row["items"]}
    assert row["people"] == 7 and items["air_minum"] == 17.5 and items["popok"] == 6
    assert "masker" not in items  # tidak ada VONA aktif untuk Merapi
    assert "dapat diubah BPBD" in needs["label"]
    csv = api.get("/api/ops/recovery/needs.csv", headers=h)
    assert csv.headers["content-type"].startswith("text/csv") and "Air minum" in csv.text
    rep = api.get("/api/ops/reports/evaluation", headers=h).json()["data"]
    kinds = {e["jenis"] for e in rep["timeline"]}
    assert {"alert", "push", "checkin_pertama"} <= kinds
    md = api.get("/api/ops/reports/evaluation.md", headers=h).text
    assert md.startswith("# Laporan Evaluasi Kejadian") and "bukan kanal peringatan resmi PVMBG" in md


def test_health(api, db):
    assert api.get("/api/public/health").json()["status"] in ("ok", "stale", "degraded")


def test_security_headers(api, db):
    h = api.get("/api/public/health").headers
    assert h["x-content-type-options"] == "nosniff" and "frame-ancestors 'none'" in h["content-security-policy"]


def test_db_has_no_coordinates_of_citizens(api, db):
    api.get("/api/public/location-check", params={"lat": -7.60001, "lng": 110.40001})
    with db.bind.connect() as c:
        keys = [r[0] for r in c.execute(text("select cache_key from magma_cache where endpoint='my_location'"))]
    assert keys == ["/api/public/geohazard/my-location?lat=-7.600&lng=110.400"]
