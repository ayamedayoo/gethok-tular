"""Uji estimasi guncangan (IPE Allen, Wald & Worden 2012, versi Rhyp)."""
import pytest

from app.sains import gempa


# Nilai acuan dari tabel verifikasi OpenQuake a12ipe/AWW_IPE_RHYPO_MEAN.csv
# (dibangkitkan dari implementasi Matlab independen Allen dkk. 2012).
@pytest.mark.parametrize("mag,rhyp,expected", [
    (5.0, 1.0, 8.1928149),
    (5.0, 10.0, 5.9736099),
    (5.0, 50.0, 3.7394023),
    (5.0, 100.0, 2.8223814),
    (5.0, 300.0, 1.3680280),
    (6.0, 5.0, 7.8627966),
    (6.0, 20.0, 6.4046804),
])
def test_ipe_sesuai_nilai_terbit(mag, rhyp, expected):
    mean, _ = gempa.mmi_aww12(mag, rhyp)
    assert mean == pytest.approx(expected, abs=1e-4)


def test_sigma_bergantung_jarak():
    _, s0 = gempa.mmi_aww12(6.0, 0.0)
    _, s_far = gempa.mmi_aww12(6.0, 1000.0)
    assert s0 == pytest.approx(0.82 + 0.37)
    assert s_far == pytest.approx(0.82, abs=1e-3)


def test_parse_event_string_dan_koma():
    ev = gempa.parse_event({"magnitude": "5,5", "kedalaman": "130.0", "latitude": "-7.08",
                            "longitude": "130.07", "date": "2026-11-02 07:53:11", "time_zone": "WIB"})
    assert ev.magnitude == 5.5 and ev.depth_km == 130.0 and ev.zona_waktu == "WIB"
    with pytest.raises(gempa.EventInvalid):
        gempa.parse_event({"magnitude": None, "kedalaman": "10", "latitude": "0", "longitude": "110"})


def test_estimasi_terurut_dan_label():
    ev = gempa.Event(magnitude=6.0, depth_km=10.0, lat=-7.9, lng=110.4)
    regs = [{"id": "a", "name": "JAUH", "lat": -7.0, "lng": 110.4},
            {"id": "b", "name": "DEKAT", "lat": -7.9, "lng": 110.45}]
    out = gempa.estimate_regions(ev, regs)
    assert [x["region_id"] for x in out["kecamatan"]] == ["b", "a"]
    assert out["label"].startswith("ESTIMASI")
    top = out["kecamatan"][0]
    assert top["mmi_romawi"] == gempa.ROMAWI[top["mmi"] - 1] and top["deskripsi"]
    assert out["geojson"]["features"][0]["properties"]["jenis"] == "episenter"
    amp = gempa.estimate_regions(ev, regs, amplifikasi_mmi=0.5)
    assert amp["kecamatan"][0]["mmi_nilai"] == pytest.approx(top["mmi_nilai"] + 0.5, abs=0.011)
    with pytest.raises(gempa.EventInvalid):
        gempa.estimate_regions(ev, regs, amplifikasi_mmi=2.0)


def test_gempa_jauh_mmi_rendah_ditandai():
    ev = gempa.Event(magnitude=5.5, depth_km=130.0, lat=-7.08, lng=130.07)
    est = gempa.estimate_point(ev, -7.66, 110.46)
    assert est["mmi"] == 1 and est["di_luar_rentang_valid"]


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


def test_endpoint_latest(sains_api):
    r = sains_api.get("/api/public/sains/guncangan?eq=latest")
    assert r.status_code == 200, r.text
    body = r.json()
    d = body["data"]
    assert d["mode"] == "laporan_magma" and d["label"].startswith("ESTIMASI")
    assert d["gempa"]["magnitudo"] == 5.5 and len(d["kecamatan"]) == 7
    assert body["attribution"]["source"] == "MAGMA Indonesia, PVMBG"
    assert d["metode"]["doi"] == "10.1007/s10950-012-9278-7"


def test_endpoint_what_if(sains_api):
    r = sains_api.get("/api/public/sains/guncangan",
                      params={"lat": -7.95, "lng": 110.45, "mag": 6.3, "depth": 12})
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["mode"] == "what_if"
    mmis = [x["mmi_nilai"] for x in d["kecamatan"]]
    assert mmis == sorted(mmis, reverse=True) and d["kecamatan"][0]["mmi"] >= 5
    assert len(d["geojson"]["features"]) == len(d["kecamatan"]) + 1
    assert sains_api.get("/api/public/sains/guncangan", params={"lat": -7.9, "mag": 6}).status_code == 422
    assert sains_api.get("/api/public/sains/guncangan", params={"eq": "x;drop"}).status_code == 422
