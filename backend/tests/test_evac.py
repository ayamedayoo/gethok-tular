"""Uji modul evakuasi (F06, F07, F08, F09, F19) dan Kentongan Mesh (F13, F14).

Valhalla dipalsukan dengan respx; DB PostGIS sungguhan (lihat conftest).
"""
from __future__ import annotations

import time

import httpx
import pytest
import respx
from shapely.geometry import Point, shape

from app.evac import parser
from app.mesh import messages
from tests.conftest import login

VALHALLA = "http://valhalla.test"


# ======================= parser rekomendasi (F06) =======================
CASES = [
    ("Masyarakat tidak melakukan aktivitas apa pun dalam radius 7 km dari puncak Gunung Merapi.", 7.0, 1, 0),
    ("tidak beraktivitas dalam radius 2,5 km dari kawah.", 2.5, 1, 0),
    ("dalam radius 5 Km dari pusat erupsi G. Lewotobi Laki-laki.", 5.0, 1, 0),
    ("Pengunjung tidak mendekati kawah dalam radius 500 meter.", 0.5, 1, 0),
    ("Tidak beraktivitas dalam radius 5 Km dari kawah/puncak Gunung Api Semeru.", 5.0, 1, 0),
    ("Potensi bahaya pada sektor selatan-barat daya meliputi Sungai Boyong sejauh maksimal 5 km, Sungai Bedog, "
     "Krasak, Bebeng sejauh maksimal 7 km. Pada sektor tenggara meliputi Sungai Woro sejauh maksimal 3 km dan "
     "Sungai Gendol 5 km. Sedangkan lontaran material vulkanik dapat menjangkau radius 3 km dari puncak.", 3.0, 1, 2),
    ("Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, sejauh 13 km dari puncak.",
     None, 0, 1),
    ("dalam radius 5 Km dari pusat erupsi dan sektoral 6 km arah Barat Daya-Timur Laut.", 5.0, 1, 2),
    ("Masyarakat agar tenang dan tidak mempercayai isu-isu yang tidak jelas sumbernya.", None, 0, 0),
    ("dalam radius 3 km dan perluasan sektoral ke arah utara sejauh 4 km dari kawah.", 3.0, 1, 1),
    ("Warga tidak beraktivitas pada jarak 500 m dari tepi sungai di sepanjang Besuk Kobokan.", None, 0, 0),
    ("[SIMULASI] 1. Masyarakat tidak melakukan aktivitas apa pun dalam radius 7 km dari puncak.", 7.0, 1, 0),
]


@pytest.mark.parametrize("text,max_r,n_radius,n_sector", CASES)
def test_parser_variants(text, max_r, n_radius, n_sector):
    r = parser.parse(text)
    assert r.max_radius_km == max_r
    assert sum(z.kind == "radius" for z in r.zones) == n_radius
    assert sum(z.kind == "sector" for z in r.zones) == n_sector
    for z in r.zones:
        assert z.sentence and z.sentence in text   # kutipan tetap verbatim


def test_parser_sector_angles_and_rivers():
    r = parser.parse(CASES[5][0])
    sw = next(z for z in r.zones if z.directions == "selatan-barat daya")
    assert (sw.from_deg, sw.to_deg, sw.radius_km) == (157.5, 247.5, 7.0)
    se = next(z for z in r.zones if z.directions == "tenggara")
    assert (se.from_deg, se.to_deg, se.radius_km) == (112.5, 157.5, 5.0)
    assert {"Boyong", "Woro", "Gendol"} <= set(r.rivers) and r.needs_manual
    axis = [z for z in parser.parse(CASES[7][0]).zones if z.kind == "sector"]   # barat daya-timur laut = sumbu
    assert sorted((z.from_deg, z.to_deg) for z in axis) == [(22.5, 67.5), (202.5, 247.5)]


# ======================= format mesh (F13/F14) =======================
def test_mesh_text_limit_and_footer():
    long = "Masyarakat " + "tidak melakukan aktivitas apapun dalam radius 7 km dari puncak " * 10
    for sim in (False, True):
        t = messages.alert_text("a1f3c0de", "Lewotobi Laki-laki", 4, long, None, sim)
        assert len(t.encode()) <= 200
        assert "MAGMA-PVMBG" in t and "bukan kanal resmi" in t
        assert t.startswith("[SIMULASI] GT|A1F3|") == sim
    assert "radius 7km dr puncak" in messages.alert_text("A1F3", "Merapi", 3, CASES[0][0], None, False).lower()


