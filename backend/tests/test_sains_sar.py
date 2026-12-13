"""Test deteksi perubahan radar Sentinel-1 (app/sains/sar). Tanpa jaringan: semua citra sintetis."""
from __future__ import annotations

import numpy as np
import pytest
from shapely.geometry import shape

from app.sains import sar
from tests.conftest import login

GRID = sar.GridGeo(lon0=110.40, lat0=-7.50, dlon=0.00018, dlat=-0.00018)  # ~20 m
PATCH = (slice(60, 110), slice(80, 150))


# ---------------------------------------------------------------- inti numerik
def test_ke_db_dan_nilai_tidak_sah():
    d = sar.ke_db(np.array([1.0, 0.1, 0.0, -1.0, np.nan]))
    assert d[0] == pytest.approx(0.0)
    assert d[1] == pytest.approx(-10.0)
    assert np.isnan(d[2:]).all()


def test_filter_lee_menurunkan_speckle_dan_menjaga_rerata():
    rng = np.random.default_rng(1)
    a = sar.speckle(rng, np.full((120, 120), 0.1))
    f = sar.filter_lee(a, 5, 4.4)
    assert np.nanstd(f) < 0.5 * np.std(a)
    assert np.nanmean(f) == pytest.approx(0.1, rel=0.05)


def test_filter_mengabaikan_nodata():
    rng = np.random.default_rng(2)
    a = sar.speckle(rng, np.full((50, 50), 0.1))
    a[:, :10] = 0.0
    for f in (sar.filter_lee(a), sar.filter_median(a)):
        assert np.isnan(f[:, :10]).all()
        assert np.isfinite(f[:, 10:]).all()
        assert np.nanmean(f[:, 10:13]) == pytest.approx(0.1, rel=0.25)  # tepi tidak tertarik ke nol


def test_otsu_memisahkan_dua_puncak():
    rng = np.random.default_rng(3)
    v = np.concatenate([rng.normal(0, 0.5, 5000), rng.normal(6, 0.5, 1000)])
    assert 1.5 < sar.ambang_otsu(v) < 4.5
    assert sar.ambang_otsu(np.zeros(10)) == float("inf")


def test_sigma_robust_tahan_pencilan():
    rng = np.random.default_rng(4)
    v = np.concatenate([rng.normal(0, 1, 9000), np.full(1000, 50.0)])
    med, sig = sar.sigma_robust(v)
    assert abs(med) < 0.2 and 0.9 < sig < 1.3


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("metode", ["ksigma", "otsu"])
def test_patch_turun_terdeteksi(seed, metode):
    rng = np.random.default_rng(seed)
    pre, post, benar = sar.adegan_sintetis(rng, (200, 200), n_pre=3, n_post=2, patch=PATCH, faktor=0.2)
    h = sar.deteksi_perubahan(pre, post, GRID, sar.Parameter(metode_ambang=metode))
    assert sar.iou(h.mask, benar) > 0.85
    assert len(h.fitur) == 1
    p = h.fitur[0]["properties"]
    assert p["arah"] == "turun" and p["rerata_perubahan_db"] < -4
    luas_benar = benar.sum() * GRID.luas_piksel_m2(200).mean() / 1e6
    assert p["luas_km2"] == pytest.approx(luas_benar, rel=0.15)
    poli = shape(h.fitur[0]["geometry"])
    assert poli.is_valid
    assert 110.4 < poli.centroid.x < 110.44 and -7.53 < poli.centroid.y < -7.5


def test_patch_naik_terdeteksi_arah_naik():
    rng = np.random.default_rng(7)
    pre, post, benar = sar.adegan_sintetis(rng, (160, 160), patch=(slice(20, 70), slice(30, 90)), faktor=4.0)
    h = sar.deteksi_perubahan(pre, post, GRID)
    assert sar.iou(h.mask, benar) > 0.85
    assert h.fitur[0]["properties"]["arah"] == "naik"


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("metode", ["ksigma", "otsu"])
def test_hanya_speckle_tidak_ada_perubahan(seed, metode):
    rng = np.random.default_rng(100 + seed)
    pre, post, _ = sar.adegan_sintetis(rng, (200, 200), n_pre=3, n_post=1)
    h = sar.deteksi_perubahan(pre, post, GRID, sar.Parameter(metode_ambang=metode))
    assert h.fitur == [] and h.piksel_berubah == 0
    assert h.ambang["ambang_db"] >= 1.5


