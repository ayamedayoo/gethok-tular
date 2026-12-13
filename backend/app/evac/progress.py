"""Absen Evakuasi (F27): snapshot zona, status dari check-in, laporan agregat tanpa nama."""
from __future__ import annotations

import hashlib
import json
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from types import SimpleNamespace

from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import MultiPolygon
from shapely.ops import unary_union
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from app.auth.deps import Principal
from app.core.crypto import decrypt
from app.core.envelope import iso
from app.core.models import (
    Alert,
    AlertDelivery,
    Checkin,
    EvacEpisode,
    EvacPickup,
    EvacSelfEvacuation,
    HazardZone,
    Household,
    Shelter,
    VulnerablePerson,
)
from app.evac import geo, zones
from app.evac.context import run_key

DISCLAIMER = "Angka ini dihitung Gethok Tular dari data check-in dan laporan petugas, bukan data resmi PVMBG."


def ensure_current(db: Session, code: str) -> EvacEpisode | None:
    """Kunci per gunung/run; draf tidak mengubah episode. Tidak melakukan permintaan jaringan."""
    run = run_key(db)
    lock = int.from_bytes(hashlib.sha256(f"evac:{code}:{run}".encode()).digest()[:8], "big", signed=True)
    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock})
    previous = db.scalar(select(EvacEpisode).where(
        EvacEpisode.volcano_code == code, EvacEpisode.simulation_run == run,
    ).order_by(EvacEpisode.started_at.desc(), EvacEpisode.id.desc()).limit(1))
    active = zones.active_zones(db, bool(run), code)
    union = geo.as_multi(unary_union([to_shape(z.geom) for z in active])) if active else MultiPolygon()
    fingerprint = hashlib.sha256(json.dumps([
        (str(z.id), z.status, to_shape(z.geom).normalize().wkb_hex, z.source_sentence, z.official_props)
        for z in sorted(active, key=lambda z: str(z.id))
    ], sort_keys=True).encode()).hexdigest()
    if previous and previous.fingerprint == fingerprint:
        return previous
    if not previous and not active:
        return None
    official = next((z for z in active if z.kind == "official_rek"), None)
    sources = [z for z in active if z.source_sentence or (z.official_props or {}).get("REKOM")]
    source = max(sources, key=lambda z: z.approved_at or z.created_at) if sources else None
    issued = (source.meta or {}).get("source_issued_at") if source else None
    radius = max((float(z.radius_km) for z in active if z.radius_km is not None), default=None)
    label = f"{radius:g} km" if radius else "Zona aktif" if active else "Tidak ada zona aktif"
    if any(z.kind == "manual" for z in active):
        label = "Zona kerja manual"
    elif any(z.kind == "sector" for z in active):
        label = f"Zona sektor {radius:g} km" if radius else "Zona kerja sektor"
    rec = (source.source_sentence or (source.official_props or {}).get("REKOM") or "") if source else ""
    episode = EvacEpisode(
        volcano_code=code, previous_id=previous.id if previous else None, simulation_run=run,
        fingerprint=fingerprint, geom=from_shape(union, srid=4326), label=label,
        recommendation_text=rec,
        source_issued_at=datetime.fromisoformat(issued.replace("Z", "+00:00")) if issued else None,
        started_at=datetime.now(timezone.utc),
        meta={"zone_ids": [str(z.id) for z in active], "zone_labels": [zones.label_for(z) for z in active],
              "source_alert_ids": [str(z.source_alert_id) for z in active if z.source_alert_id],
              "volcano_name": (official.official_props or {}).get("NAMOBJ", code) if official else code},
    )
    db.add(episode)
    db.flush()
    return episode


def sync_all(db: Session) -> None:
    codes = set(db.scalars(select(HazardZone.volcano_code).where(HazardZone.volcano_code.is_not(None))).all())
    for code in sorted(codes):
        ensure_current(db, code)
    db.commit()


