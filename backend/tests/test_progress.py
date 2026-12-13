"""Alur F27 memakai PostGIS sungguhan dan fixture MAGMA, tanpa akses jaringan ESDM."""
import uuid

import pytest
from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import Point, shape
from sqlalchemy import delete, select

from app.core.crypto import encrypt
from app.core.models import EvacEpisode, Household, VulnerablePerson
from app.evac import geo, zones
from app.magma.client import get_client
from app.magma.service import MagmaService
from tests.conftest import login
from tests.test_evac import _sim_on


@pytest.fixture
def setup_progress(db):
    from app.magma.poller import refresh_region_hazards
    refresh_region_hazards()
    db.execute(delete(VulnerablePerson))
    db.execute(delete(Household))
    v = next(v for v in MagmaService(get_client()).volcanoes().data if v["code"] == "MER")
    official = zones.refresh_official(db, v)
    # Geometri terkendali untuk oracle 5 → 7 km; fixture WMS umum bukan lingkaran.
    official.geom = from_shape(geo.as_multi(geo.circle(v["lat"], v["lng"], 5)), srid=4326)
    official.radius_km = 5
    official.official_props = {**official.official_props, "RADUM": 5000}
    homes = []
    for i, km in enumerate([3, 4, 6, 6.7, 8]):
        lng, lat = geo.offset(v["lat"], v["lng"], km, 180)
        h = Household(qr_code=f"TEST-{i}", head_name_enc=encrypt(f"Keluarga Fiktif {i}"), region_id="3404170",
                      desa="Desa Uji", dusun=f"Dusun {i // 2}", members=3, searchable=False,
                      geom=from_shape(Point(lng, lat), srid=4326))
        db.add(h)
        homes.append(h)
    db.commit()
    return homes


