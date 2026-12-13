"""Uji paparan bangunan per cincin/zona/kecamatan dengan ekstrak OSM sintetis kecil (bukan berkas besar)."""
from __future__ import annotations

from pathlib import Path

import pytest
from geoalchemy2.shape import from_shape

from app.evac import geo
from app.sains import paparan

MER = {"code": "MER", "name": "Merapi", "lat": -7.542, "lng": 110.442}   # sama dengan fixture volcano_list


def _persegi(nid: int, lng: float, lat: float, d: float = 0.0001) -> tuple[list[str], list[int]]:
    pts = [(lng - d, lat - d), (lng + d, lat - d), (lng + d, lat + d), (lng - d, lat + d)]
    nodes = [f'<node id="{nid + i}" lat="{y:.7f}" lon="{x:.7f}"/>' for i, (x, y) in enumerate(pts)]
    refs = [nid + i for i in range(4)] + [nid]
    return nodes, refs


def tulis_osm(path: Path) -> dict:
    """3 bangunan way 1 km timur, 2 bangunan node 4 km selatan, 1 bangunan 20 km selatan,
    1 way building=no (diabaikan), 1 jalan (diabaikan)."""
    nodes, ways, nid, wid = [], [], 1000, 1
    titik = {"timur1": geo.offset(MER["lat"], MER["lng"], 1.0, 90),
             "selatan4": geo.offset(MER["lat"], MER["lng"], 4.0, 180),
             "selatan20": geo.offset(MER["lat"], MER["lng"], 20.0, 180)}

    def way(lng, lat, tag):
        nonlocal nid, wid
        n, refs = _persegi(nid, lng, lat)
        nodes.extend(n)
        ways.append(f'<way id="{wid}">' + "".join(f'<nd ref="{r}"/>' for r in refs) + tag + "</way>")
        nid += 10
        wid += 1

    lng, lat = titik["timur1"]
    for i in range(3):
        way(lng + i * 0.0005, lat, '<tag k="building" v="house"/>')
    way(lng, lat + 0.001, '<tag k="building" v="no"/>')
    way(lng, lat - 0.001, '<tag k="highway" v="residential"/>')
    lng, lat = titik["selatan4"]
    for i in range(2):
        nodes.append(f'<node id="{nid}" lat="{lat:.7f}" lon="{lng + i * 0.0005:.7f}"><tag k="building" v="yes"/>'
                     "</node>")
        nid += 1
    lng, lat = titik["selatan20"]
    way(lng, lat, '<tag k="building" v="yes"/>')
    path.write_text("<?xml version='1.0' encoding='UTF-8'?>\n<osm version=\"0.6\">\n" + "\n".join(nodes + ways)
                    + "\n</osm>\n", encoding="utf-8")
    return titik


@pytest.fixture
def osm(tmp_path):
    p = tmp_path / "mini.osm"
    titik = tulis_osm(p)
    yield p, titik
    paparan.set_indeks(None)


def test_bangun_indeks_dari_osm_xml(osm):
    p, titik = osm
    idx = paparan.bangun_indeks(p)
    assert idx.jumlah == 6                        # building=no dan jalan diabaikan
    lng, lat = titik["timur1"]
    assert min(abs(idx.lng - lng)) < 1e-6 and min(abs(idx.lat - lat)) < 1e-6   # pusat persegi = titik
    sempit = paparan.bangun_indeks(p, bbox=(110.40, -7.60, 110.50, -7.50))
    assert sempit.jumlah == 5                     # bangunan 20 km di luar kotak


def test_hitung_cincin_kecamatan_zona(osm):
    p, titik = osm
    idx = paparan.bangun_indeks(p)
    kec = [paparan.Kecamatan("A", "KEC A", titik["timur1"][1], titik["timur1"][0]),
           paparan.Kecamatan("B", "KEC B", titik["selatan20"][1], titik["selatan20"][0])]
    zona = [paparan.Zona("z1", "radius", "uji", geo.circle(MER["lat"], MER["lng"], 2.0))]
    d = paparan.hitung(idx, MER, [3, 5, 7, 10, 15], kec, zona, ukuran_rt=4.0, kecamatan_maks_km=10)
    assert d["label"] == paparan.LABEL and "OpenStreetMap" in d["atribusi"][0]
    c = {r["sampai_km"]: r for r in d["cincin"]}
    assert c[3.0]["bangunan"] == 3 and c[5.0]["bangunan"] == 2 and c[15.0]["bangunan"] == 0
    assert c[15.0]["bangunan_kumulatif"] == 5 and c[15.0]["perkiraan_jiwa_kumulatif"] == 20
    assert d["total"]["bangunan_dalam_radius_terluar"] == 5 and d["total"]["perkiraan_jiwa"] == 20
    assert d["zona"][0]["bangunan"] == 3 and d["zona"][0]["perkiraan_jiwa"] == 12
    k = {r["region_id"]: r for r in d["kecamatan"]}
    assert k["A"]["bangunan_total"] == 5 and k["A"]["bangunan_terpapar"] == 5 and k["A"]["porsi_terpapar"] == 1.0
    assert k["B"]["bangunan_total"] == 1 and k["B"]["bangunan_terpapar"] == 0 and k["B"]["porsi_terpapar"] == 0.0
    assert k["A"]["per_cincin"][0] == {"sampai_km": 3.0, "bangunan_kumulatif": 3, "perkiraan_jiwa_kumulatif": 12}
    assert k["A"]["per_zona"] == [{"id": "z1", "bangunan": 3}]
    feats = d["geojson"]["features"]
    assert [f["properties"]["lapisan"] for f in feats] == ["cincin"] * 5 + ["zona"]
    assert feats[1]["geometry"]["type"] == "Polygon" and len(feats[1]["geometry"]["coordinates"]) == 2  # annulus
    # ukuran tetap kecil: tidak ada titik bangunan individual di keluaran
    assert "lng" not in str(d["kecamatan"]) and len(str(d)) < 60_000