def test_parse_report():
    assert messages.parse_report("GTR|!a1b2c3|2|5|-7.601,110.452") == {
        "node_id": "!a1b2c3", "code": 2, "people": 5, "lat": -7.601, "lng": 110.452}
    assert messages.parse_report("GTR|node1|1|") ["code"] == 1
    assert messages.parse_report("GTR|node1|9|1") is None
    assert messages.parse_report("halo") is None


# ======================= pemalsu Valhalla =======================
def _enc(coords):
    """Encoder polyline6 kecil untuk respons palsu. coords = [(lng, lat)]."""
    out, plat, plng = [], 0, 0
    for lng, lat in coords:
        for v, prev in ((round(lat * 1e6), plat), (round(lng * 1e6), plng)):
            d = v - prev
            d = ~(d << 1) if d < 0 else d << 1
            while d >= 0x20:
                out.append(chr((0x20 | (d & 0x1F)) + 63))
                d >>= 5
            out.append(chr(d + 63))
        plat, plng = round(lat * 1e6), round(lng * 1e6)
    return "".join(out)


@pytest.fixture
def valhalla():
    from app.evac import routing
    routing.set_engine(routing.Valhalla(VALHALLA, httpx.Client(timeout=5)))
    calls = []

    def route(request):
        import json
        body = json.loads(request.content)
        calls.append(body)
        locs = body["locations"]
        coords = [(lo["lon"], lo["lat"]) for lo in locs]
        km = 1.0 * (len(coords) - 1)
        return httpx.Response(200, json={"trip": {"legs": [{"shape": _enc(coords), "maneuvers": [
            {"instruction": "Belok kiri.", "length": 0.4}, {"instruction": "Tiba di tujuan.", "length": 0}]}],
            "summary": {"length": km, "time": 600 * (len(coords) - 1)}}})

    def matrix(request):
        import json
        body = json.loads(request.content)
        n = len(body["sources"])
        from app.evac.geo import haversine_m
        s = body["sources"]
        return httpx.Response(200, json={"sources_to_targets": [[{"time": haversine_m(
            s[i]["lat"], s[i]["lon"], s[j]["lat"], s[j]["lon"]) / 7.0, "distance": 1} for j in range(n)]
            for i in range(n)]})

    with respx.mock(assert_all_called=False) as m:
        m.post(f"{VALHALLA}/route").mock(side_effect=route)
        m.post(f"{VALHALLA}/sources_to_targets").mock(side_effect=matrix)
        yield calls
    routing.set_engine(None)


# ======================= zona resmi + pembanding (F06) =======================
def test_official_zone_cached_and_mismatch(db):
    from app.core.models import QuotaUsage  # noqa: F401  (pastikan model termuat)
    from app.evac import zones
    from app.magma.client import get_client

    z = zones.ensure_official(db, "LWK")
    assert z is not None and z.kind == "official_rek" and z.status == "disetujui"
    assert z.official_props["RADUM"] == 5000 and z.official_props["TIM"] == "2024-01-16Z"
    assert "radius 5 Km" in z.official_props["REKOM"]
    assert zones.label_for(z) == "Zona Rekomendasi PVMBG per 16 Jan 2024"
    calls = []
    orig = get_client()._fixture
    get_client()._fixture = lambda *a: calls.append(a) or orig(*a)
    try:
        z2 = zones.ensure_official(db, "LWK")
        zones.ga_rek_features(-8.5389, 122.7682)
    finally:
        get_client()._fixture = orig
    assert z2.id == z.id and calls == []           # 0 panggilan baru dalam 24 jam
    mm = zones.compare(db, "LWK")
    assert mm["var_radius_km"] == 4.0 and mm["zone_radius_km"] == 5.0
    assert "Ikuti rekomendasi terbaru" in mm["message"]
    assert "radius 4 Km" in mm["var_text"] and "radius 5 Km" in mm["zone_text"]


def test_volcano_detail_has_zone(api, db):
    r = api.get("/api/public/volcanoes/LWK")
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["official_zone"]["RADUM"] == 5000 and d["official_zone_geometry"]["type"] == "MultiPolygon"
    assert d["zone_mismatch"]["var_radius_km"] == 4.0