def test_selisih_kalibrasi_merata_diabaikan():
    rng = np.random.default_rng(8)
    pre, post, _ = sar.adegan_sintetis(rng, (150, 150))
    h = sar.deteksi_perubahan(pre, post * 2.0, GRID)  # +3 dB seluruh citra (mis. tanah basah merata)
    assert h.fitur == []
    assert h.median_d_db == pytest.approx(3.0, abs=0.3)


def test_patch_kecil_dibuang_luas_minimum():
    rng = np.random.default_rng(9)
    pre, post, _ = sar.adegan_sintetis(rng, (120, 120), patch=(slice(50, 55), slice(50, 55)), faktor=0.1)
    assert sar.deteksi_perubahan(pre, post, GRID).fitur == []  # 25 px ~ 1 ha < 2 ha
    h = sar.deteksi_perubahan(pre, post, GRID, sar.Parameter(luas_min_m2=8000, iterasi_morfologi=0))
    assert h.fitur and h.fitur[0]["properties"]["rerata_perubahan_db"] < -4  # area terbesar = patch


def test_nodata_tidak_menjadi_perubahan():
    rng = np.random.default_rng(10)
    pre, post, benar = sar.adegan_sintetis(rng, (150, 150), patch=(slice(40, 90), slice(40, 90)))
    post[:, :, :30] = np.nan  # di luar cakupan adegan sesudah
    h = sar.deteksi_perubahan(pre, post, GRID)
    assert not h.mask[:, :30].any()
    assert sar.iou(h.mask, benar) > 0.85
    with pytest.raises(ValueError):
        sar.deteksi_perubahan(np.zeros((1, 10, 10)), np.zeros((1, 10, 10)), GRID)


def test_parameter_tidak_sah():
    with pytest.raises(ValueError):
        sar.Parameter(filter="gaussian")
    with pytest.raises(ValueError):
        sar.Parameter(ukuran_filter=4)


# ---------------------------------------------------------------- orbit & kecamatan
def _adegan(orbit_state="descending", rel=76, dt="2026-12-01T22:17:18Z", sid="S1D_x"):
    return {"id": sid, "datetime": dt, "orbit_state": orbit_state, "relative_orbit": rel, "platform": "sentinel-1d"}


def test_konsistensi_orbit():
    assert sar.cek_konsistensi_orbit([_adegan()], [_adegan()]) == ("descending", 76)
    with pytest.raises(sar.OrbitTidakKonsisten):
        sar.cek_konsistensi_orbit([_adegan()], [_adegan("ascending", 127)])
    with pytest.raises(sar.OrbitTidakKonsisten):
        sar.cek_konsistensi_orbit([_adegan(rel=76)], [_adegan(rel=3)])
    with pytest.raises(sar.OrbitTidakKonsisten):
        sar.cek_konsistensi_orbit([], [_adegan()])


def _kotak(lon0, lat0, lon1, lat1):
    return {"type": "Feature", "properties": {},
            "geometry": {"type": "Polygon", "coordinates": [[[lon0, lat0], [lon1, lat0], [lon1, lat1], [lon0, lat1],
                                                             [lon0, lat0]]]}}


