"""Pantauan lahar per sungai dan per kecamatan: ESTIMASI dari prakiraan hujan, bukan informasi resmi.

Cara kerja
- Sungai: way OpenStreetMap `waterway=river|stream` yang bernama (© OpenStreetMap contributors, ODbL 1.0),
  dibaca dari ekstrak .osm.pbf (pyosmium, BSD-2). Way dikelompokkan per nama lalu dipecah menjadi komponen
  yang tersambung, sehingga dua "Kali Putih" yang berbeda tidak tergabung. Hasil olahan disimpan sebagai
  cache pickle di samping berkas .pbf (pola yang sama dengan app/evac/gladi.py).
- Sungai yang dipakai untuk satu gunung: bagian hulunya berada dalam `lahar_upstream_km` dari puncak.
  Geometrinya dipotong sampai `lahar_reach_km` dari puncak (jangkauan alur lahar yang dipantau).
- Hujan: prakiraan curah hujan per jam Open-Meteo (https://open-meteo.com, kode AGPL-3.0, data CC BY 4.0)
  di beberapa titik hulu tiap sungai. Per jam diambil nilai terbesar antar-titik (sikap hati-hati).
  Bila Open-Meteo tidak bisa dihubungi, rute mengembalikan 503. Tidak ada data hujan karangan.
- Kecamatan: Region tingkat district yang titik referensinya berada dalam `lahar_district_buffer_km`
  dari alur sungai berlevel "Waspadai lahar" atau "Jauhi sungai".

Ambang hujan (dapat diubah lewat pengaturan)
- 40 mm dalam 2 jam -> "Jauhi sungai". Sumber yang dibaca langsung: Magfira Syarifuddin (2018),
  "Development of remote monitoring system of rainfall-induced lahar at Mount Merapi", disertasi doktor,
  Kobe University, https://hdl.handle.net/20.500.14094/D1007178 (bab tinjauan pustaka): lahar Merapi umumnya
  dipicu hujan rata-rata sekitar 40 mm dalam 2 jam pada musim hujan November-April, mengutip Lavigne dkk.
  (2000b). Makalah Lavigne dkk. sendiri tidak kami baca langsung.
- Akumulasi >= 100 mm -> "Jauhi sungai". Sumber yang sama (bab tinjauan pustaka) mencatat sebagian aliran
  debris di Kali Gendol terjadi pada intensitas < 4 mm/jam tetapi akumulasi hujan > 100 mm (mengutip
  Fitriyadi, 2013).
- 9 mm/jam -> "Waspadai lahar". Sumber yang sama (bab 5) menurunkan garis kritis Tr = 0,143 D dari data
  1994-1995, yaitu ambang minimum 1 mm per 7 menit atau sekitar 9 mm/jam.
Ambang di atas berasal dari data penakar hujan/radar, sedangkan Open-Meteo adalah keluaran model cuaca
beresolusi kasar. Karena itu penerapannya pada prakiraan model adalah ASUMSI, PERLU KALIBRASI BPBD/BPPTKG.
Disertasi yang sama juga mencatat bahwa setelah erupsi 2010 lahar bisa terpicu oleh hujan < 20 mm/jam.

Modul ini TIDAK membuat, mengubah, atau meramal status gunung api (aturan Teknis 8.3). Level pantauan
memakai kata yang sengaja berbeda dari status resmi (Normal/Waspada/Siaga/Awas).
"""
from __future__ import annotations

import logging
import math
import pickle
import re
import threading
import time
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import networkx as nx
from shapely.geometry import LineString, MultiLineString, Point, mapping
from shapely.ops import transform

from app.core.config import get_settings
from app.core.envelope import iso

log = logging.getLogger("sains.lahar")

LABEL = "ESTIMASI — bukan informasi resmi PVMBG/BPPTKG"
RIVERS_VERSION = 1
KINDS = ("river", "stream")
ATTRIBUTION = ("Sungai: © OpenStreetMap contributors (ODbL). Hujan: Open-Meteo.com (CC BY 4.0). "
               "Koordinat gunung: MAGMA Indonesia, PVMBG.")
STATUS_NOTE = ("Estimasi ini tidak mengubah atau meramal status gunung api. Status resmi tetap mengikuti "
               "PVMBG; informasi lahar resmi dari BPPTKG dan BPBD setempat.")

