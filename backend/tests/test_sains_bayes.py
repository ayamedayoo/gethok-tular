"""Uji jaringan Bayes bahaya berantai."""
import itertools

import pytest

from app.sains import bayes


def test_cpt_bawaan_sah_dan_bertanda_asumsi():
    bayes.validate_cpt(bayes.DEFAULT_CPT)
    for spec in bayes.DEFAULT_CPT.values():
        for row in (spec["table"] or {}).values():
            assert row["status"] == bayes.ASUMSI and row["alasan"]
    assert bayes.DEFAULT_CPT[bayes.NODE_AKTIVITAS]["table"] is None


def test_posterior_jumlah_satu_dan_monoton():
    siaga = bayes.infer({"aktivitas_gunung": "siaga"})
    awas = bayes.infer({"aktivitas_gunung": "awas"})
    assert "aktivitas_gunung" not in siaga
    for dist in siaga.values():
        assert sum(dist.values()) == pytest.approx(1.0)
    assert awas["lahar"]["ya"] > siaga["lahar"]["ya"]
    hujan = bayes.infer({"aktivitas_gunung": "siaga", "hujan_lebat": "ya"})
    assert hujan["jalan_putus"]["ya"] > siaga["jalan_putus"]["ya"]


def test_cocok_dengan_hitungan_manual():
    # P(lahar=ya | siaga) = 0.35*0.30 + 0.65*0.03
    p = bayes.infer({"aktivitas_gunung": "siaga"}, ["lahar"])["lahar"]["ya"]
    assert p == pytest.approx(0.35 * 0.30 + 0.65 * 0.03)


def test_inferensi_diagnostik_sama_dengan_enumerasi_manual():
    # bukti di hilir (evakuasi terlambat) menaikkan peluang jalan putus
    cpt = bayes.DEFAULT_CPT
    ev = {"aktivitas_gunung": "awas", "evakuasi_terlambat": "ya"}
    got = bayes.infer(ev, ["jalan_putus"])["jalan_putus"]["ya"]
    num = den = 0.0
    for h, o, a, lh, j, s in itertools.product(["tidak", "ya"], ["rendah", "sedang", "tinggi"],
                                               ["tidak", "tipis", "tebal"], ["tidak", "ya"],
                                               ["tidak", "ya"], ["tidak", "ya"]):
        def p(n, val, key):
            return cpt[n]["table"][key]["p"][cpt[n]["states"].index(val)]
        w = (p("hujan_lebat", h, "") * p("okupansi_pengungsian", o, "") * p("hujan_abu", a, "awas")
             * p("lahar", lh, f"awas|{h}") * p("jalan_putus", j, f"{lh}|{h}")
             * p("pengungsian_penuh", s, f"awas|{o}") * p("evakuasi_terlambat", "ya", f"{j}|{a}|{s}"))
        den += w
        num += w if j == "ya" else 0.0
    assert got == pytest.approx(num / den)
    assert got > bayes.infer({"aktivitas_gunung": "awas"}, ["jalan_putus"])["jalan_putus"]["ya"]


def test_tolak_prediksi_level_gunung():
    with pytest.raises(bayes.QueryDitolak, match="8.3"):
        bayes.infer({"aktivitas_gunung": "siaga"}, ["aktivitas_gunung"])
    with pytest.raises(bayes.QueryDitolak):
        bayes.infer({"hujan_lebat": "ya"})  # tanpa bukti level resmi
    with pytest.raises(bayes.QueryDitolak):
        bayes.apply_override({"aktivitas_gunung": {"": [1.0, 0, 0]}})


def test_override_cpt():
    out = bayes.analyze({"aktivitas_gunung": "siaga"}, ["lahar"],
                        {"lahar": {"siaga|ya": [0.0, 1.0], "siaga|tidak": [0.0, 1.0]}})
    assert out["posterior"]["lahar"]["peluang"]["ya"] == 1.0
    assert out["cpt"]["lahar"]["table"]["siaga|ya"]["status"] == "override operator"
    with pytest.raises(bayes.CPTTidakSah):
        bayes.apply_override({"lahar": {"siaga|ya": [0.5, 0.6]}})
    with pytest.raises(bayes.CPTTidakSah):
        bayes.apply_override({"lahar": {"salah": [0.5, 0.5]}})


def test_peringkat_titik_gagal():
    out = bayes.analyze({"aktivitas_gunung": "awas", "okupansi_pengungsian": "tinggi"})
    rank = out["titik_paling_mungkin_gagal"]
    assert rank[0]["simpul"] == "pengungsian_penuh" and rank[0]["peringkat"] == 1
    assert [r["peluang"] for r in rank] == sorted((r["peluang"] for r in rank), reverse=True)
    assert "aktivitas_gunung" not in out["posterior"]


def test_pemetaan_bukti():
    assert bayes.level_to_state(2) == "normal_waspada" and bayes.level_to_state(4) == "awas"
    assert bayes.rain_to_state("sangat_lebat") == "ya"
    assert bayes.occupancy_to_state(95) == "tinggi" and bayes.occupancy_to_state(70) == "sedang"
    with pytest.raises(bayes.QueryDitolak):
        bayes.level_to_state(None)


# ---------------- endpoint ----------------
@pytest.fixture
def sains_api(db):
    from fastapi.testclient import TestClient

    from app.core.ratelimit import limiter
    from app.main import create_app
    from app.sains.gempa_routes import ops_router, public_router
    limiter.reset()
    app = create_app()
    app.include_router(public_router)
    app.include_router(ops_router)
    with TestClient(app, base_url="https://testserver") as c:
        yield c


def test_endpoint_rantai(sains_api):
    from tests.conftest import login
    h = login(sains_api, "bpbd.sleman")
    r = sains_api.post("/api/ops/sains/rantai", headers=h,
                       json={"volcano_code": "MER", "prakiraan_hujan": "lebat"})
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["bukti_resmi"]["level"] in (1, 2, 3, 4)
    assert "aktivitas_gunung" not in d["posterior"]
    assert d["bukti"]["hujan_lebat"] == "ya" and "okupansi_pengungsian" in d["bukti"]
    assert d["titik_paling_mungkin_gagal"]
    bad = sains_api.post("/api/ops/sains/rantai", headers=h,
                         json={"volcano_code": "MER", "tanya": ["aktivitas_gunung"]})
    assert bad.status_code == 422
    bad2 = sains_api.post("/api/ops/sains/rantai", headers=h,
                          json={"volcano_code": "MER", "bukti_tambahan": {"aktivitas_gunung": "awas"}})
    assert bad2.status_code == 422
    assert sains_api.post("/api/ops/sains/rantai", json={"volcano_code": "MER"}).status_code == 401