# ======================= simulasi: VAR lebih luas -> draf -> setujui -> rute =======================
def _sim_on(api, db):
    h = login(api, "admin")
    r = api.post("/api/ops/simulation", json={"enabled": True, "scenario": "merapi_naik_awas"}, headers=h)
    assert r.status_code == 200, r.text
    return h


def test_sim_var_creates_draft_that_does_not_affect_routes_until_approved(api, db, ntfy, valhalla):
    _sim_on(api, db)
    hb = login(api, "bpbd.sleman")
    zs = api.get("/api/ops/zones?status=draf", headers=hb).json()["data"]
    drafts = [z for z in zs if z["volcano_code"] == "MER" and z["kind"] == "radius"]
    assert len(drafts) == 1 and drafts[0]["radius_km"] == 7.0 and drafts[0]["simulated"]
    assert "bukan peta resmi" in drafts[0]["label"] and "radius 7 km" in drafts[0]["source_sentence"]
    pub = api.get("/api/public/zones").json()
    assert all(z["status"] == "disetujui" for z in pub["data"]) and drafts[0]["id"] not in {z["id"] for z in pub["data"]}
    assert pub["attribution"]["source"] == "MAGMA Indonesia, PVMBG"

    # Kalitengah Kidul (±6,4 km tenggara) di luar zona resmi -> rute satu leg
    r = api.get("/api/public/route", params={"from": "-7.592,110.472", "mode": "foot"})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["origin_in_zone"] is False

    # posko tidak boleh menyetujui; tanpa konfirmasi ditolak
    assert api.post(f"/api/ops/zones/{drafts[0]['id']}/approve", json={"confirm": True},
                    headers=login(api, "posko.pakem")).status_code == 403
    assert api.post(f"/api/ops/zones/{drafts[0]['id']}/approve", json={}, headers=hb).status_code == 422
    from app.alerts.push import broker
    q = broker.subscribe("sim:*")
    ok = api.post(f"/api/ops/zones/{drafts[0]['id']}/approve", json={"confirm": True}, headers=hb)
    assert ok.status_code == 200 and ok.json()["data"]["status"] == "disetujui"
    assert q.get_nowait()["event"] == "route_update"
    broker.unsubscribe("sim:*", q)
    assert api.post(f"/api/ops/zones/{drafts[0]['id']}/approve", json={"confirm": True}, headers=hb).status_code == 409

    valhalla.clear()
    r = api.get("/api/public/route", params={"from": "-7.592,110.472", "mode": "foot"})
    d = r.json()["data"]
    assert d["origin_in_zone"] is True and d["exit_point"] and len(valhalla) in (2, 4, 6)  # 2 leg x <=3 kandidat
    # leg 1 (keluar zona) tidak mengecualikan zona yang memuat asal; leg 2 mengecualikan semua zona
    assert len(valhalla[1]["exclude_polygons"]) >= 1
    exit_pt = Point(d["exit_point"]["lng"], d["exit_point"]["lat"])
    union = shape({"type": "Polygon", "coordinates": [valhalla[1]["exclude_polygons"][0]]})
    assert not union.contains(exit_pt)
    assert d["note"] == "Usulan rute. Ikuti arahan petugas di lapangan."
    assert d["destination"]["shelter_id"]


def test_route_validation_and_engine_down(api, db):
    from app.evac import routing
    assert api.get("/api/public/route", params={"from": "1,1"}).status_code == 422
    routing.set_engine(routing.Valhalla("http://127.0.0.1:9", httpx.Client(timeout=0.5)))
    try:
        r = api.get("/api/public/route", params={"from": "-7.70,110.43", "mode": "car"})
        assert r.status_code == 503 and "arahan petugas" in r.json()["error"]["message"]
    finally:
        routing.set_engine(None)


