"""Pulih: perkiraan kebutuhan logistik per pengungsian (PRD F20)."""
from __future__ import annotations

import csv
import io
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.models import Alert, Checkin, Region, Shelter
from app.evac.context import run_key
from app.magma.service import norm_name

GROUPS = ("balita", "lansia", "disabilitas", "ibu_hamil")
ASH_OK = {"GREEN"}


def load_config(path: Path | None = None) -> dict:
    return yaml.safe_load(Path(path or get_settings().logistics_config).read_text(encoding="utf-8"))


def compute(people: int, composition: dict[str, int], config: dict, vona_active: bool, days: int = 1) -> list[dict]:
    """Fungsi murni: dari jumlah orang + komposisi -> daftar kebutuhan."""
    counts = {"semua": people, **{g: int(composition.get(g, 0)) for g in GROUPS}}
    rows = []
    for it in config["items"]:
        if it.get("syarat") == "vona_aktif" and not vona_active:
            continue
        n = counts.get(it["per"], 0)
        qty = n * it["rasio"] * (1 if it.get("sekali") else days)
        rows.append({"key": it["key"], "nama": it["nama"], "satuan": it["satuan"],
                     "jumlah": math.ceil(qty) if it["satuan"] not in ("liter", "kg") else round(qty, 1),
                     "dasar": f"{n} {it['per']} × {it['rasio']} {it['satuan']}" + ("" if it.get("sekali") else "/hari"),
                     "alasan": "VONA aktif di gunung terkait" if it.get("syarat") == "vona_aktif" else None})
    return rows


def _vona_active(db: Session, volcano_name: str | None) -> bool:
    if not volcano_name:
        return False
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    rows = db.scalars(select(Alert).where(Alert.source_type == "VONA", Alert.detected_at >= since)).all()
    return any(norm_name((a.meta or {}).get("volcano_name")) == norm_name(volcano_name)
               and (a.meta or {}).get("color_code") not in ASH_OK for a in rows)


def needs(db: Session, shelter_id=None, days: int = 1, can_access=None) -> dict:
    cfg = load_config()
    q = select(Shelter)
    if shelter_id:
        q = q.where(Shelter.id == shelter_id)
    out = []
    for s in db.scalars(q).all():
        if can_access and not can_access(s.region_id):
            continue
        active = db.scalars(select(Checkin).where(Checkin.shelter_id == s.id,
                                                  Checkin.checked_out_at.is_(None),
                                                  Checkin.simulation_run == run_key(db))).all()
        people = sum(c.people for c in active)
        comp = {g: sum(int((c.composition or {}).get(g, 0)) for c in active) for g in GROUPS}
        region = db.get(Region, s.region_id)
        vname = (((region.hazard or {}).get("volcano") or {}).get("namobj")) if region else None
        va = _vona_active(db, vname)
        out.append({"shelter_id": str(s.id), "shelter": s.name, "region_id": s.region_id, "people": people,
                    "composition": comp, "related_volcano": vname, "vona_active": va,
                    "items": compute(people, comp, cfg, va, days)})
    return {"label": cfg.get("label"), "days": days, "shelters": out}


def to_csv(result: dict) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["pengungsian", "jumlah_orang", "kebutuhan", "jumlah", "satuan", "dasar_perhitungan"])
    for s in result["shelters"]:
        for it in s["items"]:
            w.writerow([s["shelter"], s["people"], it["nama"], it["jumlah"], it["satuan"], it["dasar"]])
    w.writerow([])
    w.writerow([result["label"]])
    return buf.getvalue()
