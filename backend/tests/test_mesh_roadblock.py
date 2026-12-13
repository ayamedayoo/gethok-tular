"""Regresi laporan jalan putus mesh pada batas area layanan."""
import pytest
from geoalchemy2.shape import to_shape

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