def preview_impact(db: Session, zone: HazardZone, user: Principal) -> dict:
    """Hitung calon dampak tanpa mengubah zona, episode, atau status keluarga."""
    current = zones.active_union(db, bool(run_key(db)), zone.volcano_code) or MultiPolygon()
    candidate = unary_union([current, to_shape(zone.geom)])
    households = [h for h in db.scalars(select(Household).where(
        Household.geom.is_not(None), func.ST_Covers(func.ST_GeomFromText(candidate.wkt, 4326), Household.geom),
    )).all() if user.can_access_region(h.region_id)]
    added = [h for h in households if not current.covers(to_shape(h.geom))]
    ids = [h.id for h in added]
    vulnerable = db.scalar(select(func.count()).select_from(VulnerablePerson).where(
        VulnerablePerson.household_id.in_(ids)))
    shelters = [{"id": str(s.id), "name": s.name} for s in db.scalars(select(Shelter)).all()
                if user.can_access_region(s.region_id) and candidate.covers(to_shape(s.geom))
                and not current.covers(to_shape(s.geom))]
    return {"new_dusun": len({(h.region_id, h.desa, h.dusun) for h in added}), "new_households": len(added),
            "new_people": sum(h.members for h in added), "new_vulnerable": vulnerable, "shelters": shelters}


def _records(db: Session, episode: EvacEpisode, user: Principal) -> list[dict]:
    q = select(Household).join(EvacEpisode, EvacEpisode.id == episode.id).where(
        Household.geom.is_not(None), func.ST_Covers(EvacEpisode.geom, Household.geom),
    )
    households = [h for h in db.scalars(q).all() if user.can_access_region(h.region_id)]
    ids = [h.id for h in households]
    checks = db.scalars(select(Checkin).where(
        Checkin.household_id.in_(ids), Checkin.simulation_run == episode.simulation_run,
    ).order_by(Checkin.checked_in_at)).all()
    marks = {m.household_id: m for m in db.scalars(select(EvacSelfEvacuation).where(
        EvacSelfEvacuation.household_id.in_(ids), EvacSelfEvacuation.simulation_run == episode.simulation_run,
    )).all()}
    pickups = {p.person_id: p.at for p in db.scalars(select(EvacPickup).where(
        EvacPickup.simulation_run == episode.simulation_run,
    )).all()}
    people = defaultdict(list)
    for p in db.scalars(select(VulnerablePerson).where(VulnerablePerson.household_id.in_(ids))).all():
        people[p.household_id].append(p)
    shelters = {s.id: s for s in db.scalars(select(Shelter)).all()}
    union = to_shape(episode.geom)
    prev = db.get(EvacEpisode, episode.previous_id) if episode.previous_id else None
    prev_geom = to_shape(prev.geom) if prev else MultiPolygon()
    by_home = defaultdict(list)
    for c in checks:
        by_home[c.household_id].append(c)
    out = []
    for h in households:
        history = by_home[h.id]
        active = next((c for c in reversed(history) if c.checked_out_at is None), None)
        s = shelters.get(active.shelter_id) if active else None
        inside = bool(s and union.covers(to_shape(s.geom)))
        mark = marks.get(h.id)
        if not mark and not episode.simulation_run and h.self_evacuated_at:
            mark = SimpleNamespace(at=h.self_evacuated_at)
        status = "perlu_pindah" if inside else "aman" if active else "mandiri" if mark else "belum"
        out.append({"home": h, "history": history, "active": active, "inside": inside, "mark": mark,
                    "status": status, "new": not prev_geom.covers(to_shape(h.geom)) if prev else False,
                    "vulnerable": people[h.id], "pickups": pickups, "shelters": shelters})
    return out


def _safe_at(row: dict, at: datetime, union) -> bool:
    active = next((c for c in reversed(row["history"]) if c.checked_in_at <= at
                   and (c.checked_out_at is None or c.checked_out_at > at)), None)
    if active:
        shelter = row["shelters"].get(active.shelter_id)
        return bool(shelter and not union.covers(to_shape(shelter.geom)))
    return bool(row["mark"] and row["mark"].at <= at)