# level pantauan, urut dari yang paling ringan
PANTAU, WASPADAI, JAUHI = "pantau", "waspadai_lahar", "jauhi_sungai"
LEVEL_LABEL = {PANTAU: "Pantau", WASPADAI: "Waspadai lahar", JAUHI: "Jauhi sungai"}
LEVEL_RANK = {PANTAU: 0, WASPADAI: 1, JAUHI: 2}
LEVEL_ADVICE = {
    PANTAU: "Hujan yang diprakirakan masih di bawah ambang. Tetap pantau kabar BPBD dan BPPTKG.",
    WASPADAI: "Hujan di hulu mendekati ambang pemicu lahar. Hindari beraktivitas di alur dan bantaran sungai.",
    JAUHI: "Hujan di hulu melewati ambang pemicu lahar menurut literatur. Jauhi alur, bantaran, dan jembatan "
           "rendah di sungai ini; ikuti arahan BPBD.",
}

DEFAULTS = {
    "lahar_upstream_km": 15.0,   # di OSM ruas hulu Boyong/Putih tak bernama; nama baru muncul ~12-14 km
    "lahar_reach_km": 25.0,
    "lahar_district_buffer_km": 3.0,
    "lahar_threshold_hourly_mm": 9.0,
    "lahar_threshold_2h_mm": 40.0,
    "lahar_threshold_accum_mm": 100.0,
    "lahar_points_per_river": 3,
    "lahar_point_spacing_km": 3.0,
    "lahar_max_rivers": 40,
    "lahar_rain_timeout_s": 10.0,
    "lahar_rain_cache_s": 900,
    "open_meteo_url": "https://api.open-meteo.com/v1/forecast",
}


def setting(name: str):
    return getattr(get_settings(), name, DEFAULTS[name])


# ======================= sungai dari OSM =======================
class RiversUnavailable(RuntimeError):
    pass


_PREFIX = re.compile(r"^(KALI|SUNGAI|K|S)\s+")
_GENERIC = re.compile(r"(KALI|SUNGAI|SELOKAN|PARIT)( \d+)?")   # nama umum, bukan nama sungai


def river_key(name: str) -> str:
    """'Kali Gendol' / 'Sungai Gendol' / 'K. Gendol' -> 'GENDOL'."""
    n = re.sub(r"[^A-Z0-9]+", " ", name.upper()).strip()
    return _PREFIX.sub("", n) or n


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def build_rivers(pbf: Path) -> dict:
    """Komponen sungai bernama dari ekstrak OSM.

    Keluaran: {"version", "source", "rivers": [{"id", "name", "kind", "lines": [[(lng, lat), ...], ...]}]}.
    Diharapkan ekstrak regional (mis. kotak sekitar gunung); untuk satu pulau penuh kebutuhan memorinya besar.
    """
    import osmium

    ways: list[tuple[str, str, list[int]]] = []
    for w in osmium.FileProcessor(str(pbf), osmium.osm.WAY).with_filter(osmium.filter.KeyFilter("waterway")):
        kind, name = w.tags.get("waterway"), (w.tags.get("name") or "").strip()
        if kind not in KINDS or not name or _GENERIC.fullmatch(re.sub(r"[^A-Z0-9]+", " ", name.upper()).strip()):
            continue
        refs = [n.ref for n in w.nodes]
        if len(refs) >= 2:
            ways.append((kind, name, refs))
    needed = {r for _, _, refs in ways for r in refs}
    loc: dict[int, tuple[float, float]] = {}
    nodes = osmium.FileProcessor(str(pbf), osmium.osm.NODE)
    if needed:
        nodes = nodes.with_filter(osmium.filter.IdFilter(needed))
        for n in nodes:
            if n.location.valid():
                loc[n.id] = (round(n.location.lon, 6), round(n.location.lat, 6))

    by_key: dict[str, list[tuple[str, str, list[int]]]] = defaultdict(list)
    for kind, name, refs in ways:
        by_key[river_key(name)].append((kind, name, refs))

    rivers = []
    for key, group in sorted(by_key.items()):
        g = nx.Graph()
        for i, (_, _, refs) in enumerate(group):
            g.add_node(("w", i))
            for r in refs:                 # way yang berbagi simpul dianggap satu alur
                g.add_edge(("w", i), ("n", r))
        comps = sorted((sorted(i for t, i in c if t == "w") for c in nx.connected_components(g)), key=lambda c: c[0])
        for k, idx in enumerate(comps):
            lines = []
            for i in idx:
                coords = [loc[r] for r in group[i][2] if r in loc]
                if len(coords) >= 2:
                    lines.append(coords)
            if not lines:
                continue
            name = Counter(group[i][1] for i in idx).most_common(1)[0][0]
            kind = "river" if any(group[i][0] == "river" for i in idx) else "stream"
            rid = _slug(key) + (f"-{k + 1}" if len(comps) > 1 else "")
            rivers.append({"id": rid, "name": name, "kind": kind, "lines": lines})
    return {"version": RIVERS_VERSION, "source": pbf.name, "rivers": rivers}


