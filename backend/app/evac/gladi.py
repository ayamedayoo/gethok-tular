"""Gladi Digital (F22) dan kalibrasinya (F25): simulasi evakuasi berbasis agen untuk PERENCANAAN.

- Graf jalan dibangun dari ekstrak OSM yang sama dengan Valhalla (pyosmium, BSD-2), dipadatkan ke simpang,
  disimpan sebagai cache di samping berkas .osm.pbf. Tidak ada permintaan jaringan saat simulasi.
- Agen Mesa (Apache-2.0) = satu KK sintetis di dalam zona aktif. Tiap agen menunggu waktu reaksi (lognormal),
  lalu berjalan ke pengungsian terdekat di luar zona. Kecepatan turun saat ruas padat.
- Keluaran: waktu 50/90/100% warga tiba, 5 ruas terpadat, pengungsian yang melebihi kapasitas.
- F25: median waktu reaksi diperbarui dari data check-in episode Absen Evakuasi (F27) bila sampel cukup.

Hasil selalu berlabel "HASIL SIMULASI — perencanaan, bukan prediksi".
"""
from __future__ import annotations

import logging
import math
import pickle
import statistics
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import mesa
import networkx as nx
import numpy as np
from geoalchemy2.shape import to_shape
from scipy.spatial import cKDTree
from shapely.geometry import Point
from shapely.ops import unary_union
from shapely.prepared import prep
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.envelope import iso
from app.core.models import Checkin, EvacEpisode, Household, Shelter, VulnerablePerson
from app.evac import geo, shelters, zones
from app.evac.context import run_key

log = logging.getLogger("evac.gladi")
LABEL = "HASIL SIMULASI — perencanaan, bukan prediksi"
GRAPH_VERSION = 1
SKIP_HIGHWAY = {"motorway", "motorway_link", "construction", "proposed", "abandoned", "raceway", "bus_guideway"}
CAR_ONLY = {"motorway", "trunk", "motorway_link", "trunk_link"}
FOOT_ONLY = {"footway", "path", "steps", "pedestrian", "cycleway", "bridleway", "track"}

SPEED = {"foot": 1.25, "car": 8.0}            # m/s saat jalan lengang
SPEED_RENTAN = {"foot": 0.8, "car": 8.0}      # KK dengan lansia/disabilitas/sakit berjalan lebih lambat
DEFAULT_REACTION_S = 300.0                    # median waktu reaksi bawaan (asumsi perencanaan, bukan data)
REACTION_SIGMA = 0.6
MIN_CALIBRATION_SAMPLES = 5
DT_S = 10
MAX_SIM_S = 6 * 3600
DETOUR = 1.35
SHELTER_RADIUS_M = 25_000                    # hanya pengungsian di sekitar zona (bukan gunung lain)


# ======================= graf jalan =======================
class GraphUnavailable(RuntimeError):
    pass


_graph: nx.Graph | None = None
_graph_lock = threading.Lock()


def set_graph(g: nx.Graph | None) -> None:
    """Untuk uji dan untuk memuat ulang setelah ekstrak OSM berganti."""
    global _graph
    _graph = g


def build_graph(pbf: Path) -> nx.Graph:
    """Ruas jalan antar-simpang dari ekstrak OSM. Atribut ruas: length_m, name, highway, coords [(lng, lat)]."""
    import osmium

    ways: list[tuple[list[int], dict]] = []
    use: dict[int, int] = {}
    fp = osmium.FileProcessor(str(pbf), osmium.osm.WAY).with_filter(osmium.filter.KeyFilter("highway"))
    for w in fp:
        hw = w.tags.get("highway", "")
        if hw in SKIP_HIGHWAY or w.tags.get("access") in ("private", "no"):
            continue
        refs = [n.ref for n in w.nodes]
        if len(refs) < 2:
            continue
        ways.append((refs, {"name": w.tags.get("name", ""), "highway": hw}))
        for i, r in enumerate(refs):
            use[r] = use.get(r, 0) + (2 if i in (0, len(refs) - 1) else 1)
    needed = set(use)
    loc: dict[int, tuple[float, float]] = {}
    for n in osmium.FileProcessor(str(pbf), osmium.osm.NODE):
        if n.id in needed and n.location.valid():
            loc[n.id] = (n.location.lon, n.location.lat)
    g = nx.Graph(version=GRAPH_VERSION, source=pbf.name)
    for refs, tags in ways:
        refs = [r for r in refs if r in loc]
        start, coords = refs[0] if refs else None, []
        for i, r in enumerate(refs):
            coords.append(loc[r])
            if i > 0 and (use[r] > 1 or i == len(refs) - 1):
                if start != r and len(coords) >= 2:
                    length = sum(geo.haversine_m(a[1], a[0], b[1], b[0]) for a, b in zip(coords, coords[1:], strict=False))
                    old = g.get_edge_data(start, r)
                    if not old or old["length_m"] > length:
                        g.add_edge(start, r, length_m=length, coords=coords, **tags)
                start, coords = r, [loc[r]]
    for n in g.nodes:
        g.nodes[n]["x"], g.nodes[n]["y"] = loc[n]
    largest = max(nx.connected_components(g), key=len) if g.number_of_nodes() else set()
    return g.subgraph(largest).copy()