def snapshot(db: Session, episode: EvacEpisode, user: Principal) -> dict:
    rows = _records(db, episode, user)
    union = to_shape(episode.geom)
    groups = defaultdict(list)
    for row in rows:
        h = row["home"]
        groups[(h.region_id, h.desa or "", h.dusun or "Belum tercatat")].append(row)
    times = {episode.started_at}
    for row in rows:
        for c in row["history"]:
            times.update(t for t in (c.checked_in_at, c.checked_out_at) if t and t >= episode.started_at)
        if row["mark"] and row["mark"].at >= episode.started_at:
            times.add(row["mark"].at)
    timeline = []
    for at in sorted(times):
        safe = sum(_safe_at(row, at, union) for row in rows)
        percent = (100 if safe == len(rows) else min(99.9, round(100 * safe / len(rows), 1))) if rows else 0
        timeline.append({"at": iso(at), "percent": percent})
    dusun = []
    for (region, desa, name), group in sorted(groups.items()):
        points = [to_shape(r["home"].geom) for r in group]
        done = next((t for t in sorted(times) if all(_safe_at(r, t, union) for r in group)), None) \
            if all(r["status"] in ("aman", "mandiri") for r in group) else None
        dusun.append({
            "region_id": region, "name": name, "desa": desa, "households": len(group),
            "people": sum(r["home"].members for r in group),
            "safe": sum(r["status"] == "aman" for r in group),
            "self_evacuated": sum(r["status"] == "mandiri" for r in group),
            "must_move": sum(r["status"] == "perlu_pindah" for r in group),
            "vulnerable_waiting": sum(p.id not in r["pickups"] and (bool(episode.simulation_run) or not p.picked_up_at)
                                      for r in group if r["status"] in ("belum", "perlu_pindah")
                                      for p in r["vulnerable"]),
            "is_new": any(r["new"] for r in group),
            "lat": round(sum(p.y for p in points) / len(points), 3),
            "lng": round(sum(p.x for p in points) / len(points), 3), "done_at": iso(done),
        })
    previous = db.get(EvacEpisode, episode.previous_id) if episode.previous_id else None
    shelters_in_zone = []
    for s in db.scalars(select(Shelter)).all():
        if not user.can_access_region(s.region_id) or not union.covers(to_shape(s.geom)):
            continue
        checks = db.scalars(select(Checkin).where(
            Checkin.shelter_id == s.id, Checkin.simulation_run == episode.simulation_run,
        )).all()
        active = [c for c in checks if c.checked_out_at is None]
        emptied = max((c.checked_out_at for c in checks if c.checked_out_at), default=None) if not active else None
        shelters_in_zone.append({"id": str(s.id), "name": s.name, "occupants": sum(c.people for c in active),
                                 "emptied_at": iso(emptied)})
    return {
        "episode": {"id": str(episode.id), "volcano_code": episode.volcano_code,
                    "volcano_name": episode.meta.get("volcano_name", episode.volcano_code),
                    "previous_zone_label": previous.label if previous else episode.label,
                    "zone_label": episode.label, "source_issued_at": iso(episode.source_issued_at),
                    "started_at": iso(episode.started_at), "recommendation_text": episode.recommendation_text,
                    "simulated": bool(episode.simulation_run)},
        "zones": {"previous": geo.geojson(to_shape(previous.geom)) if previous else geo.geojson(union),
                  "current": geo.geojson(union)},
        "totals": {"dusun": len(dusun), "households": len(rows), "people": sum(r["home"].members for r in rows),
                   "safe_households": sum(r["status"] in ("aman", "mandiri") for r in rows),
                   "new_households": sum(r["new"] for r in rows),
                   "vulnerable": sum(len(r["vulnerable"]) for r in rows),
                   "vulnerable_picked": sum(p.id in r["pickups"] or (not episode.simulation_run and bool(p.picked_up_at))
                                            for r in rows for p in r["vulnerable"])},
        "dusun": dusun, "shelters_in_zone": shelters_in_zone, "timeline": timeline, "disclaimer": DISCLAIMER,
        "last_pickup_at": iso(max((r["pickups"].get(p.id) or p.picked_up_at for r in rows for p in r["vulnerable"]
                                   if r["pickups"].get(p.id) or (not episode.simulation_run and p.picked_up_at)),
                                  default=None)),
    }