def test_hitung_tanpa_kecamatan_dan_radius_tidak_sah(osm):
    idx = paparan.bangun_indeks(osm[0])
    d = paparan.hitung(idx, MER, [5], [], None)
    assert d["total"]["bangunan_dalam_radius_terluar"] == 5 and d["total"]["bangunan_tanpa_kecamatan"] == 5
    with pytest.raises(ValueError):
        paparan.hitung(idx, MER, [0], [], None)


def test_indeks_cache_pickle(osm, monkeypatch):
    from app.core.config import get_settings
    p, _ = osm
    monkeypatch.setattr(get_settings(), "gladi_osm_path", p)
    paparan.set_indeks(None)
    a = paparan.indeks()
    cache = p.with_suffix(".paparan.pkl")
    assert a.jumlah == 6 and cache.is_file()
    paparan.set_indeks(None)
    monkeypatch.setattr(paparan, "bangun_indeks", lambda *_a, **_k: pytest.fail("harus memakai cache"))
    assert paparan.indeks().jumlah == 6


def test_indeks_tanpa_berkas(monkeypatch, tmp_path):
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "gladi_osm_path", tmp_path / "tidak-ada.osm.pbf")
    paparan.set_indeks(None)
    with pytest.raises(paparan.DataBangunanTidakTersedia):
        paparan.indeks()


def test_endpoint_paparan(api, db, osm):
    from app.core.models import HazardZone
    db.add(HazardZone(volcano_code="MER", kind="manual", status="disetujui", simulated=False,
                      geom=from_shape(geo.as_multi(geo.circle(MER["lat"], MER["lng"], 2.0)), srid=4326)))
    db.commit()
    paparan.set_indeks(paparan.bangun_indeks(osm[0]))
    r = api.get("/api/public/sains/paparan?volcano=MER&cincin=3,5,10&ukuran_rt=3")
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"data", "attribution", "simulated"} and body["simulated"] is False
    assert "OpenStreetMap" in body["attribution"]["source"] and "MAGMA" in body["attribution"]["source"]
    d = body["data"]
    assert d["label"].startswith("ESTIMASI") and d["parameter"]["ukuran_rumah_tangga"] == 3.0
    assert [c["bangunan_kumulatif"] for c in d["cincin"]] == [3, 5, 5]
    assert len(d["zona"]) == 1 and d["zona"][0]["bangunan"] == 3 and d["zona"][0]["jenis"] == "manual"
    assert d["geojson"]["type"] == "FeatureCollection"
    assert all(k["region_id"].isdigit() for k in d["kecamatan"])   # titik acuan kecamatan dari tabel regions
    assert api.get("/api/public/sains/paparan?cincin=abc").status_code == 422
    assert api.get("/api/public/sains/paparan?cincin=99").status_code == 422
    assert api.get("/api/public/sains/paparan?volcano=XYZ").status_code == 404


def test_endpoint_paparan_tanpa_bangunan(api, db, monkeypatch, tmp_path):
    import numpy as np
    paparan.set_indeks(paparan.IndeksBangunan(np.zeros(0), np.zeros(0), "jalan-saja.osm.pbf"))
    r = api.get("/api/public/sains/paparan?volcano=MER")
    assert r.status_code == 503 and "bangunan" in r.json()["error"]["message"]
    paparan.set_indeks(None)
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "gladi_osm_path", None)
    r = api.get("/api/public/sains/paparan?volcano=MER")
    assert r.status_code == 503 and "PAPARAN_OSM_PATH" in r.json()["error"]["message"]