def test_ringkas_per_kecamatan_voronoi():
    kec = [sar.Kecamatan("A", "BARAT", "KAB", -7.6, 110.40), sar.Kecamatan("B", "TIMUR", "KAB", -7.6, 110.50)]
    # kotak 110.42..110.48 -> batas Voronoi di 110.45 membagi dua sama besar
    f = [_kotak(110.42, -7.61, 110.48, -7.59)]
    ring, sisa = sar.ringkas_per_kecamatan(f, kec, maks_km=25)
    total = sar.luas_km2(shape(f[0]["geometry"]))
    assert {r["id"] for r in ring} == {"A", "B"}
    assert ring[0]["luas_berubah_km2"] == pytest.approx(total / 2, rel=0.02)
    assert sisa == pytest.approx(0, abs=1e-3)
    # radius kecil: area di luar jangkauan titik dilaporkan terpisah
    ring2, sisa2 = sar.ringkas_per_kecamatan(f, kec, maks_km=3)
    assert sisa2 > 0 and sum(r["luas_berubah_km2"] for r in ring2) + sisa2 == pytest.approx(total, rel=0.01)
    assert sar.ringkas_per_kecamatan([], kec) == ([], 0.0)
    assert sar.ringkas_per_kecamatan(f, [])[1] == pytest.approx(total, rel=1e-3)
    satu, _ = sar.ringkas_per_kecamatan(f, kec[:1], maks_km=25)
    assert satu[0]["luas_berubah_km2"] == pytest.approx(total, rel=0.01)


def test_luas_km2_satu_derajat_persegi_kecil():
    g = shape(_kotak(110.0, -7.0, 110.01, -6.99)["geometry"])
    assert sar.luas_km2(g) == pytest.approx(1.1132 * 0.99254 * 1.1054, rel=0.01)


# ---------------------------------------------------------------- penyimpanan & dokumen
def _kunci_terlarang(o) -> list[str]:
    """Kunci yang menyerupai status/level gunung api (dilarang Juknis 8.3)."""
    if isinstance(o, dict):
        return [k for k in o if "status" in k.lower() or "level" in k.lower()] + [
            x for v in o.values() for x in _kunci_terlarang(v)]
    if isinstance(o, list):
        return [x for v in o for x in _kunci_terlarang(v)]
    return []


def _dok(tmp_path, kode="MER", tanggal="2026-12-05", patch=PATCH, sintetis=False):
    rng = np.random.default_rng(11)
    pre, post, _ = sar.adegan_sintetis(rng, (200, 200), patch=patch, faktor=0.2)
    grid = sar.GridGeo(110.42, -7.55, 0.00018, -0.00018)
    h = sar.deteksi_perubahan(pre, post, grid)
    dok = sar.susun_hasil(kode=kode, nama="Merapi", lat=-7.54, lng=110.446, tanggal_kejadian=tanggal,
                          polarisasi="VV", adegan_pre=[_adegan(dt="2026-11-19T22:17:18Z")] * 3,
                          adegan_post=[_adegan(dt="2026-12-07T22:17:18Z")], grid=grid, hasil=h,
                          p=sar.Parameter(), sintetis=sintetis)
    return dok, sar.simpan(dok, tmp_path)


def test_dokumen_tanpa_status_level_dan_berlabel(tmp_path):
    dok, path = _dok(tmp_path)
    assert path.exists() and path.name.startswith("sar_MER_20261205_")
    assert not _kunci_terlarang(dok)
    assert dok["label"] == sar.LABEL
    assert dok["sumber_data"]["koleksi"] == "sentinel-1-rtc"
    assert dok["sumber_data"]["arah_orbit"] == "descending" and dok["sumber_data"]["tahun_data"] == [2026]
    assert dok["total_luas_berubah_km2"] > 1
    with pytest.raises(sar.OrbitTidakKonsisten):
        sar.susun_hasil(kode="MER", nama=None, lat=None, lng=None, tanggal_kejadian="2026-12-05", polarisasi="VV",
                        adegan_pre=[_adegan()], adegan_post=[_adegan("ascending", 127)], grid=GRID,
                        hasil=sar.deteksi_perubahan(*sar.adegan_sintetis(np.random.default_rng(1), (60, 60))[:2],
                                                    GRID), p=sar.Parameter())