def test_road_block_from_mesh_needs_approval_then_reroutes(api, db, valhalla):
    from app.core.models import RoadBlock
    from app.mesh import service
    assert service.handle_up(db, "gt/v1/3404170/up/report",
                             {"node_id": "!node-a", "raw": "GTR|!node-a|3|0|-7.640,110.450"}) == "report"
    b = db.query(RoadBlock).one()
    assert b.status == "perlu_verifikasi" and b.source == "mesh"
    hb = login(api, "bpbd.sleman")
    valhalla.clear()
    api.get("/api/public/route", params={"from": "-7.70,110.43", "mode": "car"})
    assert all(len(c["exclude_polygons"]) == 0 for c in valhalla)   # belum disetujui: tidak dipakai
    t0 = time.perf_counter()
    assert api.post(f"/api/ops/road-blocks/{b.id}/approve", json={"confirm": True}, headers=hb).status_code == 200
    valhalla.clear()
    api.get("/api/public/route", params={"from": "-7.70,110.43", "mode": "car"})
    assert time.perf_counter() - t0 < 5
    assert valhalla and all(len(c["exclude_polygons"]) == 1 for c in valhalla)
    reps = api.get("/api/ops/mesh/reports", headers=hb).json()["data"]
    assert reps[0]["label"] == "Jalan putus" and reps[0]["road_block_id"] == str(b.id)


# ======================= pengungsian & check-in (F08) =======================
def _shelter(api, name):
    return next(s for s in api.get("/api/public/shelters").json()["data"] if s["name"].startswith(name))


def test_checkins_occupancy_alternatives_and_privacy(api, db):
    from app.core.models import Household
    hp = login(api, "bpbd.sleman")
    s = _shelter(api, "Masjid Umbulharjo")         # kapasitas 60
    codes = [h.qr_code for h in db.query(Household).order_by(Household.qr_code).limit(30)]
    assert all(c.startswith("KK-") and len(c) == 9 for c in codes)   # kode acak, bukan NIK/nama
    total = 0
    t0 = time.perf_counter()
    for i, code in enumerate(codes[:5]):
        r = api.post("/api/ops/checkins", json={"shelter_id": s["id"], "household_code": code, "request_id": f"r-{i}",
                                                "composition": {"lansia": 1}, "searchable": i == 0}, headers=hp)
        assert r.status_code == 201, r.text
        total += r.json()["data"]["people"]
    assert time.perf_counter() - t0 < 3
    assert _shelter(api, "Masjid Umbulharjo")["occupied"] == total
    # idempoten: request_id sama tidak menambah
    again = api.post("/api/ops/checkins", json={"shelter_id": s["id"], "household_code": codes[0], "request_id": "r-0"},
                     headers=hp)
    assert again.status_code == 200 and _shelter(api, "Masjid Umbulharjo")["occupied"] == total
    dup = api.post("/api/ops/checkins", json={"shelter_id": s["id"], "household_code": codes[0]}, headers=hp)
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "duplicate"
    # isi sampai > 90%
    i = 5
    while _shelter(api, "Masjid Umbulharjo")["occupancy_pct"] <= 90:
        r = api.post("/api/ops/checkins", json={"shelter_id": s["id"], "household_code": codes[i]}, headers=hp)
        i += 1
        if r.status_code == 409:
            break
    sh = _shelter(api, "Masjid Umbulharjo")
    assert sh["occupancy_level"] == "merah" and sh["alternatives"]
    assert all(a["occupancy_pct"] < 70 for a in sh["alternatives"])
    full = api.post("/api/ops/checkins", json={"shelter_id": s["id"], "head_name": "Uji", "people": 30}, headers=hp)
    assert full.status_code == 409 and full.json()["error"]["alternatives"]
    # data publik tanpa nama
    pub = api.get("/api/public/shelters").text
    assert "head_name" not in pub
    # Cari Keluarga: hanya yang setuju, tanpa nama di respons
    first = db.query(Household).filter(Household.qr_code == codes[0]).one()
    from app.core.crypto import decrypt
    nm = decrypt(first.head_name_enc).replace(" (sintetis)", "")
    assert nm not in pub
    res = api.get("/api/public/family-search", params={"name": nm}).json()["data"]
    assert res and res[0]["shelter_name"].startswith("Masjid Umbulharjo") and nm not in str(res)
    second = db.query(Household).filter(Household.qr_code == codes[1]).one()
    nm2 = decrypt(second.head_name_enc).replace(" (sintetis)", "")
    if nm2 != nm:
        assert all(x["shelter_id"] == s["id"] for x in
                   api.get("/api/public/family-search", params={"name": nm2}).json()["data"]) is True
    # checkout
    cid = api.get("/api/ops/checkins", headers=hp).json()["data"][0]["id"]
    assert api.post(f"/api/ops/checkins/{cid}/checkout", headers=hp).status_code == 200


