"""Uji Gladi Digital (F22) dan kalibrasinya (F25) dengan graf grid sintetis di lereng Merapi."""
from __future__ import annotations

import textwrap
from datetime import timedelta

import networkx as nx
import pytest

from app.evac import geo, gladi
from tests.conftest import login
from tests.test_evac import _sim_on


def grid_graph(step: float = 0.004) -> nx.Graph:
    g = nx.Graph(version=gladi.GRAPH_VERSION, source="grid-uji")
    lats = [round(-7.70 + i * step, 6) for i in range(int(0.16 / step) + 1)]
    lngs = [round(110.38 + j * step, 6) for j in range(int(0.14 / step) + 1)]
    for i, la in enumerate(lats):
        for j, ln in enumerate(lngs):
            g.add_node((i, j), x=ln, y=la)
    for i, la in enumerate(lats):
        for j, ln in enumerate(lngs):
            for di, dj in ((1, 0), (0, 1)):
                if i + di < len(lats) and j + dj < len(lngs):
                    la2, ln2 = lats[i + di], lngs[j + dj]
                    name = "Jalan Kaliurang" if j == len(lngs) // 2 else ""
                    g.add_edge((i, j), (i + di, j + dj), length_m=geo.haversine_m(la, ln, la2, ln2), name=name,
                               highway="residential" if name == "" else "secondary", coords=[(ln, la), (ln2, la2)])
    return g


@pytest.fixture
def grid():
    gladi.set_graph(grid_graph())
    yield
    gladi.set_graph(None)


def _approve_sim_zone(api, db):
    _sim_on(api, db)
    hb = login(api, "bpbd.sleman")
    zid = next(z["id"] for z in api.get("/api/ops/zones?status=draf", headers=hb).json()["data"] if z["kind"] == "radius")
    assert api.post(f"/api/ops/zones/{zid}/approve", json={"confirm": True}, headers=hb).status_code == 200
    return hb


def test_gladi_requires_zone_role_and_graph(api, db, ntfy):
    hb = login(api, "bpbd.sleman")
    assert api.post("/api/ops/gladi", json={}).status_code == 401
    assert api.post("/api/ops/gladi", json={}, headers=login(api, "posko.pakem")).status_code == 403
    r = api.post("/api/ops/gladi", json={"volcano_code": "MER"}, headers=hb)
    assert r.status_code in (422, 503)
    _approve_sim_zone(api, db)
    gladi.set_graph(None)
    r = api.post("/api/ops/gladi", json={"volcano_code": "MER"}, headers=hb)
    assert r.status_code == 503 and "GLADI_OSM_PATH" in r.json()["error"]["message"]


def test_gladi_outputs_and_determinism(api, db, ntfy, grid):
    hb = _approve_sim_zone(api, db)
    r = api.post("/api/ops/gladi", json={"volcano_code": "MER", "mode": "foot", "seed": 3}, headers=hb)
    assert r.status_code == 200, r.text
    body = r.json()
    d = body["data"]
    assert d["label"] == "HASIL SIMULASI — perencanaan, bukan prediksi" and body["simulated"] is True
    assert d["households"] > 0 and d["people"] > 0 and d["unreachable_people"] == 0
    m = d["evacuation_minutes"]
    assert 0 < m["p50"] <= m["p90"] <= m["p100"]
    assert len(d["busiest_segments"]) == 5
    assert all(s["geometry"]["type"] == "LineString" and s["peak_people"] > 0 for s in d["busiest_segments"])
    assert sum(s["arrivals"] for s in d["shelters"]) == d["people"]
    assert all(not s["in_zone"] for s in api.get("/api/public/shelters").json()["data"]
               if s["id"] in {x["shelter_id"] for x in d["shelters"]})
    assert d["calibration"]["source"] == "bawaan" and d["parameters"]["reaction_median_s"] == 300
    assert "OpenStreetMap" in d["attribution"]
    again = api.post("/api/ops/gladi", json={"volcano_code": "MER", "mode": "foot", "seed": 3}, headers=hb).json()["data"]
    assert again["evacuation_minutes"] == m           # seed sama -> hasil sama
    slow = api.post("/api/ops/gladi", json={"volcano_code": "MER", "reaction_median_min": 30, "seed": 3},
                    headers=hb).json()["data"]
    assert slow["evacuation_minutes"]["p50"] > m["p50"]
    car = api.post("/api/ops/gladi", json={"volcano_code": "MER", "mode": "car", "seed": 3}, headers=hb).json()["data"]
    assert car["evacuation_minutes"]["p90"] < slow["evacuation_minutes"]["p90"]