def test_terbaru_dan_daftar(tmp_path):
    _dok(tmp_path, tanggal="2026-11-01")
    _dok(tmp_path, tanggal="2026-12-05")
    _dok(tmp_path, kode="SMR", tanggal="2026-12-01")
    (tmp_path / "sar_rusak.json").write_text("{bukan json", encoding="utf-8")
    semua = sar.semua_hasil(tmp_path)
    assert len(semua) == 3
    sid, dok = sar.terbaru("mer", tmp_path)
    assert dok["tanggal_kejadian"] == "2026-12-05"
    assert sar.terbaru("KLD", tmp_path) is None
    assert sar.semua_hasil(tmp_path / "tidak-ada") == []
    with pytest.raises(ValueError):
        sar.terbaru("../x", tmp_path)
    r = sar.ringkasan_daftar(sid, dok)
    assert r["jumlah_area"] == 1 and r["jumlah_adegan_sebelum"] == 3


def test_atribusi_copernicus():
    a = sar.atribusi_copernicus([2026, 2025, 2026])
    assert a["attribution"] == "Contains modified Copernicus Sentinel data 2025, 2026"


# ---------------------------------------------------------------- endpoint
@pytest.fixture
def sar_tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(sar, "sar_dir", lambda: tmp_path)
    return tmp_path


def test_endpoint_ops_butuh_peran(api, db, sar_tmp):
    assert api.get("/api/ops/sains/sar", params={"volcano": "MER"}).status_code == 401
    h = login(api, "posko.pakem")
    assert api.get("/api/ops/sains/sar", params={"volcano": "MER"}, headers=h).status_code == 403
    assert api.get("/api/ops/sains/sar/daftar", headers=h).status_code == 403


def test_endpoint_ops_404_lalu_hasil(api, db, sar_tmp):
    h = login(api, "pengamat")
    r = api.get("/api/ops/sains/sar", params={"volcano": "MER"}, headers=h)
    assert r.status_code == 404
    assert api.get("/api/ops/sains/sar", params={"volcano": "M;R"}, headers=h).status_code == 422
    _dok(sar_tmp)
    r = api.get("/api/ops/sains/sar", params={"volcano": "mer"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    d = body["data"]
    assert d["label"] == sar.LABEL and body["simulated"] is False
    assert d["perubahan"]["type"] == "FeatureCollection" and len(d["perubahan"]["features"]) == 1
    assert d["ringkasan_kecamatan"], d
    assert sum(k["luas_berubah_km2"] for k in d["ringkasan_kecamatan"]) + d[
        "luas_di_luar_kecamatan_terdaftar_km2"] == pytest.approx(d["total_luas_berubah_km2"], rel=0.02)
    a = body["attribution"]
    assert a["copernicus"] == "Contains modified Copernicus Sentinel data 2026"
    assert a["label"] == sar.LABEL and "disclaimer" in a
    assert a["source_updated_at"] == "2026-12-07T22:17:18Z"
    assert not _kunci_terlarang(body)

    r = api.get("/api/ops/sains/sar/daftar", headers=h)
    assert r.status_code == 200
    items = r.json()["data"]["items"]
    assert len(items) == 1 and items[0]["gunung"]["kode"] == "MER"


def test_endpoint_ops_cakupan_bpbd(api, db, sar_tmp):
    _dok(sar_tmp)
    h_admin = login(api, "admin")
    semua = api.get("/api/ops/sains/sar", params={"volcano": "MER"}, headers=h_admin).json()["data"]
    h = login(api, "bpbd.magelang")
    r = api.get("/api/ops/sains/sar", params={"volcano": "MER"}, headers=h)
    assert r.status_code == 200
    ids = {k["id"] for k in r.json()["data"]["ringkasan_kecamatan"]}
    assert ids and all(i.startswith("3308") for i in ids)
    assert len(ids) <= len(semua["ringkasan_kecamatan"])


def test_endpoint_publik_tanpa_poligon(api, db, sar_tmp):
    assert api.get("/api/public/sains/sar", params={"volcano": "MER"}).status_code == 404
    _dok(sar_tmp, sintetis=True)
    r = api.get("/api/public/sains/sar", params={"volcano": "MER"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["simulated"] is True
    assert "perubahan" not in body["data"] and body["data"]["ringkasan_kecamatan"]
    assert body["data"]["label"] == sar.LABEL