def _progress(api, headers):
    r = api.get("/api/ops/evac-progress?volcano_code=MER", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()["data"]


def _approve(api, headers):
    drafts = api.get("/api/ops/zones?status=draf", headers=headers).json()["data"]
    draft = next(z for z in drafts if z["volcano_code"] == "MER" and z["kind"] == "radius")
    r = api.post(f"/api/ops/zones/{draft['id']}/approve", json={"confirm": True}, headers=headers)
    assert r.status_code == 200, r.text
    return draft


def test_zone_draft_approval_and_independent_geometry_count(api, db, setup_progress, ntfy):
    headers = _sim_on(api, db)
    before = _progress(api, headers)
    assert _progress(api, headers)["episode"]["id"] == before["episode"]["id"]
    drafts = api.get("/api/ops/zones?status=draf", headers=headers).json()["data"]
    draft = next(z for z in drafts if z["kind"] == "radius" and z["volcano_code"] == "MER")
    impact = api.get(f"/api/ops/zones/{draft['id']}/impact", headers=headers)
    assert impact.status_code == 200, impact.text
    assert _progress(api, headers)["episode"]["id"] == before["episode"]["id"]
    _approve(api, headers)
    after = _progress(api, headers)
    current, previous = shape(after["zones"]["current"]), shape(after["zones"]["previous"])
    expected = [h for h in setup_progress if current.covers(to_shape(h.geom))]
    added = [h for h in expected if not previous.covers(to_shape(h.geom))]
    assert after["episode"]["id"] != before["episode"]["id"]
    assert after["totals"]["households"] == len(expected) == 4
    assert after["totals"]["new_households"] == len(added) == impact.json()["data"]["new_households"] == 2
    assert after["episode"]["previous_zone_label"] == "5 km"
    assert "7 km" in after["episode"]["recommendation_text"]
    assert after["episode"]["simulated"] is True
    assert db.scalar(select(EvacEpisode).where(EvacEpisode.id == uuid.UUID(after["episode"]["id"]))).previous_id


def test_checkin_self_evacuation_progress_report_and_privacy(api, db, setup_progress, ntfy):
    headers = _sim_on(api, db)
    _approve(api, headers)
    before = _progress(api, headers)
    homes = api.get(f"/api/ops/evac-progress/{before['episode']['id']}/households", headers=headers).json()["data"]
    shelters = api.get("/api/public/shelters").json()["data"]
    shelter = next(s for s in shelters if not s["in_zone"] and s["capacity"] >= 20)
    body = {"shelter_id": shelter["id"], "household_code": homes[0]["code"], "request_id": "progress-1"}
    assert api.post("/api/ops/checkins", json=body, headers=headers).status_code == 201
    assert _progress(api, headers)["totals"]["safe_households"] == 1
    assert api.post("/api/ops/checkins", json=body, headers=headers).status_code == 200
    assert _progress(api, headers)["totals"]["safe_households"] == 1
    for h in homes[1:]:
        url = f"/api/ops/households/{h['id']}/self-evacuated"
        assert api.post(url, json={}, headers=headers).status_code == 422
        assert api.post(url, json={"confirm": True}, headers=headers).status_code == 200
        assert api.post(url, json={"confirm": True}, headers=headers).status_code == 200
    after = _progress(api, headers)
    assert after["totals"]["safe_households"] == after["totals"]["households"] == 4
    assert sum(d["safe"] + d["self_evacuated"] for d in after["dusun"]) == after["totals"]["safe_households"]
    assert after["timeline"][-1]["percent"] == 100
    report = api.get(f"/api/ops/evac-progress/{after['episode']['id']}/report.md", headers=headers)
    assert report.status_code == 200
    assert after["episode"]["recommendation_text"] in report.text
    assert "bukan data resmi PVMBG" in report.text
    assert "Capai 50%:" in report.text and "Capai 100%:" in report.text
    assert "SIMULASI — BUKAN DATA RESMI" in report.text
    assert "Kabar:" in report.text
    assert all(h["head_name"] not in report.text and h["code"] not in report.text for h in homes)


def test_shelter_inside_new_zone_requires_move(api, db, setup_progress, ntfy):
    headers = _sim_on(api, db)
    baseline = _progress(api, headers)
    shelter = next(s for s in api.get("/api/public/shelters").json()["data"]
                   if s["name"].startswith("Barak Pengungsian Glagaharjo"))
    home = setup_progress[0]
    r = api.post("/api/ops/checkins", json={"shelter_id": shelter["id"], "household_code": home.qr_code}, headers=headers)
    assert r.status_code == 201, r.text
    assert _progress(api, headers)["totals"]["safe_households"] == 1
    _approve(api, headers)
    after = _progress(api, headers)
    assert after["episode"]["id"] != baseline["episode"]["id"]
    assert after["totals"]["safe_households"] == 0
    moved = api.get(f"/api/ops/evac-progress/{after['episode']['id']}/households?status=perlu_pindah",
                    headers=headers).json()["data"]
    assert [h["id"] for h in moved] == [str(home.id)]
    assert next(s for s in after["shelters_in_zone"] if s["id"] == shelter["id"])["occupants"] == home.members


def test_roles_and_scope_never_expose_other_region_households(api, db, setup_progress, ntfy):
    admin = _sim_on(api, db)
    _approve(api, admin)
    episode = _progress(api, admin)["episode"]["id"]
    assert api.get("/api/ops/evac-progress").status_code == 401
    observer = login(api, "pengamat")
    posko = login(api, "posko.pakem")
    for headers in [observer, posko]:
        assert api.get("/api/ops/evac-progress", headers=headers).status_code == 403
        assert api.get(f"/api/ops/evac-progress/{episode}/households", headers=headers).status_code == 403
    other = login(api, "bpbd.magelang")
    assert _progress(api, other)["totals"]["households"] == 0
    assert api.get(f"/api/ops/evac-progress/{episode}/households", headers=other).json()["data"] == []
    h = setup_progress[0]
    assert api.post(f"/api/ops/households/{h.id}/self-evacuated",
                    json={"confirm": True}, headers=other).status_code == 404
    assert api.get(f"/api/ops/evac-progress/{episode}/report.md", headers=login(api, "desa.cangkringan")).status_code == 403


def test_training_records_are_separate_from_normal_and_next_training(api, db, setup_progress, ntfy):
    admin = _sim_on(api, db)
    _approve(api, admin)
    before = _progress(api, admin)
    home = setup_progress[0]
    shelter = next(s for s in api.get("/api/public/shelters").json()["data"] if not s["in_zone"])
    assert api.post("/api/ops/checkins", headers=admin, json={
        "shelter_id": shelter["id"], "household_code": home.qr_code, "request_id": "training-checkin",
    }).status_code == 201
    assert _progress(api, admin)["totals"]["safe_households"] == 1
    assert api.post("/api/ops/simulation", headers=admin, json={"enabled": False}).status_code == 200
    assert _progress(api, admin)["totals"]["safe_households"] == 0
    assert api.get("/api/ops/checkins", headers=admin).json()["data"] == []
    assert api.get(f"/api/ops/evac-progress/{before['episode']['id']}/report.md", headers=admin).status_code == 404
    _sim_on(api, db)
    new = _progress(api, admin)
    assert new["totals"]["safe_households"] == 0
    assert new["totals"]["households"] == 2
    assert new["episode"]["zone_label"] == "5 km"


def test_public_simulation_details_follow_current_run_only(api, db, setup_progress, ntfy):
    admin = _sim_on(api, db)
    alert = api.get("/api/public/sim/alerts").json()["data"][0]
    assert api.get(f"/api/public/alerts/{alert['id']}").status_code == 404
    assert api.get(f"/api/public/sim/alerts/{alert['id']}").status_code == 200
    detail = api.get("/api/public/sim/volcanoes/MER")
    assert detail.status_code == 200
    assert detail.json()["simulated"] is True
    assert detail.json()["data"]["level"] == 4
    assert "7 km" in detail.json()["data"]["var_latest"]["recommendation"]
    assert detail.json()["data"]["zone_mismatch"]["var_radius_km"] == 7
    assert api.get("/api/public/volcanoes/MER").json()["data"]["level"] == 3
    api.post("/api/ops/simulation", headers=admin, json={"enabled": False})
    assert api.get("/api/public/sim/volcanoes/MER").status_code == 404
    _sim_on(api, db)
    assert api.get(f"/api/public/sim/alerts/{alert['id']}").status_code == 404
    assert len(api.get("/api/public/sim/alerts").json()["data"]) == 1


def test_household_in_unsafe_shelter_can_be_picked_up_from_shelter(api, db, setup_progress, ntfy):
    from app.core.models import Shelter
    from app.evac import pickups

    admin = _sim_on(api, db)
    home = setup_progress[0]
    person = VulnerablePerson(household_id=home.id, name_enc=encrypt("Warga Fiktif"),
                              category="lansia", priority=3, needs_wheelchair=False)
    db.add(person)
    db.commit()
    shelter = next(s for s in api.get("/api/public/shelters").json()["data"]
                   if s["name"].startswith("Barak Pengungsian Glagaharjo"))
    assert api.post("/api/ops/checkins", headers=admin, json={
        "shelter_id": shelter["id"], "household_code": home.qr_code,
    }).status_code == 201
    _approve(api, admin)
    assert api.post(f"/api/ops/households/{home.id}/self-evacuated",
                    headers=admin, json={"confirm": True}).status_code == 409
    stops = pickups.pending_persons(db, lambda _: True, True, True)
    stop = next(s for s in stops if s.household.id == home.id)
    point = to_shape(db.get(Shelter, uuid.UUID(shelter["id"])).geom)
    assert (stop.lng, stop.lat) == (point.x, point.y)
    assert any(p.id == person.id for p in stop.persons)


def test_pickup_completion_does_not_modify_normal_operation(api, db, setup_progress, ntfy):
    admin = _sim_on(api, db)
    _approve(api, admin)
    person = VulnerablePerson(household_id=setup_progress[0].id, name_enc=encrypt("Warga Fiktif"),
                              category="lansia", priority=3, needs_wheelchair=False)
    db.add(person)
    db.commit()
    assert api.post(f"/api/ops/pickups/{person.id}/done", headers=admin, json={"confirm": True}).status_code == 200
    assert _progress(api, admin)["totals"]["vulnerable_picked"] == 1
    db.refresh(person)
    assert person.picked_up_at is None
    api.post("/api/ops/simulation", headers=admin, json={"enabled": False})
    assert _progress(api, admin)["totals"]["vulnerable_picked"] == 0
    _sim_on(api, db)
    assert _progress(api, admin)["totals"]["vulnerable_picked"] == 0


def test_request_id_replay_cannot_disclose_another_region(api, db, setup_progress, ntfy):
    admin = _sim_on(api, db)
    shelter = next(s for s in api.get("/api/public/shelters").json()["data"] if not s["in_zone"])
    body = {"shelter_id": shelter["id"], "household_code": setup_progress[0].qr_code, "request_id": "scoped-request"}
    assert api.post("/api/ops/checkins", headers=admin, json=body).status_code == 201
    foreign = login(api, "bpbd.magelang")
    assert api.post("/api/ops/checkins", headers=foreign, json=body).status_code == 403
    body["household_code"] = setup_progress[1].qr_code
    assert api.post("/api/ops/checkins", headers=admin, json=body).status_code == 409


def test_manual_zone_keeps_source_text_without_inventing_a_radius(db, setup_progress):
    from datetime import datetime, timezone

    from app.core.models import HazardZone
    from app.evac.progress import ensure_current

    official = zones.official_zone(db, "MER")
    manual = HazardZone(volcano_code="MER", kind="manual", status="disetujui",
                        geom=from_shape(geo.as_multi(geo.circle(-7.54, 110.44, 9)), srid=4326),
                        source_sentence=None, simulated=False, meta={}, approved_at=datetime.now(timezone.utc))
    db.add(manual)
    db.flush()
    episode = ensure_current(db, "MER")
    assert episode.label == "Zona kerja manual"
    assert episode.recommendation_text == official.source_sentence
