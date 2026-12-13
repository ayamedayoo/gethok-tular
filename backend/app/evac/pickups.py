"""Jemput prioritas kelompok rentan (PRD F09): CVRP dengan Google OR-Tools (Apache-2.0).

- Titik jemput = rumah KK yang punya warga rentan belum dijemput, belum check-in, dan belum mengungsi mandiri.
  Bawaan: hanya rumah di dalam zona aktif.
- Kendaraan: posisi awal masing-masing, kapasitas kursi, dan kemampuan kursi roda. Semua berakhir di
  pengungsian tujuan (terdekat, di luar zona, sisa kapasitas cukup).
- Prioritas: penalti keterlambatan sebanding kuadrat prioritas (3 = lansia > 80/disabilitas berat), sehingga
  prioritas tinggi dijemput lebih awal.
- Matriks waktu dari Valhalla (hanya menghindari jalan putus: tim jemput memang masuk zona atas keputusan
  petugas). Cadangan: jarak garis lurus x 1,35 pada 25 km/jam, ditandai "estimasi".
- Hasil adalah USULAN urutan; keputusan tetap pada petugas.
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from geoalchemy2.shape import to_shape
from shapely.geometry import Point
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.crypto import decrypt
from app.core.envelope import iso
from app.core.models import (
    Checkin,
    EvacPickup,
    EvacSelfEvacuation,
    Household,
    PickupPlan,
    Shelter,
    Vehicle,
    VulnerablePerson,
)
from app.evac import geo, routing, shelters, zones
from app.evac.context import run_key

SERVICE_S = 120            # waktu naik per titik jemput
NOTE = "Usulan urutan jemput. Keputusan tetap pada petugas di lapangan."


@dataclass
class Stop:
    household: Household
    lat: float
    lng: float
    persons: list[VulnerablePerson] = field(default_factory=list)

    @property
    def demand(self) -> int:
        return len(self.persons)

    @property
    def priority(self) -> int:
        return max(p.priority for p in self.persons)

    @property
    def wheelchair(self) -> bool:
        return any(p.needs_wheelchair for p in self.persons)


def pending_persons(db: Session, can_access, in_zone_only: bool, simulated: bool) -> list[Stop]:
    run = run_key(db)
    union = zones.active_union(db, simulated)
    safe_hh, must_move = set(), {}
    for checkin, shelter in db.execute(select(Checkin, Shelter).join(Shelter, Shelter.id == Checkin.shelter_id).where(
        Checkin.checked_out_at.is_(None), Checkin.household_id.is_not(None), Checkin.simulation_run == run,
    )).all():
        point = to_shape(shelter.geom)
        if union is not None and union.covers(point):
            must_move[checkin.household_id] = point
        else:
            safe_hh.add(checkin.household_id)
    done = select(EvacPickup.person_id).where(EvacPickup.simulation_run == run)
    independent = select(EvacSelfEvacuation.household_id).where(EvacSelfEvacuation.simulation_run == run)
    rows = db.execute(select(VulnerablePerson, Household).join(Household, Household.id == VulnerablePerson.household_id)
                      .where(VulnerablePerson.id.not_in(done), Household.id.not_in(independent),
                             Household.id.not_in(safe_hh))).all()
    stops: dict[uuid.UUID, Stop] = {}
    for vp, h in rows:
        if not run and (vp.picked_up_at or h.self_evacuated_at):
            continue
        if not can_access(h.region_id) or (h.geom is None and h.id not in must_move):
            continue
        p = must_move[h.id] if h.id in must_move else to_shape(h.geom)
        if in_zone_only and (union is None or not union.covers(Point(p.x, p.y))):
            continue
        st = stops.get(h.id) or Stop(h, p.y, p.x)
        st.persons.append(vp)
        stops[h.id] = st
    return sorted(stops.values(), key=lambda s: (-s.priority, s.household.qr_code))


def person_dict(p: VulnerablePerson, with_name: bool = True) -> dict:
    return {"id": str(p.id), "name": decrypt(p.name_enc) if with_name else None, "category": p.category,
            "priority": p.priority, "needs_wheelchair": p.needs_wheelchair, "picked_up_at": iso(p.picked_up_at)}


def vulnerable_list(db: Session, can_access, simulated: bool, in_zone_only: bool = False) -> list[dict]:
    out = []
    for s in pending_persons(db, can_access, in_zone_only, simulated):
        for p in s.persons:
            d = person_dict(p)
            d.update({"household_id": str(s.household.id), "household_code": s.household.qr_code,
                      "dusun": s.household.dusun, "desa": s.household.desa, "lat": round(s.lat, 6),
                      "lng": round(s.lng, 6)})
            out.append(d)
    return sorted(out, key=lambda d: -d["priority"])


def _destination(db: Session, stops: list[Stop], need: int, simulated: bool) -> dict | None:
    rows = shelters.list_shelters(db, simulated)
    cands = [s for s in rows if not s["in_zone"] and s["remaining"] >= need and not s["is_assembly_point"]]
    if not cands:
        cands = [s for s in rows if not s["in_zone"] and s["remaining"] > 0]
    if not cands:
        return None
    cy = sum(s.lat for s in stops) / len(stops)
    cx = sum(s.lng for s in stops) / len(stops)
    return min(cands, key=lambda s: geo.haversine_m(cy, cx, s["lat"], s["lng"]))


def solve(matrix: list[list[float]], starts: list[int], end: int, demands: list[int], capacities: list[int],
          priorities: list[int], allowed: dict[int, list[int]], seconds: int) -> tuple[list[list[int]], list[int]]:
    """CVRP murni (tanpa DB) supaya mudah diuji. Kembalikan (urutan node per kendaraan, node tak terlayani)."""
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2

    n, v = len(matrix), len(starts)
    mgr = pywrapcp.RoutingIndexManager(n, v, starts, [end] * v)
    model = pywrapcp.RoutingModel(mgr)
    tm = [[int(round(c)) for c in row] for row in matrix]

    def transit(i, j):
        a, b = mgr.IndexToNode(i), mgr.IndexToNode(j)
        return tm[a][b] + (SERVICE_S if demands[a] > 0 else 0)

    cb = model.RegisterTransitCallback(transit)
    model.SetArcCostEvaluatorOfAllVehicles(cb)
    model.AddDimension(cb, 0, 10 ** 7, True, "time")
    tdim = model.GetDimensionOrDie("time")
    dcb = model.RegisterUnaryTransitCallback(lambda i: demands[mgr.IndexToNode(i)])
    model.AddDimensionWithVehicleCapacity(dcb, 0, capacities, True, "seats")
    for node in range(n):
        if demands[node] <= 0:
            continue
        idx = mgr.NodeToIndex(node)
        tdim.SetCumulVarSoftUpperBound(idx, 0, priorities[node] ** 2)
        model.AddDisjunction([idx], 10 ** 9 * priorities[node])     # boleh ditunda bila kursi kurang
        if node in allowed:
            model.VehicleVar(idx).SetValues([-1, *allowed[node]])
    p = pywrapcp.DefaultRoutingSearchParameters()
    p.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    p.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    p.time_limit.seconds = max(1, seconds)
    sol = model.SolveWithParameters(p)
    if sol is None:
        return [[] for _ in range(v)], [i for i in range(n) if demands[i] > 0]
    routes, served = [], set()
    for k in range(v):
        idx = model.Start(k)
        seq = []
        while not model.IsEnd(idx):
            node = mgr.IndexToNode(idx)
            if demands[node] > 0:
                seq.append(node)
                served.add(node)
            idx = sol.Value(model.NextVar(idx))
        routes.append(seq)
    return routes, [i for i in range(n) if demands[i] > 0 and i not in served]


def plan(db: Session, can_access, user_id: uuid.UUID | None, simulated: bool, in_zone_only: bool = True,
         seconds: int = 5, with_geometry: bool = True) -> dict:
    t0 = time.perf_counter()
    stops = pending_persons(db, can_access, in_zone_only, simulated)
    vehicles = [v for v in db.scalars(select(Vehicle).where(Vehicle.status == "siap")).all()
                if v.geom is not None and (v.region_id is None or can_access(v.region_id))]
    base = {"note": NOTE, "simulated": simulated, "created_at": iso(datetime.now(timezone.utc))}
    if not stops:
        return {**base, "vehicles": [], "unassigned": [], "solver_ms": 0,
                "message": "Tidak ada warga rentan yang menunggu jemput."}
    if not vehicles:
        return {**base, "vehicles": [], "unassigned": [], "solver_ms": 0, "message": "Tidak ada kendaraan siap."}
    dest = _destination(db, stops, sum(s.demand for s in stops), simulated)
    if dest is None:
        return {**base, "vehicles": [], "unassigned": [], "solver_ms": 0,
                "message": "Tidak ada pengungsian di luar zona dengan sisa kapasitas."}
    vpts = [(to_shape(v.geom).y, to_shape(v.geom).x) for v in vehicles]
    points = vpts + [(dest["lat"], dest["lng"])] + [(s.lat, s.lng) for s in stops]
    V, END = len(vehicles), len(vehicles)
    off = V + 1
    blocks = _approved_blocks(db)
    matrix, source = routing.travel_matrix(points, "car", blocks)
    demands = [0] * off + [s.demand for s in stops]
    prios = [0] * off + [s.priority for s in stops]
    wc_ids = [k for k, v in enumerate(vehicles) if v.wheelchair]
    allowed = {off + i: wc_ids for i, s in enumerate(stops) if s.wheelchair and wc_ids}
    routes_, dropped = solve(matrix, list(range(V)), END, demands, [v.seats for v in vehicles], prios, allowed, seconds)
    out_v = []
    for k, seq in enumerate(routes_):
        v = vehicles[k]
        t, prev, items = 0.0, k, []
        for order, node in enumerate(seq, 1):
            t += matrix[prev][node]
            s = stops[node - off]
            items.append({"order": order, "household_id": str(s.household.id), "household_code": s.household.qr_code,
                          "dusun": s.household.dusun, "lat": round(s.lat, 6), "lng": round(s.lng, 6),
                          "eta_s": round(t), "priority": s.priority,
                          "persons": [person_dict(p) for p in s.persons]})
            t += SERVICE_S
            prev = node
        total = t + (matrix[prev][END] if seq else 0)
        geom = None
        if seq and with_geometry:
            geom = _geometry([vpts[k], *[(stops[n - off].lat, stops[n - off].lng) for n in seq],
                              (dest["lat"], dest["lng"])], blocks)
        out_v.append({"vehicle_id": str(v.id), "name": v.name, "seats": v.seats, "wheelchair": v.wheelchair,
                      "load": sum(i["persons"].__len__() for i in items), "stops": items,
                      "duration_s": round(total), "geometry": geom})
    unassigned = [{"household_code": stops[n - off].household.qr_code, "dusun": stops[n - off].household.dusun,
                   "persons": [person_dict(p) for p in stops[n - off].persons],
                   "reason": "kursi kendaraan tidak cukup; perlu putaran kedua"} for n in dropped]
    ms = round((time.perf_counter() - t0) * 1000)
    result = {**base, "destination": {"shelter_id": dest["id"], "name": dest["name"]}, "vehicles": out_v,
              "unassigned": unassigned, "solver_ms": ms, "matrix_source": source}
    pp = PickupPlan(created_by=user_id, solver_ms=ms,
                    plan={**result, "vehicles": [{**x, "stops": [{**s, "persons": [{"id": p["id"]} for p in s["persons"]]}
                                                                  for s in x["stops"]]} for x in out_v],
                          "unassigned": [{"household_code": u["household_code"]} for u in unassigned]})
    db.add(pp)
    db.commit()
    result["plan_id"] = str(pp.id)
    return result


def _geometry(pts: list[tuple[float, float]], blocks) -> dict:
    try:
        leg = routing.engine().route(pts, "car", routing._rings(blocks))
        coords = leg.coords
        src = "valhalla"
    except (routing.RoutingUnavailable, routing.NoRoute):
        coords = [(lng, lat) for lat, lng in pts]
        src = "garis_lurus"
    return {"type": "LineString", "coordinates": [[round(x, 6), round(y, 6)] for x, y in coords], "source": src}


def _approved_blocks(db: Session):
    from app.evac.roadblocks import approved_union
    return approved_union(db, simulation_run=run_key(db))


def mark_done(db: Session, person_id: uuid.UUID, can_access) -> VulnerablePerson | None:
    p = db.get(VulnerablePerson, person_id)
    if not p:
        return None
    h = db.get(Household, p.household_id)
    if h and not can_access(h.region_id):
        raise PermissionError("di luar cakupan wilayah")
    run = run_key(db)
    if not db.get(EvacPickup, (p.id, run)):
        db.add(EvacPickup(person_id=p.id, simulation_run=run))
        if not run:
            p.picked_up_at = datetime.now(timezone.utc)
        db.commit()
    return p
