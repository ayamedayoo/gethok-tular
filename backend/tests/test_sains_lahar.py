"""Uji pantauan lahar per sungai: OSM XML sintetis kecil dan pengambil hujan palsu (tanpa jaringan)."""
from __future__ import annotations

import textwrap
from datetime import datetime, timedelta, timezone

import httpx
import pytest
import respx

from app.sains import lahar
from app.sains.lahar_routes import public_router

# Puncak Merapi pada fixture MAGMA: (-7.542, 110.442)
OSM = """\
<?xml version='1.0' encoding='UTF-8'?>
<osm version="0.6">
  <node id="1" lat="-7.560" lon="110.452"/><node id="2" lat="-7.610" lon="110.458"/>
  <node id="3" lat="-7.655" lon="110.462"/><node id="4" lat="-7.700" lon="110.465"/>
  <node id="11" lat="-7.565" lon="110.425"/><node id="12" lat="-7.620" lon="110.421"/>
  <node id="13" lat="-7.668" lon="110.420"/>
  <node id="21" lat="-7.560" lon="110.405"/><node id="22" lat="-7.600" lon="110.360"/>
  <node id="31" lat="-7.800" lon="110.300"/><node id="32" lat="-7.850" lon="110.250"/>
  <node id="41" lat="-7.570" lon="110.440"/><node id="42" lat="-7.590" lon="110.440"/>
  <node id="51" lat="-7.580" lon="110.430"/><node id="52" lat="-7.590" lon="110.431"/>
  <way id="100"><nd ref="1"/><nd ref="2"/><tag k="waterway" v="river"/><tag k="name" v="Kali Gendol"/></way>
  <way id="101"><nd ref="2"/><nd ref="3"/><nd ref="4"/>
    <tag k="waterway" v="stream"/><tag k="name" v="Sungai Gendol"/></way>
  <way id="110"><nd ref="11"/><nd ref="12"/><nd ref="13"/>
    <tag k="waterway" v="river"/><tag k="name" v="Kali Boyong"/></way>
  <way id="120"><nd ref="21"/><nd ref="22"/><tag k="waterway" v="river"/><tag k="name" v="Kali Putih"/></way>
  <way id="121"><nd ref="31"/><nd ref="32"/><tag k="waterway" v="river"/><tag k="name" v="Kali Putih"/></way>
  <way id="130"><nd ref="41"/><nd ref="42"/><tag k="waterway" v="stream"/></way>
  <way id="131"><nd ref="41"/><nd ref="42"/><tag k="waterway" v="stream"/><tag k="name" v="sungai 1"/></way>
  <way id="140"><nd ref="51"/><nd ref="52"/><tag k="highway" v="residential"/><tag k="name" v="Kali Jalan"/></way>
</osm>
"""
T0 = datetime(2026, 12, 13, 14, tzinfo=timezone(timedelta(hours=7)))


@pytest.fixture
def osm_file(tmp_path):
    p = tmp_path / "mini.osm"
    p.write_text(textwrap.dedent(OSM), encoding="utf-8")
    return p


def fake_fetcher(points, hours):
    out = []
    for _lat, lng in points:
        if lng >= 110.45:                    # hulu Gendol: hujan lebat
            mm = [5.0, 30.0, 25.0, 2.0, 0.0, 0.0]
        elif 110.415 <= lng < 110.45:        # hulu Boyong: sedang
            mm = [2.0, 12.0, 3.0, 0.0, 0.0, 0.0]
        else:
            mm = [0.0, 0.5, 0.0, 0.0, 0.0, 0.0]
        mm = (mm * 10)[:hours]
        out.append({"times": [T0 + timedelta(hours=i) for i in range(hours)], "mm": mm})
    return out


@pytest.fixture
def lahar_env(osm_file):
    lahar.set_rivers(lahar.build_rivers(osm_file))
    lahar.set_fetcher(fake_fetcher)
    yield
    lahar.set_rivers(None)
    lahar.set_fetcher(None)


@pytest.fixture
def lapi(api):
    if not any(getattr(r, "path", "") == "/api/public/sains/lahar" for r in api.app.routes):
        api.app.include_router(public_router)
    return api


def test_build_rivers_from_osm_xml(osm_file):
    data = lahar.build_rivers(osm_file)
    by_id = {r["id"]: r for r in data["rivers"]}
    assert set(by_id) == {"gendol", "boyong", "putih-1", "putih-2"}   # tanpa nama, nama umum & jalan diabaikan
    g = by_id["gendol"]
    assert g["kind"] == "river" and len(g["lines"]) == 2           # "Kali"/"Sungai" Gendol tersambung
    assert g["lines"][0][0] == (110.452, -7.56)


def test_reaches_filter_and_clip(osm_file, monkeypatch):
    rs = lahar.reaches(lahar.build_rivers(osm_file), -7.542, 110.442)
    ids = [r.id for r in rs]
    assert ids[0] == "gendol" and "boyong" in ids and "putih-1" in ids
    assert "putih-2" not in ids                                     # hulunya jauh dari puncak
    g = rs[0]
    assert 1.5 < g.upstream_km < 3 and 1 <= len(g.points) <= 3 and g.points[0] == (-7.56, 110.452)
    monkeypatch.setitem(lahar.DEFAULTS, "lahar_reach_km", 8.0)
    short = lahar.reaches(lahar.build_rivers(osm_file), -7.542, 110.442)[0]
    assert short.geom_km.length < g.geom_km.length                  # dipotong pada jangkauan


