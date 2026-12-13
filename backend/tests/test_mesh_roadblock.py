"""Regresi laporan jalan putus mesh pada batas area layanan."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from geoalchemy2.shape import to_shape

from app.core.db import SessionLocal
from app.core.models import MeshReport, RoadBlock
from app.evac.roadblocks import SERVICE_BOUNDS
from app.mesh import service


@pytest.mark.parametrize("lat,lng", [(-11.0, 110.0), (-7.64, 95.0), (6.0, 141.0)])
def test_mesh_road_report_on_service_boundary(db, lat, lng):
    assert service.handle_up(db, "gt/v1/3404170/up/report", {
        "node_id": "!node-a", "code": 3, "lat": lat, "lng": lng,
    }) == "report"
    block = db.query(RoadBlock).one()
    assert db.query(MeshReport).one().road_block_id == block.id
    assert block.status == "perlu_verifikasi"
    geom = to_shape(block.geom)
    assert geom.length > 0 and SERVICE_BOUNDS.covers(geom)


def test_wifi_report_must_match_authenticated_topic(db):
    topic = "gt/v1/3404170/up/report/wifi-kalitengah"
    data = {"node_id": "another-node", "code": 2}
    assert service.handle_up(db, topic, data) is None
    assert db.query(MeshReport).count() == 0

    data["node_id"] = "wifi-kalitengah"
    assert service.handle_up(db, topic, data) == "report"
    assert db.query(MeshReport).one().node_id == "wifi-kalitengah"


def test_report_retry_creates_one_report_and_road_block(db):
    topic = "gt/v1/3404170/up/report"
    data = {"node_id": "!deadbeef", "code": 3, "lat": -7.64, "lng": 110.45, "message_id": "lora:abcd1234"}
    start = Barrier(2)

    def send():
        with SessionLocal() as session:
            start.wait(timeout=5)
            return service.handle_up(session, topic, data)

    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(send) for _ in range(2)]
        assert [job.result(timeout=10) for job in jobs] == ["report", "report"]

    assert db.query(MeshReport).one().road_block_id == db.query(RoadBlock).one().id
    assert service.handle_up(db, topic, dict(data, message_id="lora:abcd1235")) == "report"
    assert service.handle_up(db, topic, dict(data, node_id="!deadbeee")) == "report"
    assert db.query(MeshReport).count() == db.query(RoadBlock).count() == 3


def test_legacy_gateway_report_retry_uses_original_timestamp(db):
    topic = "gt/v1/3404170/up/report"
    data = {"node_id": "!deadbeef", "code": 2, "rx_at": "2026-12-13T09:43:53.000001Z"}
    assert service.handle_up(db, topic, data) == "report"
    assert service.handle_up(db, topic, dict(data)) == "report"
    assert service.handle_up(db, topic, dict(data, rx_at="2026-12-13T09:43:53.000002Z")) == "report"
    assert db.query(MeshReport).count() == 2