_rivers: dict | None = None
_rivers_lock = threading.Lock()


def set_rivers(data: dict | None) -> None:
    """Untuk uji dan untuk memuat ulang setelah ekstrak OSM berganti."""
    global _rivers
    _rivers = data


def osm_path() -> Path | None:
    st = get_settings()
    p = getattr(st, "lahar_osm_path", None) or getattr(st, "gladi_osm_path", None)
    return Path(p) if p else None


def rivers() -> dict:
    global _rivers
    if _rivers is not None:
        return _rivers
    pbf = osm_path()
    if not pbf or not pbf.is_file():
        raise RiversUnavailable("Data sungai OSM belum disiapkan (LAHAR_OSM_PATH atau GLADI_OSM_PATH).")
    with _rivers_lock:
        if _rivers is not None:
            return _rivers
        cache = pbf.with_suffix(".sungai.pkl")
        if cache.is_file() and cache.stat().st_mtime >= pbf.stat().st_mtime:
            with cache.open("rb") as f:   # berkas buatan server sendiri, bukan unggahan
                data = pickle.load(f)  # noqa: S301
            if data.get("version") == RIVERS_VERSION:
                _rivers = data
                return data
        log.info("membangun data sungai lahar dari %s", pbf)
        data = build_rivers(pbf)
        try:
            with cache.open("wb") as f:
                pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
        except OSError as exc:
            log.warning("cache sungai lahar tidak tersimpan: %s", exc)
        _rivers = data
        return data


# ======================= geometri =======================
def _proj(lat0: float, lng0: float):
    kx = 111.320 * math.cos(math.radians(lat0))
    ky = 110.574

    def fwd(x, y, z=None):
        return ((x - lng0) * kx, (y - lat0) * ky)

    def inv(x, y, z=None):
        return (lng0 + x / kx, lat0 + y / ky)
    return fwd, inv


@dataclass
class Reach:
    """Satu alur sungai di sekitar gunung (koordinat km lokal dengan puncak = (0, 0))."""
    id: str
    name: str
    kind: str
    geom_km: MultiLineString
    upstream_km: float
    points: list[tuple[float, float]] = field(default_factory=list)   # titik hulu (lat, lng)


def reaches(data: dict, lat: float, lng: float) -> list[Reach]:
    up_km, reach_km = float(setting("lahar_upstream_km")), float(setting("lahar_reach_km"))
    n_pts, spacing = int(setting("lahar_points_per_river")), float(setting("lahar_point_spacing_km"))
    fwd, inv = _proj(lat, lng)
    disk = Point(0, 0).buffer(reach_km, 128)
    out = []
    for r in data["rivers"]:
        geom = transform(fwd, MultiLineString([LineString(c) for c in r["lines"]]))
        verts = sorted({(math.hypot(x, y), x, y) for ln in geom.geoms for x, y in ln.coords})
        if not verts or verts[0][0] > up_km:
            continue
        clipped = geom.intersection(disk)
        parts = [g for g in getattr(clipped, "geoms", [clipped]) if isinstance(g, LineString) and not g.is_empty]
        if not parts:
            continue
        pts: list[tuple[float, float]] = []
        target = verts[0][0]
        for d, x, y in verts:          # titik hulu: terdekat ke puncak, lalu tiap `spacing` km ke hilir
            if d > up_km or len(pts) >= n_pts:
                break
            if d >= target:
                ln_, la_ = inv(x, y)
                pts.append((round(la_, 3), round(ln_, 3)))
                target = d + spacing
        out.append(Reach(r["id"], r["name"], r["kind"], MultiLineString(parts), round(verts[0][0], 2),
                         list(dict.fromkeys(pts))))
    out.sort(key=lambda x: (x.upstream_km, x.id))
    return out[: int(setting("lahar_max_rivers"))]


# ======================= hujan (Open-Meteo) =======================
class RainUnavailable(RuntimeError):
    pass


# fetcher(points [(lat, lng)], hours) -> per titik {"times": [datetime aware], "mm": [float]}
RainFetcher = Callable[[list[tuple[float, float]], int], list[dict]]
_rain_cache: dict[tuple, tuple[float, list[dict]]] = {}