def graph() -> nx.Graph:
    global _graph
    if _graph is not None:
        return _graph
    from app.core.config import get_settings
    pbf = get_settings().gladi_osm_path
    if not pbf or not Path(pbf).is_file():
        raise GraphUnavailable("Graf jalan gladi belum disiapkan (GLADI_OSM_PATH).")
    with _graph_lock:
        if _graph is not None:
            return _graph
        pbf = Path(pbf)
        cache = pbf.with_suffix(".gladi.pkl")
        if cache.is_file() and cache.stat().st_mtime >= pbf.stat().st_mtime:
            with cache.open("rb") as f:   # berkas buatan server sendiri, bukan unggahan
                g = pickle.load(f)  # noqa: S301
            if g.graph.get("version") == GRAPH_VERSION:
                _graph = g
                return g
        log.info("membangun graf gladi dari %s", pbf)
        g = build_graph(pbf)
        try:
            with cache.open("wb") as f:
                pickle.dump(g, f, protocol=pickle.HIGHEST_PROTOCOL)
        except OSError as exc:
            log.warning("cache graf gladi tidak tersimpan: %s", exc)
        _graph = g
        return g


def _project(lng: float, lat: float, lat0: float) -> tuple[float, float]:
    return (lng * 111_320 * math.cos(math.radians(lat0)), lat * 110_540)


def _subgraph(g: nx.Graph, area, mode: str) -> nx.Graph:
    minx, miny, maxx, maxy = area.bounds
    keep = [n for n, d in g.nodes(data=True) if minx <= d["x"] <= maxx and miny <= d["y"] <= maxy]
    box = g.subgraph(keep)
    banned = FOOT_ONLY if mode == "car" else CAR_ONLY
    view = nx.subgraph_view(box, filter_edge=lambda a, b: box[a][b].get("highway") not in banned)
    comps = list(nx.connected_components(view))
    return view.subgraph(max(comps, key=len)).copy() if comps else nx.Graph()


# ======================= F25 kalibrasi =======================
def calibrate(db: Session, code: str, mode: str = "foot") -> dict:
    """Median waktu reaksi dari check-in episode terakhir: (check-in − mulai episode) − perkiraan waktu tempuh."""
    run = run_key(db)
    ep = db.scalar(select(EvacEpisode).where(EvacEpisode.volcano_code == code, EvacEpisode.simulation_run == run)
                   .order_by(EvacEpisode.started_at.desc()).limit(1))
    base = {"source": "bawaan", "n": 0, "reaction_median_s": DEFAULT_REACTION_S,
            "note": "Asumsi perencanaan 5 menit; belum ada cukup data check-in untuk kalibrasi."}
    if not ep:
        return base
    rows = db.execute(select(Checkin.checked_in_at, Household.geom, Shelter.geom)
                      .join(Household, Household.id == Checkin.household_id)
                      .join(Shelter, Shelter.id == Checkin.shelter_id)
                      .where(Checkin.simulation_run == run, Checkin.checked_in_at >= ep.started_at,
                             Household.geom.is_not(None))).all()
    samples = []
    for at, hg, sg in rows:
        h, s = to_shape(hg), to_shape(sg)
        travel = geo.haversine_m(h.y, h.x, s.y, s.x) * DETOUR / SPEED[mode]
        total = (at - ep.started_at).total_seconds()
        samples.append(min(max(total - travel, 30.0), 4 * 3600.0))
    if len(samples) < MIN_CALIBRATION_SAMPLES:
        return {**base, "n": len(samples)}
    return {"source": "data_checkin", "n": len(samples), "reaction_median_s": round(statistics.median(samples), 1),
            "episode_id": str(ep.id), "episode_started_at": iso(ep.started_at),
            "note": "Median waktu reaksi dihitung dari check-in Absen Evakuasi episode terakhir."}


