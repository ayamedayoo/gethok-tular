"""Rute evakuasi dinamis (PRD F07) dengan Valhalla self-host (MIT) di atas data OpenStreetMap.

- Zona aktif (resmi `ga_rek` + zona kerja disetujui) dan jalan putus yang disetujui (buffer 50 m) dikirim
  sebagai `exclude_polygons`.
- Kalau titik asal berada di dalam zona: rute dibagi dua. Leg 1 keluar dari zona ke titik batas terdekat
  (zona yang memuat asal tidak dikecualikan pada leg ini), leg 2 menuju tujuan dengan semua zona dikecualikan.
- Output selalu berlabel "Usulan rute. Ikuti arahan petugas di lapangan."
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.geometry.base import BaseGeometry

from app.core.config import get_settings
from app.evac import geo

log = logging.getLogger("evac.routing")

NOTE = "Usulan rute. Ikuti arahan petugas di lapangan."
COSTING = {"foot": "pedestrian", "motor": "motorcycle", "car": "auto"}
# kecepatan cadangan (km/jam) bila Valhalla belum aktif; hanya untuk matriks jemput, ditandai "estimasi"
FALLBACK_KMH = {"foot": 4.5, "motor": 30.0, "car": 25.0}
DETOUR = 1.35


class RoutingUnavailable(RuntimeError):
    """Mesin rute (Valhalla) tidak bisa dihubungi."""


class NoRoute(RuntimeError):
    """Valhalla tidak menemukan rute yang menghindari semua zona/jalan putus."""


@dataclass
class Leg:
    coords: list[tuple[float, float]]      # (lng, lat)
    distance_m: float
    duration_s: float
    instructions: list[dict]


def decode_polyline6(s: str) -> list[tuple[float, float]]:
    """Polyline presisi 6 (format bawaan Valhalla) -> [(lng, lat)]."""
    coords, idx, lat, lng = [], 0, 0, 0
    while idx < len(s):
        for which in (0, 1):
            shift = result = 0
            while True:
                b = ord(s[idx]) - 63
                idx += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            d = ~(result >> 1) if result & 1 else result >> 1
            if which == 0:
                lat += d
            else:
                lng += d
        coords.append((lng / 1e6, lat / 1e6))
    return coords


def _rings(g: BaseGeometry | None, tolerance: float = 0.0004) -> list[list[list[float]]]:
    """Cincin luar poligon (disederhanakan) untuk exclude_polygons Valhalla."""
    if g is None or g.is_empty:
        return []
    polys = list(g.geoms) if isinstance(g, MultiPolygon) else [g] if isinstance(g, Polygon) else \
        [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon)]
    out = []
    for p in polys:
        s = p.simplify(tolerance, preserve_topology=True)
        ring = [[round(x, 6), round(y, 6)] for x, y in s.exterior.coords]
        if len(ring) >= 4:
            out.append(ring)
    return out


# Valhalla 3.9 belum punya narasi bahasa Indonesia. Instruksi disusun dari jenis manuver + nama jalan.
_MANEUVER_ID = {
    1: "Mulai ke arah {arah}", 2: "Mulai ke arah {arah}", 3: "Mulai ke arah {arah}",
    4: "Tiba di tujuan", 5: "Tiba di tujuan (di kanan)", 6: "Tiba di tujuan (di kiri)",
    7: "Lurus", 8: "Lurus", 9: "Agak ke kanan", 10: "Belok kanan", 11: "Belok tajam ke kanan",
    12: "Putar balik", 13: "Putar balik", 14: "Belok tajam ke kiri", 15: "Belok kiri", 16: "Agak ke kiri",
    17: "Lurus masuk jalan besar", 18: "Ambil jalur kanan masuk jalan besar", 19: "Ambil jalur kiri masuk jalan besar",
    20: "Keluar ke kanan", 21: "Keluar ke kiri", 22: "Tetap lurus", 23: "Tetap di kanan", 24: "Tetap di kiri",
    25: "Bergabung", 26: "Masuk bundaran", 27: "Keluar bundaran", 37: "Bergabung ke kanan", 38: "Bergabung ke kiri",
}
_ARAH = {"N": "utara", "NE": "timur laut", "E": "timur", "SE": "tenggara", "S": "selatan", "SW": "barat daya",
         "W": "barat", "NW": "barat laut"}


def _arah(bearing: float | None) -> str:
    if bearing is None:
        return "jalan"
    keys = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return _ARAH[keys[int(((bearing % 360) + 22.5) // 45) % 8]]


def instruction_id(m: dict) -> str:
    """Instruksi bahasa Indonesia dari satu manuver Valhalla; jatuh ke teks asli bila jenisnya tidak dikenal."""
    base = _MANEUVER_ID.get(m.get("type"))
    if not base:
        return m.get("instruction", "")
    base = base.format(arah=_arah(m.get("bearing_after")))
    streets = m.get("street_names") or []
    if streets and m.get("type") not in (4, 5, 6):
        base += f" ke {streets[0]}"
    return base + "."


class Valhalla:
    def __init__(self, base_url: str | None = None, http: httpx.Client | None = None):
        st = get_settings()
        self.base = (base_url or st.valhalla_url).rstrip("/")
        self.http = http or httpx.Client(timeout=st.valhalla_timeout_s)
        self.language = st.valhalla_language

    def _post(self, path: str, body: dict) -> dict:
        try:
            r = self.http.post(self.base + path, json=body)
        except httpx.HTTPError as exc:
            raise RoutingUnavailable(f"Valhalla tidak bisa dihubungi: {exc}") from exc
        if r.status_code == 400:
            msg = ""
            try:
                msg = r.json().get("error", "")
            except ValueError:
                pass
            raise NoRoute(msg or "rute tidak ditemukan")
        if r.status_code >= 500 or r.status_code >= 300:
            raise RoutingUnavailable(f"Valhalla HTTP {r.status_code}")
        return r.json()

    def route(self, points: list[tuple[float, float]], mode: str, exclude: list[list[list[float]]]) -> Leg:
        """points = [(lat, lng), ...] minimal dua titik."""
        body = {"locations": [{"lat": la, "lon": lo} for la, lo in points], "costing": COSTING[mode],
                "exclude_polygons": exclude,
                "directions_options": {"units": "kilometers", "language": self.language}}
        d = self._post("/route", body)
        trip = d["trip"]
        coords: list[tuple[float, float]] = []
        instr: list[dict] = []
        for leg in trip["legs"]:
            pts = decode_polyline6(leg["shape"])
            coords.extend(pts if not coords else pts[1:])
            for m in leg.get("maneuvers", []):
                instr.append({"text": instruction_id(m), "distance_m": round(m.get("length", 0) * 1000)})
        s = trip["summary"]
        return Leg(coords, s["length"] * 1000.0, float(s["time"]), instr)

    def matrix(self, points: list[tuple[float, float]], mode: str,
               exclude: list[list[list[float]]]) -> list[list[float | None]]:
        locs = [{"lat": la, "lon": lo} for la, lo in points]
        d = self._post("/sources_to_targets", {"sources": locs, "targets": locs, "costing": COSTING[mode],
                                               "exclude_polygons": exclude})
        rows = d["sources_to_targets"]
        n = len(points)
        out: list[list[float | None]] = [[None] * n for _ in range(n)]
        if rows and isinstance(rows[0], list):
            for i, row in enumerate(rows):
                for j, cell in enumerate(row):
                    out[i][j] = cell.get("time") if isinstance(cell, dict) else None
        else:  # format ringkas (verbose=false): {"durations": [[...]]}
            for i, row in enumerate(rows.get("durations", [])):
                for j, t in enumerate(row):
                    out[i][j] = t
        return out


_engine: Valhalla | None = None


def engine() -> Valhalla:
    global _engine
    if _engine is None:
        _engine = Valhalla()
    return _engine


def set_engine(e: Valhalla | None) -> None:
    global _engine
    _engine = e


def estimate_matrix(points: list[tuple[float, float]], mode: str) -> list[list[float]]:
    v = FALLBACK_KMH[mode] / 3.6
    return [[0.0 if i == j else geo.haversine_m(a[0], a[1], b[0], b[1]) * DETOUR / v
             for j, b in enumerate(points)] for i, a in enumerate(points)]


def travel_matrix(points: list[tuple[float, float]], mode: str,
                  avoid: BaseGeometry | None) -> tuple[list[list[float]], str]:
    """Matriks waktu tempuh (detik). Cadangan: jarak garis lurus x 1,35 bila Valhalla tidak aktif."""
    try:
        m = engine().matrix(points, mode, _rings(avoid))
        big = 10 ** 7
        return [[(c if c is not None else big) for c in row] for row in m], "valhalla"
    except (RoutingUnavailable, NoRoute) as exc:
        log.warning("matriks Valhalla gagal (%s); pakai estimasi garis lurus", exc)
        return estimate_matrix(points, mode), "estimasi_garis_lurus"


def plan_route(origin: tuple[float, float], dest: tuple[float, float], mode: str,
               zones: BaseGeometry | None, blocks: BaseGeometry | None) -> dict:
    """Rute satu tujuan. origin/dest = (lat, lng)."""
    o = Point(origin[1], origin[0])
    parts = [p for p in ([zones] if zones is not None else []) if not p.is_empty]
    containing: BaseGeometry | None = None
    if zones is not None and zones.contains(o):
        polys = list(zones.geoms) if hasattr(zones, "geoms") else [zones]
        containing = next((p for p in polys if p.contains(o)), zones)
    all_ex = _rings(zones) + _rings(blocks)
    legs: list[Leg] = []
    exit_pt = None
    if containing is not None:
        exit_pt = geo.exit_point(containing, origin[0], origin[1])
        others = zones.difference(containing) if zones is not None else None
        ex1 = _rings(others) + _rings(blocks)
        legs.append(engine().route([origin, exit_pt], mode, ex1))
        legs.append(engine().route([exit_pt, dest], mode, all_ex))
    else:
        legs.append(engine().route([origin, dest], mode, all_ex))
    coords: list[tuple[float, float]] = []
    instr: list[dict] = []
    for i, lg in enumerate(legs):
        coords.extend(lg.coords if not coords else lg.coords[1:])
        if i == 1:
            instr.append({"text": "Anda sudah keluar dari zona. Lanjutkan ke tujuan.", "distance_m": 0})
        instr.extend(lg.instructions)
    if containing is not None:
        instr.insert(0, {"text": "Anda berada di dalam zona. Segera keluar menjauhi zona lewat rute ini.",
                         "distance_m": 0})
    line = LineString(coords) if len(coords) >= 2 else None
    reenter = False
    if line is not None and parts:
        tail = LineString(legs[-1].coords) if len(legs[-1].coords) >= 2 else None
        reenter = bool(tail is not None and zones.buffer(-0.0002).intersects(tail))
    return {
        "geometry": {"type": "LineString", "coordinates": [[round(x, 6), round(y, 6)] for x, y in coords]},
        "distance_m": round(sum(lg.distance_m for lg in legs)),
        "duration_s": round(sum(lg.duration_s for lg in legs)),
        "mode": mode, "origin_in_zone": containing is not None,
        "exit_point": {"lat": round(exit_pt[0], 6), "lng": round(exit_pt[1], 6)} if exit_pt else None,
        "instructions": instr, "note": NOTE, "reenters_zone": reenter, "engine": "valhalla",
    }