def households(db: Session, episode: EvacEpisode, user: Principal, dusun: str | None, status: str | None) -> list[dict]:
    out = []
    for r in _records(db, episode, user):
        h = r["home"]
        if (dusun and h.dusun != dusun) or (status and r["status"] != status):
            continue
        out.append({"id": str(h.id), "code": h.qr_code, "head_name": decrypt(h.head_name_enc),
                    "dusun": h.dusun, "desa": h.desa, "members": h.members, "status": r["status"], "is_new": r["new"],
                    "vulnerable": [{"id": str(p.id), "category": p.category, "priority": p.priority,
                                    "picked_up_at": iso(r["pickups"].get(p.id) or
                                                        (p.picked_up_at if not episode.simulation_run else None))}
                                   for p in sorted(r["vulnerable"], key=lambda p: -p.priority)]})
    return sorted(out, key=lambda r: (-max((p["priority"] for p in r["vulnerable"]), default=0), r["code"]))


def report(db: Session, episode: EvacEpisode, user: Principal) -> str:
    data = snapshot(db, episode, user)
    lines = ["# Laporan Pelaksanaan Rekomendasi", "SIMULASI — BUKAN DATA RESMI" if episode.simulation_run else "",
             "Sumber: MAGMA Indonesia, PVMBG", "Gethok Tular bukan kanal peringatan resmi PVMBG.",
             f"Waktu terbit sumber: {iso(episode.source_issued_at) or 'tidak tersedia'}",
             episode.recommendation_text, f"Zona: {episode.label}", *episode.meta.get("zone_labels", []), DISCLAIMER,
             f"Mulai: {iso(episode.started_at)}",
             f"KK aman: {data['totals']['safe_households']}/{data['totals']['households']}"]
    for percent in (50, 90, 100):
        at = next((t["at"] for t in data["timeline"] if t["percent"] >= percent), None)
        lines.append(f"Capai {percent}%: {at or 'belum tercapai'}")
    for d in data["dusun"]:
        lines.append(f"- {d['desa']} / {d['name']}: {d['safe'] + d['self_evacuated']}/{d['households']} KK aman; "
                     f"{d['people']} jiwa; selesai: {d['done_at'] or 'belum'}.")
    lines.append(f"Warga rentan dijemput: {data['totals']['vulnerable_picked']}/{data['totals']['vulnerable']}")
    lines.append(f"Jemput terakhir: {data['last_pickup_at'] or 'belum ada'}")
    for s in data["shelters_in_zone"]:
        lines.append(f"- {s['name']}: {s['occupants']} masih di zona; kosong: {s['emptied_at'] or 'belum'}.")
    lines.append(f"Sisa KK belum aman: {data['totals']['households'] - data['totals']['safe_households']}")
    for a in db.scalars(select(Alert).where(
        Alert.volcano_code == episode.volcano_code, Alert.simulated.is_(bool(episode.simulation_run)),
        or_(Alert.detected_at >= episode.started_at,
            Alert.id.in_([uuid.UUID(value) for value in episode.meta.get("source_alert_ids", [])])),
    ).order_by(Alert.detected_at)).all():
        # Hanya peristiwa yang mempunyai target di cakupan operator.
        from app.core.models import AlertTarget
        targets = db.scalars(select(AlertTarget.region_id).where(AlertTarget.alert_id == a.id)).all()
        if not any(user.can_access_region(t) for t in targets):
            continue
        lines.append(f"Kabar: {iso(a.detected_at)}")
        for delivery in db.scalars(select(AlertDelivery).where(AlertDelivery.alert_id == a.id)).all():
            if any(t in delivery.target for t in targets if user.can_access_region(t)):
                lines.append(f"- {delivery.channel}: {delivery.status}; {iso(delivery.sent_at)}; "
                             f"ACK: {iso(delivery.ack_at)}")
    return "\n\n".join(line for line in lines if line) + "\n"