def test_checkin_scope_and_zone(api, db):
    hp = login(api, "posko.pakem")                  # cakupan 3404160
    s = _shelter(api, "Masjid Umbulharjo")          # 3404170
    r = api.post("/api/ops/checkins", json={"shelter_id": s["id"], "head_name": "Uji", "people": 2}, headers=hp)
    assert r.status_code == 403
    assert api.post("/api/ops/checkins", json={"shelter_id": s["id"], "head_name": "x", "people": 2}).status_code == 401


def test_checkin_rejected_in_active_zone(api, db, ntfy):
    _sim_on(api, db)
    hb = login(api, "bpbd.sleman")
    zid = next(z["id"] for z in api.get("/api/ops/zones?status=draf", headers=hb).json()["data"] if z["kind"] == "radius")
    api.post(f"/api/ops/zones/{zid}/approve", json={"confirm": True}, headers=hb)
    s = _shelter(api, "Barak Pengungsian Glagaharjo")   # ±6,5 km dari puncak -> di dalam 7 km
    assert s["in_zone"] is True and s["alternatives"]
    r = api.post("/api/ops/checkins", json={"shelter_id": s["id"], "head_name": "Uji", "people": 2}, headers=hb)
    assert r.status_code == 422 and r.json()["error"]["code"] == "zone"