# ======================= model agen =======================
@dataclass
class EdgeState:
    length_m: float
    capacity: float
    load: float = 0.0
    peak: float = 0.0
    peak_ratio: float = 0.0


class KKAgent(mesa.Agent):
    """Satu KK yang bergerak bersama."""
    def __init__(self, model: GladiModel, people: int, path: list, reaction_s: float, speed: float):
        super().__init__(model)
        self.people, self.path, self.speed = people, path, speed
        self.depart_at = reaction_s
        self.i, self.pos_m, self.edge = 0, 0.0, None
        self.arrived_at: float | None = None if len(path) > 1 else reaction_s

    def _enter(self) -> None:
        self.edge = self.model.edge(self.path[self.i], self.path[self.i + 1])
        self.edge.load += self.people
        self.edge.peak = max(self.edge.peak, self.edge.load)
        self.edge.peak_ratio = max(self.edge.peak_ratio, self.edge.load / self.edge.capacity)

    def step(self) -> None:
        t = self.model.t
        if self.arrived_at is not None or t < self.depart_at:
            return
        if self.edge is None:
            self._enter()
        budget = DT_S
        while budget > 0 and self.arrived_at is None:
            factor = max(0.15, 1 - self.edge.load / self.edge.capacity)
            v = self.speed * factor
            remaining = self.edge.length_m - self.pos_m
            need = remaining / v
            if need > budget:
                self.pos_m += v * budget
                return
            budget -= need
            self.edge.load -= self.people
            self.i, self.pos_m = self.i + 1, 0.0
            if self.i >= len(self.path) - 1:
                self.arrived_at = t + DT_S - budget
                self.edge = None
                self.model.arrive(self)
                return
            self._enter()


class GladiModel(mesa.Model):
    def __init__(self, g: nx.Graph, mode: str, seed: int):
        super().__init__(seed=seed)
        self.g, self.mode, self.t = g, mode, 0.0
        self.edges: dict[tuple, EdgeState] = {}
        self.arrivals: list[tuple[float, int]] = []
        self.dest: dict[int, object] = {}

    def edge(self, a, b) -> EdgeState:
        k = (a, b) if a <= b else (b, a)
        e = self.edges.get(k)
        if e is None:
            d = self.g[a][b]
            # kapasitas kasar: pejalan 1,5 orang/m panjang ruas; mobil 1 kendaraan/7,5 m, 3 orang/kendaraan
            cap = d["length_m"] * (1.5 if self.mode == "foot" else 3 / 7.5)
            e = self.edges[k] = EdgeState(d["length_m"], max(cap, 4.0))
        return e

    def arrive(self, a: KKAgent) -> None:
        self.arrivals.append((a.arrived_at, a.people))

    def step(self) -> None:
        self.agents.shuffle_do("step")
        self.t += DT_S


def _pct_time(arrivals: list[tuple[float, int]], total: int, pct: float) -> float | None:
    need, acc = total * pct, 0
    for t, n in sorted(arrivals):
        acc += n
        if acc >= need - 1e-9:
            return round(t / 60, 1)
    return None