def open_meteo_fetch(points: list[tuple[float, float]], hours: int) -> list[dict]:
    params = {"latitude": ",".join(f"{p[0]:.3f}" for p in points),
              "longitude": ",".join(f"{p[1]:.3f}" for p in points),
              "hourly": "precipitation", "forecast_hours": hours, "timezone": "Asia/Jakarta"}
    try:
        r = httpx.get(setting("open_meteo_url"), params=params, timeout=float(setting("lahar_rain_timeout_s")))
        r.raise_for_status()
        body = r.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RainUnavailable(f"Prakiraan hujan Open-Meteo tidak bisa diambil: {exc}") from exc
    items = body if isinstance(body, list) else [body]
    if len(items) != len(points):
        raise RainUnavailable("Jawaban Open-Meteo tidak sesuai jumlah titik.")
    out = []
    for it in items:
        try:
            tz = timezone(timedelta(seconds=int(it.get("utc_offset_seconds", 0))))
            times = [datetime.fromisoformat(t).replace(tzinfo=tz) for t in it["hourly"]["time"]]
            mm = [float(v) if v is not None else None for v in it["hourly"]["precipitation"]]
        except (KeyError, TypeError, ValueError) as exc:
            raise RainUnavailable(f"Format jawaban Open-Meteo tidak dikenal: {exc}") from exc
        out.append({"times": times, "mm": mm})
    return out


_fetcher: RainFetcher = open_meteo_fetch


def set_fetcher(f: RainFetcher | None) -> None:
    global _fetcher
    _fetcher = f or open_meteo_fetch
    _rain_cache.clear()


def fetch_rain(points: list[tuple[float, float]], hours: int) -> tuple[list[dict], float]:
    key = (tuple(points), hours)
    hit = _rain_cache.get(key)
    if hit and time.time() - hit[0] < float(setting("lahar_rain_cache_s")):
        return hit[1], hit[0]
    res = _fetcher(points, hours)
    if len(res) != len(points):
        raise RainUnavailable("Jumlah deret hujan tidak sesuai jumlah titik.")
    now = time.time()
    _rain_cache[key] = (now, res)
    return res, now


# ======================= penilaian =======================
def thresholds() -> dict:
    return {
        "hourly_mm": float(setting("lahar_threshold_hourly_mm")),
        "two_hour_mm": float(setting("lahar_threshold_2h_mm")),
        "accumulated_mm": float(setting("lahar_threshold_accum_mm")),
    }


def assess(times: list[datetime], mm: list[float], th: dict) -> dict:
    """Nilai satu deret hujan per jam (sudah digabung antar-titik hulu)."""
    vals = [v or 0.0 for v in mm]
    if not vals:
        return {"level": PANTAU, "max_intensity_mm_per_h": 0.0, "accumulated_mm": 0.0, "max_2h_mm": 0.0,
                "peak_at": None, "window": None, "reasons": []}
    two = [vals[i] + (vals[i - 1] if i else 0.0) for i in range(len(vals))]
    peak = max(range(len(vals)), key=lambda i: vals[i])
    acc, mx, mx2 = sum(vals), max(vals), max(two)
    reasons, level = [], PANTAU
    if mx2 >= th["two_hour_mm"]:
        level = JAUHI
        reasons.append(f"hujan 2 jam hingga {mx2:.1f} mm (ambang {th['two_hour_mm']:g} mm/2 jam)")
    if acc >= th["accumulated_mm"]:
        level = JAUHI
        reasons.append(f"akumulasi {acc:.1f} mm (ambang {th['accumulated_mm']:g} mm)")
    if mx >= th["hourly_mm"]:
        level = level if level == JAUHI else WASPADAI
        reasons.append(f"intensitas hingga {mx:.1f} mm/jam (ambang {th['hourly_mm']:g} mm/jam)")
    window = None
    if level != PANTAU:            # jam ke-i = hujan pada rentang (t_i - 1 jam, t_i]
        hot: set[int] = set()
        for i, v in enumerate(vals):
            if v >= th["hourly_mm"]:
                hot.add(i)
            if two[i] >= th["two_hour_mm"]:
                hot.update({i, max(i - 1, 0)})
        hot = hot or {i for i, v in enumerate(vals) if v > 0} or {peak}
        window = {"start": iso(times[min(hot)] - timedelta(hours=1)), "end": iso(times[max(hot)])}
    return {"level": level, "max_intensity_mm_per_h": round(mx, 1), "accumulated_mm": round(acc, 1),
            "max_2h_mm": round(mx2, 1), "peak_at": iso(times[peak]) if mx > 0 else None,
            "window": window, "reasons": reasons}


