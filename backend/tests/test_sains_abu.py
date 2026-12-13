"""Test estimasi sebaran hujan abu (app/sains). Tanpa jaringan: angin selalu disuntikkan."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import httpx
import numpy as np
import pytest

from app.core.config import BACKEND_DIR
from app.sains import abu

FIX = BACKEND_DIR / "fixtures" / "magma"
MERAPI = {"noticenumber": "2026MER0001", "uuid": "x", "issued_utc": "2026-12-13T01:00:00Z", "code_id": "MER",
          "volcano": "Merapi", "vch_asl": 0, "vch_summit": 0, "description": "",
          "volcano_information": {"latitude": -7.540, "longitude": 110.446, "elevation": 2910.0}}
DISTRIK = [
    abu.Kecamatan("3404170", "CANGKRINGAN", "SLEMAN", -7.66, 110.46),
    abu.Kecamatan("3308050", "SRUMBUNG", "MAGELANG", -7.59, 110.34),
    abu.Kecamatan("3308060", "DUKUN", "MAGELANG", -7.556, 110.375),
]


def angin_seragam(arah_asal_deg: float, kecepatan: float = 8.0):
    """Pembuat WindFetcher palsu: angin seragam di semua lapisan dan jam."""
    calls = []

    def fetch(lat, lng, start, hours):
        calls.append((lat, lng, start, hours))
        t0 = start.replace(minute=0, second=0, microsecond=0)
        times = [t0 + timedelta(hours=i) for i in range(hours + 2)]
        k = len(abu.LEVELS_HPA)
        h = np.tile(np.array([abu.STD_HEIGHT_M[x] for x in abu.LEVELS_HPA], dtype=float), (len(times), 1))
        u, v = abu.uv_from_speed_dir(np.full((len(times), k), kecepatan), np.full((len(times), k), arah_asal_deg))
        return abu.WindProfile(times, h, u, v, datetime(2026, 12, 13, tzinfo=timezone.utc))

    fetch.calls = calls
    return fetch


def _vona(name: str) -> dict:
    return json.loads((FIX / name).read_text(encoding="utf-8"))["data"]


# ---------------- sumber / tinggi kolom ----------------
def test_tinggi_kolom_dari_deskripsi():
    s = abu.sumber_dari_vona(_vona("vona_detail.json"), 2000)
    assert s.sumber_tinggi == "deskripsi_vona"
    assert s.puncak_kolom_m_dpl == 4576
    assert s.waktu == datetime(2026, 7, 14, 12, 48, tzinfo=timezone.utc)


def test_tinggi_kolom_nol_pakai_bawaan():
    s = abu.sumber_dari_vona(_vona("vona_latest.json"), 1500)
    assert s.sumber_tinggi == "bawaan"
    assert s.puncak_kolom_m_dpl == 3676 + 1500
    assert "bawaan" in s.catatan_tinggi


def test_vona_tanpa_koordinat_ditolak():
    with pytest.raises(abu.VonaInvalid):
        abu.sumber_dari_vona({"issued_utc": "2026-12-13T00:00:00Z"}, 2000)


# ---------------- simulasi ----------------
def test_angin_dari_timur_laut_abu_ke_barat_daya():
    s = abu.sumber_dari_vona(MERAPI, 3000)
    wind = angin_seragam(45.0)(s.lat, s.lng, s.waktu, 6)
    j = abu.simulasi(s, wind, abu.Parameter(jam=6, partikel=3000, seed=1))
    iy, ix = np.unravel_index(np.argmax(j.rel), j.rel.shape)
    cx, cy = j.x0 + (ix + 0.5) * j.sel_m, j.y0 + (iy + 0.5) * j.sel_m
    assert cx < 0 and cy < 0  # pusat endapan di barat daya kawah
    assert 0.9 < j.fraksi_mengendap <= 1.0
    kec = abu.kecamatan_terdampak(j, DISTRIK)
    nama = [k["nama"] for k in kec]
    assert "SRUMBUNG" in nama and "CANGKRINGAN" not in nama
    srumbung = next(k for k in kec if k["nama"] == "SRUMBUNG")
    assert srumbung["arah_dari_gunung"] == "barat daya"
    assert srumbung["perkiraan_tiba_jam"] is not None and srumbung["perkiraan_tiba_jam"] < 6
    jam = [k["perkiraan_tiba_jam"] for k in kec]
    assert jam == sorted(jam)


def test_footprint_geojson_dan_deterministik():
    s = abu.sumber_dari_vona(MERAPI, 3000)
    wind = angin_seragam(90.0)(s.lat, s.lng, s.waktu, 3)
    p = abu.Parameter(jam=3, partikel=2000, seed=abu.seed_dari(MERAPI))
    a, b = abu.simulasi(s, wind, p), abu.simulasi(s, wind, p)
    assert np.array_equal(a.rel, b.rel)
    fc = abu.footprint_geojson(a)
    assert fc["type"] == "FeatureCollection"
    kelas = [f["properties"]["kelas"] for f in fc["features"]]
    assert "tebal" in kelas and set(kelas) <= {"tipis", "sedang", "tebal"}
    for f in fc["features"]:
        assert f["geometry"]["type"] in ("Polygon", "MultiPolygon")
        assert f["properties"]["label"] == abu.LABEL


def test_hasil_tidak_memuat_status_gunung():
    s = abu.sumber_dari_vona(MERAPI, 3000)
    wind = angin_seragam(0.0)(s.lat, s.lng, s.waktu, 2)
    p = abu.Parameter(jam=2, partikel=500, seed=3)
    j = abu.simulasi(s, wind, p)
    out = abu.susun_hasil(MERAPI, j, wind, p, [], now=s.waktu)
    teks = json.dumps(out).lower()
    assert out["label"] == "ESTIMASI — bukan informasi resmi PVMBG"
    assert '"level"' not in teks and '"status"' not in teks and "cu_code" not in teks
    assert any("bawaan" in w for w in out["peringatan"])


# ---------------- Open-Meteo ----------------
def _payload_open_meteo(n=4):
    h = {"time": [f"2026-12-13T{i:02d}:00" for i in range(n)]}
    for lvl in abu.LEVELS_HPA:
        h[f"wind_speed_{lvl}hPa"] = [10.0] * n
        h[f"wind_direction_{lvl}hPa"] = [270.0] * n
        h[f"geopotential_height_{lvl}hPa"] = [abu.STD_HEIGHT_M[lvl] + 5.0] * n
    h["wind_speed_200hPa"][1] = None  # lapisan bolong harus dibuang
    return {"hourly": h}


def test_open_meteo_fetcher_parse_dan_cache():
    hits = []

    def handler(req: httpx.Request):
        hits.append(req)
        return httpx.Response(200, json=_payload_open_meteo())

    f = abu.OpenMeteoFetcher(http=httpx.Client(transport=httpx.MockTransport(handler)))
    start = datetime(2026, 12, 13, 0, 30, tzinfo=timezone.utc)
    w = f(-7.54, 110.446, start, 2)
    assert 200 not in w.levels_hpa and 850 in w.levels_hpa
    assert np.allclose(w.u, 10.0)  # angin dari barat -> bertiup ke timur
    assert np.allclose(w.v, 0.0, atol=1e-9)
    q = hits[0].url.params
    assert q["start_hour"] == "2026-12-13T00:00" and q["wind_speed_unit"] == "ms"
    f(-7.54, 110.446, start, 2)
    assert len(hits) == 1  # kena cache


def test_open_meteo_gagal_jadi_wind_unavailable():
    f = abu.OpenMeteoFetcher(http=httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500))))
    with pytest.raises(abu.WindUnavailable):
        f(-7.54, 110.446, datetime(2026, 12, 13, tzinfo=timezone.utc), 2)


# ---------------- route ----------------
@pytest.fixture
def abu_api(db, api):
    from app.sains.abu_routes import get_wind_fetcher, public_router
    app = api.app
    if not any(getattr(r, "path", "") == "/api/public/sains/abu" for r in app.routes):
        app.include_router(public_router)
    yield api, app, get_wind_fetcher
    app.dependency_overrides.clear()


def test_route_latest_semeru_angin_dari_utara(abu_api):
    api, app, dep = abu_api
    fetch = angin_seragam(0.0, 6.0)
    app.dependency_overrides[dep] = lambda: fetch
    r = api.get("/api/public/sains/abu", params={"vona": "latest", "hours": 4})
    assert r.status_code == 200, r.text
    body = r.json()
    d, attr = body["data"], body["attribution"]
    assert d["label"] == abu.LABEL and attr["label"] == abu.LABEL
    assert attr["source"] == "MAGMA Indonesia, PVMBG"
    assert attr["additional_sources"][0]["license"] == "CC BY 4.0"
    assert d["vona"]["noticenumber"] == "2026SMR2282"
    assert d["kolom_abu"]["sumber"] == "bawaan"
    assert d["footprint"]["features"]
    assert [k["nama"] for k in d["kecamatan"]] == ["PRONOJIWO"]  # 11 km selatan Semeru
    assert d["kecamatan"][0]["arah_dari_gunung"] == "selatan"
    assert fetch.calls[0][3] == 4


def test_route_nomor_notice_dan_404(abu_api):
    api, app, dep = abu_api
    app.dependency_overrides[dep] = lambda: angin_seragam(0.0)
    r = api.get("/api/public/sains/abu", params={"vona": "2026SMR2281", "hours": 2})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["vona"]["noticenumber"] == "2026SMR2281"
    r = api.get("/api/public/sains/abu", params={"vona": "2026XXX0000"})
    assert r.status_code == 404
    r = api.get("/api/public/sains/abu", params={"vona": "latest", "hours": 48})
    assert r.status_code == 422


def test_route_angin_tidak_tersedia_503(abu_api):
    api, app, dep = abu_api

    def gagal(lat, lng, start, hours):
        raise abu.WindUnavailable("timeout")

    app.dependency_overrides[dep] = lambda: gagal
    r = api.get("/api/public/sains/abu")
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "unavailable"
