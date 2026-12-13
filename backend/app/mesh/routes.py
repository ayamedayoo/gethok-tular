"""Endpoint Kentongan Mesh (PRD 11.2): umumkan dengan konfirmasi, bunyi, daftar node, laporan node."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth.deps import Principal, ensure_region, require_roles
from app.core.db import get_db
from app.core.envelope import attribution, envelope
from app.core.models import Alert, MeshNode, MeshReport
from app.evac.context import alert_in_context, run_key
from app.mesh import service

ops_router = APIRouter(prefix="/api/ops", tags=["kentongan mesh"])


class AnnounceBody(BaseModel):
    model_config = {"extra": "forbid"}
    alert_id: uuid.UUID
    node_group: str | None = Field(None, max_length=10, pattern=r"^\d+$")
    confirm: bool = False


@ops_router.get("/announce/preview")
def announce_preview(alert_id: uuid.UUID, user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                     db: Session = Depends(get_db)):
    """Teks yang AKAN dikirim, untuk dialog konfirmasi. Tidak mengirim apa pun."""
    a = db.get(Alert, alert_id)
    if not a or not alert_in_context(db, a):
        raise HTTPException(404, "kabar tidak ditemukan")
    text = service.mesh_text(db, a)
    regions = [r for r in service.target_regions(db, a) if user.can_access_region(r)]
    return envelope({"text": text, "bytes": len(text.encode()), "regions": regions},
                    attribution(a.detected_at, a.source_issued_at, stale_after_s=10 ** 9), a.simulated)


@ops_router.post("/announce")
def announce(body: AnnounceBody, user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
             db: Session = Depends(get_db)):
    if body.confirm is not True:
        raise HTTPException(422, "Konfirmasi diperlukan. Tanpa konfirmasi tidak ada yang dikirim ke kentongan.")
    a = db.get(Alert, body.alert_id)
    if not a or not alert_in_context(db, a):
        raise HTTPException(404, "kabar tidak ditemukan")
    if body.node_group:
        ensure_region(user, body.node_group)
        regions = [body.node_group]
    else:
        regions = [r for r in service.target_regions(db, a) if user.can_access_region(r)]
    if not regions:
        raise HTTPException(422, "Tidak ada kecamatan tujuan dalam cakupan akun ini.")
    res = service.announce(db, a, regions, user.id)
    return envelope(res, attribution(a.detected_at, a.source_issued_at, stale_after_s=10 ** 9), a.simulated)


class SoundBody(BaseModel):
    model_config = {"extra": "forbid"}
    alert_id: uuid.UUID
    region_id: str = Field(..., max_length=10, pattern=r"^\d+$")
    node_id: str | None = Field(None, max_length=20)
    confirm: bool = False


@ops_router.post("/mesh/sound")
def mesh_sound(body: SoundBody, user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
               db: Session = Depends(get_db)):
    if body.confirm is not True:
        raise HTTPException(422, "Konfirmasi diperlukan untuk membunyikan pengeras suara.")
    ensure_region(user, body.region_id)
    a = db.get(Alert, body.alert_id)
    if not a or not alert_in_context(db, a):
        raise HTTPException(404, "kabar tidak ditemukan")
    if a.simulated:
        raise HTTPException(409, "Pengeras suara fisik tidak tersedia untuk kabar latihan.")
    if body.node_id is not None:
        node = db.get(MeshNode, body.node_id)
        if node is None or node.region_id != body.region_id:
            raise HTTPException(404, "Node tidak ditemukan di kecamatan tujuan.")
    return envelope({"ok": service.sound(db, a, body.region_id, body.node_id)}, None, a.simulated)


@ops_router.get("/mesh/nodes")
def mesh_nodes(user: Principal = Depends(require_roles("desa", "bpbd", "admin")), db: Session = Depends(get_db)):
    return envelope(service.nodes(db, user.can_access_region), None)


class NodeBody(BaseModel):
    model_config = {"extra": "forbid"}
    id: str = Field(..., max_length=20, pattern=r"^[!A-Za-z0-9_\-]+$")
    name: str = Field(..., min_length=2, max_length=60)
    region_id: str = Field(..., max_length=10, pattern=r"^\d+$")
    lat: float | None = Field(None, ge=-11, le=6)
    lng: float | None = Field(None, ge=95, le=141)


@ops_router.post("/mesh/nodes", status_code=201)
def mesh_node_register(body: NodeBody, user: Principal = Depends(require_roles("bpbd", "admin")),
                       db: Session = Depends(get_db)):
    ensure_region(user, body.region_id)
    from geoalchemy2.shape import from_shape
    from shapely.geometry import Point
    n = db.get(MeshNode, body.id) or MeshNode(id=body.id)
    n.name, n.region_id = body.name, body.region_id
    if body.lat is not None and body.lng is not None:
        n.geom = from_shape(Point(body.lng, body.lat), srid=4326)
    db.add(n)
    db.commit()
    return envelope({"id": n.id, "name": n.name, "region_id": n.region_id}, None)


@ops_router.get("/mesh/reports")
def mesh_reports(open_only: bool = False, user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                 db: Session = Depends(get_db)):
    run = run_key(db)
    return envelope(service.reports(db, user.can_access_region, open_only, simulation_run=run), None, bool(run))


@ops_router.post("/mesh/reports/{report_id}/handle")
def mesh_report_handle(report_id: uuid.UUID, user: Principal = Depends(require_roles("desa", "bpbd", "admin")),
                       db: Session = Depends(get_db)):
    run = run_key(db)
    r = db.get(MeshReport, report_id)
    if not r or r.simulation_run != run:
        raise HTTPException(404, "laporan tidak ditemukan")
    n = db.get(MeshNode, r.node_id)
    if n and n.region_id:
        ensure_region(user, n.region_id)
    r.handled_at = datetime.now(timezone.utc)
    r.handled_by = user.id
    db.commit()
    return envelope(service.report_dict(r, n), None, bool(run))