def test_assess_thresholds():
    th = {"hourly_mm": 9.0, "two_hour_mm": 40.0, "accumulated_mm": 100.0}
    times = [T0 + timedelta(hours=i) for i in range(6)]
    a = lahar.assess(times, [5, 30, 25, 2, 0, 0], th)
    assert a["level"] == lahar.JAUHI and a["max_2h_mm"] == 55 and a["accumulated_mm"] == 62
    assert a["window"] == {"start": "2026-12-13T07:00:00Z", "end": "2026-12-13T09:00:00Z"}
    assert lahar.assess(times, [2, 12, 3, 0, 0, 0], th)["level"] == lahar.WASPADAI
    calm = lahar.assess(times, [0, 1, 0, 0, None, 0], th)
    assert calm["level"] == lahar.PANTAU and calm["window"] is None
    slow = lahar.assess([T0 + timedelta(hours=i) for i in range(30)], [4.0] * 30, th)
    assert slow["level"] == lahar.JAUHI and any("akumulasi" in r for r in slow["reasons"])


def test_lahar_route(lapi, db, lahar_env):
    r = lapi.get("/api/public/sains/lahar?volcano=mer&hours=6")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["simulated"] is False and body["attribution"]["disclaimer"].startswith(lahar.LABEL)
    assert "Open-Meteo" in body["attribution"]["source"]
    d = body["data"]
    assert d["label"] == "ESTIMASI — bukan informasi resmi PVMBG/BPPTKG"
    assert set(d["volcano"]) == {"code", "name", "lat", "lng"}         # tanpa status/level gunung
    feats = d["rivers"]["features"]
    props = {f["properties"]["id"]: f["properties"] for f in feats}
    assert props["gendol"]["level"] == lahar.JAUHI and props["gendol"]["level_label"] == "Jauhi sungai"
    assert props["boyong"]["level"] == lahar.WASPADAI and props["putih-1"]["level"] == lahar.PANTAU
    assert feats[0]["properties"]["id"] == "gendol"
    assert all(f["geometry"]["type"] in ("LineString", "MultiLineString") for f in feats)
    assert [x["name"] for x in props["gendol"]["districts"]] == ["CANGKRINGAN"]
    assert props["putih-1"]["districts"] == []
    dist = {x["name"]: x for x in d["districts"]}
    assert dist["CANGKRINGAN"]["level"] == lahar.JAUHI and dist["CANGKRINGAN"]["rivers"] == ["Kali Gendol"]
    assert dist["PAKEM"]["level"] == lahar.WASPADAI and "PRONOJIWO" not in dist
    assert d["summary"] == {"pantau": 1, "waspadai_lahar": 1, "jauhi_sungai": 1}
    assert "kalibrasi BPBD/BPPTKG" in d["thresholds"]["note"] and "D1007178" in d["thresholds"]["source"]
    text = r.text
    for word in ("Normal", "Waspada\"", "Siaga", "Awas"):
        assert word not in text                                     # tidak memakai kata status resmi
    assert lapi.get("/api/public/sains/lahar?volcano=XYZ").status_code == 404
    assert lapi.get("/api/public/sains/lahar?hours=99").status_code == 422


def test_lahar_route_unavailable(lapi, db, lahar_env, monkeypatch):
    def down(points, hours):
        raise lahar.RainUnavailable("Open-Meteo mati")
    lahar.set_fetcher(down)
    r = lapi.get("/api/public/sains/lahar")
    assert r.status_code == 503 and r.json()["error"]["code"] == "hujan_unavailable"
    lahar.set_rivers(None)
    monkeypatch.setattr(lahar, "osm_path", lambda: None)
    r = lapi.get("/api/public/sains/lahar")
    assert r.status_code == 503 and "LAHAR_OSM_PATH" in r.json()["error"]["message"]


def test_rivers_cache(osm_file, monkeypatch):
    monkeypatch.setattr(lahar, "osm_path", lambda: osm_file)
    lahar.set_rivers(None)
    try:
        first = lahar.rivers()
        assert osm_file.with_suffix(".sungai.pkl").is_file()
        lahar.set_rivers(None)
        assert lahar.rivers() == first
    finally:
        lahar.set_rivers(None)


@respx.mock
def test_open_meteo_parsing():
    route = respx.get("https://api.open-meteo.com/v1/forecast").mock(return_value=httpx.Response(200, json=[
        {"utc_offset_seconds": 25200, "hourly": {"time": ["2026-12-13T15:00", "2026-12-13T16:00"],
                                                 "precipitation": [3.7, None]}},
        {"utc_offset_seconds": 25200, "hourly": {"time": ["2026-12-13T15:00", "2026-12-13T16:00"],
                                                 "precipitation": [1.0, 2.0]}},
    ]))
    res = lahar.open_meteo_fetch([(-7.56, 110.452), (-7.565, 110.425)], 2)
    q = route.calls.last.request.url.params
    assert q["latitude"] == "-7.560,-7.565" and q["forecast_hours"] == "2" and q["hourly"] == "precipitation"
    assert res[0]["mm"] == [3.7, None] and res[0]["times"][0].utcoffset() == timedelta(hours=7)
    respx.get("https://api.open-meteo.com/v1/forecast").mock(return_value=httpx.Response(500))
    with pytest.raises(lahar.RainUnavailable):
        lahar.open_meteo_fetch([(-7.56, 110.452)], 2)