# ======================= jemput prioritas (F09) =======================
def test_solver_capacity_and_priority():
    import random

    from app.evac.pickups import solve
    rng = random.Random(7)
    V, n_stops = 3, 20
    pts = [(rng.uniform(0, 10), rng.uniform(0, 10)) for _ in range(V + 1 + n_stops)]
    m = [[((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 * 60 for b in pts] for a in pts]
    demands = [0] * (V + 1) + [1] * n_stops
    prios = [0] * (V + 1) + [3 if i % 4 == 0 else 1 if i % 4 in (1, 2) else 2 for i in range(n_stops)]
    t0 = time.perf_counter()
    routes, dropped = solve(m, list(range(V)), V, demands, [7, 7, 7], prios, {}, seconds=2)
    assert time.perf_counter() - t0 < 10
    assert not dropped and all(len(r) <= 7 for r in routes)
    assert sorted(x for r in routes for x in r) == list(range(V + 1, V + 1 + n_stops))
    pos = {node: k for r in routes for k, node in enumerate(r)}
    mean = lambda p: sum(pos[i] for i in pos if prios[i] == p) / max(1, sum(1 for i in pos if prios[i] == p))  # noqa: E731
    assert mean(3) < mean(1)


def test_solver_wheelchair_only_on_capable_vehicle():
    from app.evac.pickups import solve
    m = [[0 if i == j else 60 * abs(i - j) for j in range(6)] for i in range(6)]
    routes, dropped = solve(m, [0, 1], 2, [0, 0, 0, 1, 1, 1], [3, 3], [0, 0, 0, 3, 1, 1], {3: [1]}, 1)
    assert 3 in routes[1] and not dropped


def test_pickup_plan_endpoint(api, db, ntfy, valhalla):
    _sim_on(api, db)
    hb = login(api, "bpbd.sleman")
    zid = next(z["id"] for z in api.get("/api/ops/zones?status=draf", headers=hb).json()["data"] if z["kind"] == "radius")
    api.post(f"/api/ops/zones/{zid}/approve", json={"confirm": True}, headers=hb)
    hd = login(api, "desa.cangkringan")
    vul = api.get("/api/ops/vulnerable?in_zone=true", headers=hd).json()["data"]
    assert vul and all(v["name"].endswith("(sintetis)") for v in vul)
    t0 = time.perf_counter()
    r = api.post("/api/ops/pickups/plan", json={"in_zone_only": True}, headers=hd)
    assert r.status_code == 200, r.text
    assert time.perf_counter() - t0 < 10
    plan = r.json()["data"]
    assert plan["matrix_source"] == "valhalla" and plan["destination"]["name"]
    seats = {v["name"]: v["seats"] for v in plan["vehicles"]}
    for v in plan["vehicles"]:
        assert v["load"] <= seats[v["name"]]
        for st in v["stops"]:
            if any(p["needs_wheelchair"] for p in st["persons"]):
                assert v["wheelchair"]
    served = sum(len(st["persons"]) for v in plan["vehicles"] for st in v["stops"])
    assert served + sum(len(u["persons"]) for u in plan["unassigned"]) == len(vul)
    pid = plan["vehicles"][0]["stops"][0]["persons"][0]["id"] if plan["vehicles"][0]["stops"] else vul[0]["id"]
    assert api.post(f"/api/ops/pickups/{pid}/done", json={}, headers=hd).status_code == 422
    assert api.post(f"/api/ops/pickups/{pid}/done", json={"confirm": True}, headers=hd).status_code == 200
    assert pid not in {v["id"] for v in api.get("/api/ops/vulnerable?in_zone=true", headers=hd).json()["data"]}
    # nama warga tidak pernah muncul di endpoint publik
    pub = api.get("/api/public/shelters").text + api.get("/api/public/zones").text
    assert not any(v["name"] in pub for v in vul)
    assert api.post("/api/ops/pickups/plan", headers=login(api, "posko.pakem")).status_code == 403


def test_pickup_matrix_falls_back_when_engine_down(api, db):
    from app.evac import routing
    routing.set_engine(routing.Valhalla("http://127.0.0.1:9", httpx.Client(timeout=0.5)))
    try:
        r = api.post("/api/ops/pickups/plan", json={"in_zone_only": False}, headers=login(api, "desa.cangkringan"))
        d = r.json()["data"]
        assert r.status_code == 200 and d["matrix_source"] == "estimasi_garis_lurus"
        assert all((v["geometry"] or {}).get("source", "garis_lurus") == "garis_lurus" for v in d["vehicles"])
    finally:
        routing.set_engine(None)


# ======================= Kentongan Mesh (F13) =======================
def test_announce_requires_confirm_and_publishes(api, hazards, ntfy):
    db = hazards
    from app.mesh import mqtt
    bus = mqtt.MemoryBus()
    mqtt.set_bus(bus)
    try:
        _sim_on(api, db)
        hd = login(api, "desa.cangkringan")
        from app.core.models import Alert
        a = db.query(Alert).filter(Alert.simulated.is_(True), Alert.source_type == "VAR").one()
        r = api.post("/api/ops/announce", json={"alert_id": str(a.id)}, headers=hd)
        assert r.status_code == 422 and not bus.sent
        prev = api.get("/api/ops/announce/preview", params={"alert_id": str(a.id)}, headers=hd).json()["data"]
        assert prev["text"].startswith("[SIMULASI] GT|") and not bus.sent
        r = api.post("/api/ops/announce", json={"alert_id": str(a.id), "confirm": True}, headers=hd)
        assert r.status_code == 200, r.text
        assert [t for t, _ in bus.sent] == ["gt/v1/3404170/down/alert"]       # hanya cakupan akun
        p = bus.sent[0][1]
        assert len(p["mesh_text"].encode()) <= 200 and "bukan kanal resmi" in p["mesh_text"] and p["simulated"]
        from app.mesh import service
        assert service.handle_up(db, "gt/v1/3404170/up/ack", {"node_id": "!node-a", "alert_id": str(a.id)}) == "ack"
        assert service.handle_up(db, "gt/v1/3404170/up/node", {"node_id": "!node-b", "battery": 62}) == "node"
        nodes = {n["id"]: n for n in api.get("/api/ops/mesh/nodes", headers=hd).json()["data"]}
        assert nodes["!node-a"]["ack"] and nodes["!node-a"]["online"] and nodes["!node-b"]["battery"] == 62
        assert service.handle_up(db, "gt/v1/xx/up/ack", {"node_id": "a"}) is None
        assert service.handle_up(db, "gt/v1/3404170/down/alert", {"node_id": "a"}) is None
        assert api.post("/api/ops/mesh/sound", json={"alert_id": str(a.id), "region_id": "3404170"},
                        headers=hd).status_code == 422
        assert api.post("/api/ops/mesh/sound", json={
            "alert_id": str(a.id), "region_id": "3404170", "confirm": True,
        }, headers=hd).status_code == 409
        assert len(bus.sent) == 1
    finally:
        mqtt.set_bus(None)


def test_sound_requires_target_in_requested_region(api, db):
    from app.core.models import Alert, MeshNode
    from app.mesh import mqtt

    a = Alert(source_type="VAR", source_id="uji-bunyi", title="Uji", text_verbatim="Uji", simulated=False)
    node = MeshNode(id="!abcd1234", name="Node uji", region_id="3404170")
    db.add_all([a, node])
    db.commit()
    hd = login(api, "bpbd.sleman")
    body = {"alert_id": str(a.id), "region_id": "3404170", "node_id": "!00000000", "confirm": True}
    bus = mqtt.MemoryBus()
    mqtt.set_bus(bus)
    try:
        assert api.post("/api/ops/mesh/sound", headers=hd, json=body).status_code == 404
        assert not bus.sent
        body["node_id"] = node.id
        assert api.post("/api/ops/mesh/sound", headers=hd, json=body).status_code == 200
        topic, payload = bus.sent[0]
        assert topic == "gt/v1/3404170/down/sound"
        assert payload["node_id"] == node.id and payload["short_code"] == a.short_code[:4]
        assert payload["simulated"] is False
    finally:
        mqtt.set_bus(None)


def test_household_lookup_for_posko(api, db):
    from app.core.models import Household
    code = db.query(Household).first().qr_code
    hp = login(api, "posko.pakem")
    r = api.get(f"/api/ops/households/{code}", headers=hp)
    assert r.status_code == 200 and r.json()["data"]["head_name"].endswith("(sintetis)")
    assert api.get(f"/api/ops/households/{code}").status_code == 401
    assert api.get("/api/ops/households/KK-TIDAKADA", headers=hp).status_code == 404


def test_road_blocks_and_mesh_reports_follow_training_session(api, db, ntfy, valhalla):
    from app.evac.context import run_key
    from app.mesh import service

    admin = login(api, "admin")
    route = "/api/public/route"
    point = {"from": "-7.70,110.43", "mode": "car"}
    p = {"lat": -6.2, "lng": 106.8}
    live = api.post("/api/ops/road-blocks", json=dict(p, note="operasi"), headers=admin)
    assert live.status_code == 201 and not live.json()["simulated"]
    assert api.post("/api/ops/simulation", json={"enabled": True, "scenario": "merapi_naik_awas"},
                    headers=admin).status_code == 200
    trial = api.post("/api/ops/road-blocks", json=dict(p, note="latihan"), headers=admin)
    assert trial.status_code == 201 and trial.json()["simulated"]
    trial_id = trial.json()["data"]["id"]

    topic = "gt/v1/3404170/up/report"
    report = dict(p, node_id="!node-a", code=3, simulated=True, simulation_run=run_key(db))
    assert service.handle_up(db, topic, report) == "report"
    assert service.handle_up(db, topic, dict(report, simulation_run="latihan-kedaluwarsa")) is None
    assert service.handle_up(db, "gt/v1/3471040/up/report", report) is None
    live_report = dict(p, node_id="!node-a", code=3)
    assert service.handle_up(db, topic, live_report) == "report"

    reports = api.get("/api/ops/mesh/reports", headers=admin).json()
    assert reports["simulated"] and len(reports["data"]) == 1
    assert {b["note"] for b in api.get("/api/ops/road-blocks", headers=admin).json()["data"]} == {
        "latihan", "Laporan node !node-a",
    }
    assert api.get(route, params=point).json()["data"]["road_blocks_avoided"] == 1
    assert api.post("/api/ops/simulation", json={"enabled": False}, headers=admin).status_code == 200

    assert service.handle_up(db, topic, report) is None
    assert api.post(f"/api/ops/road-blocks/{trial_id}/approve", json={"confirm": True}, headers=admin).status_code == 404
    reported_id = reports["data"][0]["id"]
    assert api.post(f"/api/ops/mesh/reports/{reported_id}/handle", headers=admin).status_code == 404
    assert {b["note"] for b in api.get("/api/ops/road-blocks", headers=admin).json()["data"]} == {
        "operasi", "Laporan node !node-a",
    }
    live_route = api.get(route, params=point)
    assert not live_route.json()["simulated"] and live_route.json()["data"]["road_blocks_avoided"] == 1