def run(db: Session, code: str, mode: str = "foot", reaction_median_s: float | None = None, seed: int = 7) -> dict:
    simulated = run_key(db) != ""
    active = zones.active_zones(db, simulated, code)
    if not active:
        raise ValueError("Belum ada zona aktif untuk gunung ini. Setujui zona dulu sebelum gladi.")
    union = unary_union([to_shape(z.geom) for z in active])
    zone = prep(union)
    calib = calibrate(db, code, mode)
    reaction = reaction_median_s if reaction_median_s is not None else calib["reaction_median_s"]

    slow = set(db.scalars(select(VulnerablePerson.household_id).where(VulnerablePerson.priority >= 3)).all())
    homes = []
    for h in db.scalars(select(Household).where(Household.geom.is_not(None))).all():
        p = to_shape(h.geom)
        if zone.contains(p):
            homes.append((p, h.members, h.id in slow))
    c = union.centroid
    shel = [s for s in shelters.list_shelters(db, simulated)
            if not s["in_zone"] and s["capacity"] > 0
            and geo.haversine_m(c.y, c.x, s["lat"], s["lng"]) <= SHELTER_RADIUS_M]
    if not homes:
        raise ValueError("Tidak ada KK di dalam zona aktif.")
    if not shel:
        raise ValueError("Tidak ada pengungsian di luar zona.")

    area = geo.buffer_m(unary_union([union] + [Point(s["lng"], s["lat"]) for s in shel]).envelope, 1500)
    g = _subgraph(graph(), area, mode)
    if g.number_of_nodes() < 2:
        raise GraphUnavailable("Graf jalan tidak mencakup wilayah zona. Periksa ekstrak OSM.")
    nodes = list(g.nodes)
    lat0 = union.centroid.y
    tree = cKDTree(np.array([_project(g.nodes[n]["x"], g.nodes[n]["y"], lat0) for n in nodes]))

    def snap(p) -> tuple[int, float]:
        d, i = tree.query(_project(p.x, p.y, lat0))
        return nodes[int(i)], float(d)

    shelter_node: dict = {}
    for s in shel:
        n, _ = snap(Point(s["lng"], s["lat"]))
        shelter_node.setdefault(n, []).append(s)
    dist, paths = nx.multi_source_dijkstra(g.reverse() if g.is_directed() else g, set(shelter_node),
                                           weight="length_m")

    model = GladiModel(g, mode, seed)
    rng = np.random.default_rng(seed)
    total, unreachable = 0, 0
    arrivals_by_shelter: dict[str, int] = {}
    for p, members, vulnerable in homes:
        n, access_m = snap(p)
        if n not in paths:
            unreachable += members
            continue
        path = list(reversed(paths[n]))   # dari rumah ke pengungsian
        speed = (SPEED_RENTAN if vulnerable else SPEED)[mode]
        react = float(rng.lognormal(math.log(max(reaction, 1.0)), REACTION_SIGMA)) + access_m / SPEED["foot"]
        a = KKAgent(model, members, path, react, speed)
        model.dest[a.unique_id] = shelter_node[path[-1]][0]
        total += members

    while model.t < MAX_SIM_S and len(model.arrivals) < len(model.agents):
        model.step()

    for a in model.agents:
        if a.arrived_at is not None:
            s = model.dest[a.unique_id]
            arrivals_by_shelter[s["id"]] = arrivals_by_shelter.get(s["id"], 0) + a.people
    stuck = sum(a.people for a in model.agents if a.arrived_at is None)

    busiest = sorted(model.edges.items(), key=lambda kv: kv[1].peak_ratio, reverse=True)[:5]
    segments = []
    for (a, b), e in busiest:
        d = g[a][b]
        segments.append({"name": d.get("name") or "(jalan tanpa nama)", "highway": d.get("highway"),
                         "length_m": round(e.length_m), "peak_people": int(e.peak),
                         "peak_load_pct": round(100 * e.peak_ratio),
                         "geometry": {"type": "LineString", "coordinates": [list(c) for c in d["coords"]]}})
    over = []
    for s in shel:
        add = arrivals_by_shelter.get(s["id"], 0)
        if not add:
            continue
        after = s["occupied"] + add
        over.append({"shelter_id": s["id"], "name": s["name"], "capacity": s["capacity"], "occupied_now": s["occupied"],
                     "arrivals": add, "total_after": after, "over_capacity": after > s["capacity"],
                     "excess": max(0, after - s["capacity"])})
    over.sort(key=lambda x: (not x["over_capacity"], -x["excess"], -x["arrivals"]))
    return {
        "label": LABEL, "simulated": simulated, "volcano_code": code, "mode": mode,
        "created_at": iso(datetime.now(timezone.utc)),
        "zones": [{"id": str(z.id), "label": zones.label_for(z)} for z in active],
        "households": len(homes), "people": total, "unreachable_people": unreachable, "not_arrived_people": stuck,
        "evacuation_minutes": {"p50": _pct_time(model.arrivals, total, 0.5), "p90": _pct_time(model.arrivals, total, 0.9),
                               "p100": _pct_time(model.arrivals, total, 1.0) if not stuck else None},
        "busiest_segments": segments,
        "shelters": over,
        "over_capacity": [x for x in over if x["over_capacity"]],
        "parameters": {"reaction_median_s": round(reaction, 1), "reaction_sigma": REACTION_SIGMA,
                       "speed_mps": SPEED[mode], "speed_vulnerable_mps": SPEED_RENTAN[mode], "step_s": DT_S,
                       "seed": seed, "graph_nodes": g.number_of_nodes(), "graph_edges": g.number_of_edges()},
        "calibration": calib,
        "attribution": "Jalan: © OpenStreetMap contributors (ODbL). Zona: MAGMA Indonesia, PVMBG.",
    }