def test_calibration_from_checkins(api, db, ntfy, grid):
    from app.core.models import Checkin, EvacEpisode, Household
    from app.evac import progress
    hb = _approve_sim_zone(api, db)
    progress.ensure_current(db, "MER")
    db.commit()
    ep = db.query(EvacEpisode).order_by(EvacEpisode.started_at.desc()).first()
    assert ep is not None
    target = next(s for s in api.get("/api/public/shelters").json()["data"] if not s["in_zone"])
    codes = [h.qr_code for h in db.query(Household).order_by(Household.qr_code).limit(6)]
    for i, c in enumerate(codes):
        r = api.post("/api/ops/checkins", json={"shelter_id": target["id"], "household_code": c,
                                                "request_id": f"kal-{i}"}, headers=hb)
        assert r.status_code == 201, r.text
    # waktu check-in = mulai episode + perkiraan waktu tempuh + reaksi 10..15 menit
    from geoalchemy2.shape import to_shape
    for i, ch in enumerate(db.query(Checkin).filter(Checkin.request_id.like("kal-%")).order_by(Checkin.request_id)):
        h = to_shape(db.get(Household, ch.household_id).geom)
        travel = geo.haversine_m(h.y, h.x, target["lat"], target["lng"]) * gladi.DETOUR / gladi.SPEED["foot"]
        ch.checked_in_at = ep.started_at + timedelta(seconds=travel + 600 + 60 * i)
    db.commit()
    cal = api.get("/api/ops/gladi/calibration?volcano_code=MER", headers=hb).json()["data"]
    assert cal["source"] == "data_checkin" and cal["n"] == 6
    assert cal["reaction_median_s"] == pytest.approx(600 + 150, abs=2)
    d = api.post("/api/ops/gladi", json={"volcano_code": "MER"}, headers=hb).json()["data"]
    assert d["parameters"]["reaction_median_s"] == cal["reaction_median_s"]


def test_build_graph_from_osm_xml(tmp_path):
    osm = tmp_path / "mini.osm"
    osm.write_text(textwrap.dedent("""\
        <?xml version='1.0' encoding='UTF-8'?>
        <osm version="0.6">
          <node id="1" lat="-7.600" lon="110.440"/><node id="2" lat="-7.601" lon="110.441"/>
          <node id="3" lat="-7.602" lon="110.442"/><node id="4" lat="-7.602" lon="110.444"/>
          <node id="5" lat="-7.610" lon="110.450"/><node id="6" lat="-7.611" lon="110.451"/>
          <way id="10"><nd ref="1"/><nd ref="2"/><nd ref="3"/>
            <tag k="highway" v="residential"/><tag k="name" v="Jl. A"/></way>
          <way id="11"><nd ref="3"/><nd ref="4"/><tag k="highway" v="footway"/></way>
          <way id="12"><nd ref="5"/><nd ref="6"/><tag k="highway" v="motorway"/></way>
          <way id="13"><nd ref="2"/><nd ref="5"/><tag k="building" v="yes"/></way>
        </osm>
        """), encoding="utf-8")
    g = gladi.build_graph(osm)
    assert set(g.nodes) == {1, 3, 4}             # simpul tengah 2 dipadatkan; tol & bangunan diabaikan
    assert g[1][3]["name"] == "Jl. A" and len(g[1][3]["coords"]) == 3
    assert 250 < g[1][3]["length_m"] < 350