@dataclass
class District:
    id: str
    name: str
    parent_id: str | None
    lat: float
    lng: float


def evaluate(volcano: dict, hours: int, districts: list[District]) -> tuple[dict, float]:
    """Inti perhitungan. Mengembalikan (data, waktu ambil hujan epoch)."""
    lat, lng = float(volcano["lat"]), float(volcano["lng"])
    rs = reaches(rivers(), lat, lng)
    th = thresholds()
    pts = list(dict.fromkeys(p for r in rs for p in r.points))
    series, fetched = fetch_rain(pts, hours) if pts else ([], time.time())
    by_pt = dict(zip(pts, series, strict=True))
    fwd, inv = _proj(lat, lng)
    buf = float(setting("lahar_district_buffer_km"))
    dkm = [(d, Point(fwd(d.lng, d.lat))) for d in districts]

    features, agg = [], {}
    for r in rs:
        ser = [by_pt[p] for p in r.points]
        times = ser[0]["times"] if ser else []
        n = min((len(s["mm"]) for s in ser), default=0)
        merged = [max((s["mm"][i] or 0.0) for s in ser) for i in range(n)]
        a = assess(times[:n], merged, th)
        near = []
        if a["level"] != PANTAU:
            for d, p in dkm:
                dist = r.geom_km.distance(p)
                if dist <= buf:
                    near.append({"id": d.id, "name": d.name, "parent_id": d.parent_id,
                                 "distance_km": round(dist, 2)})
                    cur = agg.get(d.id)
                    if cur is None:
                        cur = agg[d.id] = {"id": d.id, "name": d.name, "parent_id": d.parent_id,
                                           "ref_point": {"lat": d.lat, "lng": d.lng},
                                           "level": a["level"], "rivers": []}
                    if LEVEL_RANK[a["level"]] > LEVEL_RANK[cur["level"]]:
                        cur["level"] = a["level"]
                    cur["rivers"].append(r.name)
            near.sort(key=lambda x: x["distance_km"])
        geom = transform(inv, r.geom_km)
        geom = geom.simplify(0.0002, preserve_topology=False) if not geom.is_empty else geom
        features.append({
            "type": "Feature",
            "geometry": mapping(geom),
            "properties": {
                "id": r.id, "name": r.name, "kind": r.kind, "upstream_distance_km": r.upstream_km,
                "upstream_points": [{"lat": p[0], "lng": p[1]} for p in r.points],
                **a, "level_label": LEVEL_LABEL[a["level"]], "advice": LEVEL_ADVICE[a["level"]],
                "districts": near,
            },
        })
    features.sort(key=lambda f: (-LEVEL_RANK[f["properties"]["level"]], -f["properties"]["max_2h_mm"],
                                 f["properties"]["id"]))
    dl = sorted(agg.values(), key=lambda x: (-LEVEL_RANK[x["level"]], x["name"]))
    for d in dl:
        d["level_label"] = LEVEL_LABEL[d["level"]]
        d["rivers"] = sorted(set(d["rivers"]))
    summary = Counter(f["properties"]["level"] for f in features)
    data = {
        "label": LABEL,
        "volcano": {"code": volcano["code"], "name": volcano.get("name"), "lat": lat, "lng": lng},
        "hours": hours,
        "levels": [{"level": k, "label": LEVEL_LABEL[k], "advice": LEVEL_ADVICE[k]} for k in (PANTAU, WASPADAI, JAUHI)],
        "summary": {k: summary.get(k, 0) for k in (PANTAU, WASPADAI, JAUHI)},
        "thresholds": {
            **th,
            "source": ("Syarifuddin (2018), disertasi Kobe University, https://hdl.handle.net/20.500.14094/D1007178 "
                       "(merangkum Lavigne dkk. 2000b; Fitriyadi 2013; garis kritis Tr = 0,143 D)."),
            "note": ("Ambang literatur dari data penakar/radar diterapkan pada prakiraan model Open-Meteo: "
                     "asumsi, perlu kalibrasi BPBD/BPPTKG. Setelah erupsi 2010 lahar dapat terpicu hujan "
                     "lebih kecil."),
        },
        "parameters": {"upstream_km": float(setting("lahar_upstream_km")),
                       "reach_km": float(setting("lahar_reach_km")),
                       "district_buffer_km": buf, "rain_points": len(pts)},
        "rivers": {"type": "FeatureCollection", "features": features},
        "districts": dl,
        "status_note": STATUS_NOTE,
        "attribution": ATTRIBUTION,
    }
    return data, fetched
