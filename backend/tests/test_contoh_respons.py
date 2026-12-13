"""Pembuat contoh respons untuk frontend (issue #17). Bukan uji biasa: jalan hanya bila GEN_CONTOH=1.

    GEN_CONTOH=1 pytest tests/test_contoh_respons.py   ->  docs/contoh-respons/*.json

Semua data sintetis (seed demo + simulasi + fixture MAGMA). Valhalla dipalsukan.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from tests.conftest import login
from tests.test_evac import valhalla  # noqa: F401  (fixture)

OUT = Path(__file__).resolve().parents[2] / "docs" / "contoh-respons"
pytestmark = pytest.mark.skipif(os.environ.get("GEN_CONTOH") != "1", reason="hanya untuk membuat contoh respons")


def _save(name: str, r) -> dict:
    assert r.status_code < 300, (name, r.status_code, r.text)
    body = r.json()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return body


def _trim(body: dict, n: int = 3) -> dict:
    if isinstance(body.get("data"), list):
        body["data"] = body["data"][:n]
    return body


def test_generate(api, hazards, ntfy, valhalla):  # noqa: F811
    from app.mesh import mqtt, service
    mqtt.set_bus(mqtt.MemoryBus())
    try:
        _save("public_volcano_LWK", api.get("/api/public/volcanoes/LWK"))
        ha = login(api, "admin")
        api.post("/api/ops/simulation", json={"enabled": True, "scenario": "merapi_naik_awas"}, headers=ha)
        hb = login(api, "bpbd.sleman")
        drafts = _save("ops_zones_draf", api.get("/api/ops/zones?status=draf", headers=hb))["data"]
        zid = next(z["id"] for z in drafts if z["kind"] == "radius")
        _save("ops_zone_approve", api.post(f"/api/ops/zones/{zid}/approve", json={"confirm": True}, headers=hb))
        _save("public_zones", api.get("/api/public/zones?simulated=true"))
        _save("public_route_dalam_zona", api.get("/api/public/route", params={"from": "-7.592,110.472", "mode": "foot"}))
        _save("public_route_luar_zona", api.get("/api/public/route", params={"from": "-7.700,110.430", "mode": "car"}))
        shelters = _save("public_shelters", api.get("/api/public/shelters"))["data"]
        target = next(s for s in shelters if not s["in_zone"])
        from app.core.models import Household
        codes = [x.qr_code for x in hazards.query(Household).order_by(Household.qr_code).limit(2)]
        _save("ops_checkin", api.post("/api/ops/checkins", json={
            "shelter_id": target["id"], "household_code": codes[0], "request_id": "contoh-1",
            "composition": {"lansia": 1, "balita": 1}, "searchable": True}, headers=hb))
        _save("ops_checkins", api.get("/api/ops/checkins", headers=hb))
        _save("ops_household", api.get(f"/api/ops/households/{codes[1]}", headers=hb))
        hd = login(api, "desa.cangkringan")
        _save("ops_vulnerable", _trim_resp(api.get("/api/ops/vulnerable?in_zone=true", headers=hd), 5))
        _save("ops_vehicles", api.get("/api/ops/vehicles", headers=hd))
        _save("ops_pickups_plan", api.post("/api/ops/pickups/plan", json={"in_zone_only": True}, headers=hd))
        service.handle_up(hazards, "gt/v1/3404170/up/report",
                          {"node_id": "!kalitengah", "raw": "GTR|!kalitengah|3|0|-7.640,110.450"})
        service.handle_up(hazards, "gt/v1/3404170/up/node", {"node_id": "!srunen", "battery": 71})
        _save("ops_road_blocks", api.get("/api/ops/road-blocks", headers=hb))
        from app.core.models import Alert
        a = hazards.query(Alert).filter(Alert.simulated.is_(True), Alert.source_type == "VAR").first()
        _save("ops_announce_preview", api.get("/api/ops/announce/preview", params={"alert_id": str(a.id)}, headers=hd))
        _save("ops_announce", api.post("/api/ops/announce", json={"alert_id": str(a.id), "confirm": True}, headers=hd))
        service.handle_up(hazards, "gt/v1/3404170/up/ack", {"node_id": "!kalitengah", "alert_id": str(a.id)})
        _save("ops_mesh_nodes", api.get("/api/ops/mesh/nodes", headers=hd))
        _save("ops_mesh_reports", api.get("/api/ops/mesh/reports", headers=hd))
    finally:
        mqtt.set_bus(None)


class _trim_resp:  # noqa: N801 - pembungkus kecil agar _save tetap menerima objek mirip Response
    def __init__(self, r, n):
        self.status_code, self.text, self._b = r.status_code, r.text, _trim(r.json(), n)

    def json(self):
        return self._b
