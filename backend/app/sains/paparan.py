"""Paparan bangunan per zona bahaya dan cincin radius (ESTIMASI dari data OpenStreetMap).

- Sumber bangunan: objek OSM bertag `building=*` (way dan node; relasi multipolygon tidak dihitung) dari ekstrak
  .osm.pbf lokal. Setiap bangunan diwakili titik pusat (rata-rata simpul). Indeks titik disimpan sebagai cache
  pickle di samping berkas .pbf, mengikuti pola graf Gladi Digital (app/evac/gladi.py). Tanpa jaringan.
- Cincin: lingkaran konsentris dari puncak gunung (koordinat MAGMA). Zona: HazardZone yang aktif pada konteks
  (nyata/simulasi) untuk gunung itu.
- Kecamatan: data wilayah hanya punya titik acuan (bukan poligon batas). Bangunan dibagikan ke titik acuan
  kecamatan TERDEKAT dalam jarak `paparan_kecamatan_maks_km`. Ini pendekatan (sel Voronoi), bukan batas resmi.
- Perkiraan jiwa = bangunan x ukuran rumah tangga rata-rata. Angka bawaan adalah ASUMSI perencanaan (tidak semua
  bangunan adalah rumah tinggal, dan satu rumah bisa dihuni lebih dari satu rumah tangga); bisa diubah per
  permintaan.

Data: (c) OpenStreetMap contributors, ODbL 1.0. Kelengkapan pemetaan bangunan OSM berbeda antar wilayah.
"""
from __future__ import annotations

import logging
import math
import pickle
import threading
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, mapping
from shapely.geometry.base import BaseGeometry

log = logging.getLogger("sains.paparan")

LABEL = "ESTIMASI paparan dari data OpenStreetMap — kelengkapan data OSM berbeda antar wilayah"
ATRIBUSI_OSM = "© OpenStreetMap contributors (ODbL 1.0)"
INDEX_VERSION = 1
CINCIN_BAWAAN_KM = (3.0, 5.0, 7.0, 10.0, 15.0)
# ASUMSI perencanaan, bukan angka resmi: ukuran rumah tangga rata-rata ~3,5 jiwa. Ganti dengan angka BPS/Susenas
# terbaru untuk wilayah Anda lewat pengaturan `paparan_ukuran_rumah_tangga` atau parameter `ukuran_rt`.
UKURAN_RT_BAWAAN = 3.5
KECAMATAN_MAKS_KM_BAWAAN = 10.0
R_BUMI_M = 6_371_008.8


class DataBangunanTidakTersedia(RuntimeError):
    pass


@dataclass
class IndeksBangunan:
    """Titik pusat bangunan OSM (derajat, WGS84)."""
    lng: np.ndarray
    lat: np.ndarray
    sumber: str = ""
    version: int = INDEX_VERSION

    @property
    def jumlah(self) -> int:
        return int(self.lng.size)


@dataclass
class Kecamatan:
    id: str
    nama: str
    lat: float
    lng: float


@dataclass
class Zona:
    id: str
    jenis: str
    label: str
    geom: BaseGeometry
    extra: dict = field(default_factory=dict)


# ======================= indeks bangunan =======================
def bangun_indeks(pbf: Path, bbox: tuple[float, float, float, float] | None = None) -> IndeksBangunan:
    """Baca bangunan (way & node bertag building) dari .osm.pbf/.osm. bbox = (minlng, minlat, maxlng, maxlat)."""
    import osmium

    xs: list[float] = []
    ys: list[float] = []
    fp = (osmium.FileProcessor(str(pbf), osmium.osm.NODE | osmium.osm.WAY)
          .with_locations().with_filter(osmium.filter.KeyFilter("building")))
    for o in fp:
        if o.tags.get("building") == "no":
            continue
        if o.is_node():
            if not o.location.valid():
                continue
            x, y = o.location.lon, o.location.lat
        else:
            pts = [(n.location.lon, n.location.lat) for n in o.nodes if n.location.valid()]
            if len(pts) > 2 and pts[0] == pts[-1]:
                pts = pts[:-1]                  # cincin tertutup: simpul awal = akhir
            if not pts:
                continue
            x = sum(p[0] for p in pts) / len(pts)
            y = sum(p[1] for p in pts) / len(pts)
        if bbox and not (bbox[0] <= x <= bbox[2] and bbox[1] <= y <= bbox[3]):
            continue
        xs.append(x)
        ys.append(y)
    return IndeksBangunan(np.asarray(xs, dtype=np.float64), np.asarray(ys, dtype=np.float64), sumber=Path(pbf).name)


_indeks: IndeksBangunan | None = None
_lock = threading.Lock()


def set_indeks(idx: IndeksBangunan | None) -> None:
    """Untuk uji dan untuk memuat ulang setelah ekstrak OSM berganti."""
    global _indeks
    _indeks = idx


def _path_pbf() -> Path | None:
    from app.core.config import get_settings
    st = get_settings()
    p = getattr(st, "paparan_osm_path", None) or getattr(st, "gladi_osm_path", None)
    return Path(p) if p else None


def indeks() -> IndeksBangunan:
    """Indeks bangunan dari pengaturan; cache pickle `<nama>.paparan.pkl` di samping .pbf."""
    global _indeks
    if _indeks is not None:
        return _indeks
    pbf = _path_pbf()
    if not pbf or not pbf.is_file():
        raise DataBangunanTidakTersedia("Ekstrak OSM bangunan belum disiapkan (PAPARAN_OSM_PATH/GLADI_OSM_PATH).")
    with _lock:
        if _indeks is not None:
            return _indeks
        cache = pbf.with_suffix(".paparan.pkl")
        idx: IndeksBangunan | None = None
        if cache.is_file() and cache.stat().st_mtime >= pbf.stat().st_mtime:
            with cache.open("rb") as f:   # berkas buatan server sendiri, bukan unggahan
                d = pickle.load(f)  # noqa: S301
            if isinstance(d, dict) and d.get("version") == INDEX_VERSION:
                idx = IndeksBangunan(d["lng"], d["lat"], d.get("sumber", pbf.name))
        if idx is None:
            log.info("membangun indeks bangunan dari %s", pbf)
            idx = bangun_indeks(pbf)
            try:
                with cache.open("wb") as f:
                    pickle.dump({"version": INDEX_VERSION, "lng": idx.lng, "lat": idx.lat, "sumber": idx.sumber},
                                f, protocol=pickle.HIGHEST_PROTOCOL)
            except OSError as exc:
                log.warning("cache indeks bangunan tidak tersimpan: %s", exc)
        _indeks = idx
        return idx


# ======================= geometri =======================
def jarak_m(lat0: float, lng0: float, lat: np.ndarray, lng: np.ndarray) -> np.ndarray:
    """Haversine tervektor (meter)."""
    p0, p = math.radians(lat0), np.radians(lat)
    dp = p - p0
    dl = np.radians(lng) - math.radians(lng0)
    a = np.sin(dp / 2) ** 2 + math.cos(p0) * np.cos(p) * np.sin(dl / 2) ** 2
    return 2 * R_BUMI_M * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def lingkaran(lat: float, lng: float, km: float, n: int = 72) -> Polygon:
    """Poligon lingkaran geodesik sederhana (cukup untuk peta, n titik)."""
    d = km * 1000.0 / R_BUMI_M
    la, lo = math.radians(lat), math.radians(lng)
    pts = []
    for i in range(n):
        b = 2 * math.pi * i / n
        la2 = math.asin(math.sin(la) * math.cos(d) + math.cos(la) * math.sin(d) * math.cos(b))
        lo2 = lo + math.atan2(math.sin(b) * math.sin(d) * math.cos(la), math.cos(d) - math.sin(la) * math.sin(la2))
        pts.append((round(math.degrees(lo2), 5), round(math.degrees(la2), 5)))
    return Polygon(pts)


def cincin_poligon(lat: float, lng: float, dalam_km: float, luar_km: float) -> Polygon:
    luar = lingkaran(lat, lng, luar_km)
    if dalam_km <= 0:
        return luar
    return Polygon(luar.exterior.coords, [lingkaran(lat, lng, dalam_km).exterior.coords])


def _kecamatan_terdekat(idx_lat: np.ndarray, idx_lng: np.ndarray, kec: list[Kecamatan],
                        maks_km: float) -> np.ndarray:
    """Indeks kecamatan terdekat per bangunan; -1 bila tidak ada titik acuan dalam `maks_km`."""
    if not kec or idx_lat.size == 0:
        return np.full(idx_lat.size, -1, dtype=np.int64)
    d = np.stack([jarak_m(k.lat, k.lng, idx_lat, idx_lng) for k in kec])
    best = np.argmin(d, axis=0)
    ok = d[best, np.arange(idx_lat.size)] <= maks_km * 1000.0
    return np.where(ok, best, -1)


# ======================= hitung paparan =======================
def hitung(idx: IndeksBangunan, gunung: dict, cincin_km: list[float] | tuple[float, ...],
           kecamatan: list[Kecamatan], zona: list[Zona] | None = None,
           ukuran_rt: float = UKURAN_RT_BAWAAN, kecamatan_maks_km: float = KECAMATAN_MAKS_KM_BAWAAN) -> dict:
    """Jumlah bangunan & perkiraan jiwa per cincin, per zona, dan per kecamatan."""
    vlat, vlng = float(gunung["lat"]), float(gunung["lng"])
    radii = sorted({float(r) for r in cincin_km if r > 0})
    if not radii:
        raise ValueError("Minimal satu radius cincin > 0 km")
    rmax = radii[-1]

    d_m = jarak_m(vlat, vlng, idx.lat, idx.lng) if idx.jumlah else np.zeros(0)
    # bangunan di luar jangkauan analisis (radius terluar + jarak maks kecamatan) tidak relevan
    jang = d_m <= (rmax + kecamatan_maks_km) * 1000.0
    lat, lng, d_m = idx.lat[jang], idx.lng[jang], d_m[jang]
    kec_i = _kecamatan_terdekat(lat, lng, kecamatan, kecamatan_maks_km)
    tepi = np.asarray([0.0] + radii) * 1000.0
    # nomor cincin 0..n-1 (annulus), n = di luar cincin terluar
    cin_i = np.searchsorted(tepi[1:], d_m, side="left")

    def jiwa(n: int) -> int:
        return int(round(n * ukuran_rt))

    cincin_out, fitur = [], []
    kumulatif = 0
    for i, r in enumerate(radii):
        n = int(np.count_nonzero(cin_i == i))
        kumulatif += n
        dalam = radii[i - 1] if i else 0.0
        row = {"dari_km": dalam, "sampai_km": r, "bangunan": n, "bangunan_kumulatif": kumulatif,
               "perkiraan_jiwa": jiwa(n), "perkiraan_jiwa_kumulatif": jiwa(kumulatif)}
        cincin_out.append(row)
        fitur.append({"type": "Feature", "geometry": mapping(cincin_poligon(vlat, vlng, dalam, r)),
                      "properties": {"lapisan": "cincin", **row}})

    zona_out, masker = [], []
    for z in zona or []:
        inside = shapely.contains_xy(z.geom, lng, lat) if lng.size else np.zeros(0, dtype=bool)
        masker.append(inside)
        n = int(np.count_nonzero(inside))
        row = {"id": z.id, "jenis": z.jenis, "label": z.label, "bangunan": n, "perkiraan_jiwa": jiwa(n), **z.extra}
        zona_out.append(row)
        g = z.geom.simplify(0.0005, preserve_topology=True)
        fitur.append({"type": "Feature", "geometry": mapping(g), "properties": {"lapisan": "zona", **row}})

    kec_out = []
    for j, k in enumerate(kecamatan):
        milik = kec_i == j
        total = int(np.count_nonzero(milik))
        per_cincin = []
        kum = 0
        for i, r in enumerate(radii):
            kum += int(np.count_nonzero(milik & (cin_i == i)))
            per_cincin.append({"sampai_km": r, "bangunan_kumulatif": kum, "perkiraan_jiwa_kumulatif": jiwa(kum)})
        if total == 0:
            continue
        terpapar = per_cincin[-1]["bangunan_kumulatif"]
        kec_out.append({
            "region_id": k.id, "nama": k.nama, "bangunan_total": total,
            "bangunan_terpapar": terpapar, "perkiraan_jiwa_terpapar": jiwa(terpapar),
            "porsi_terpapar": round(terpapar / total, 4) if total else None,
            "per_cincin": per_cincin,
            "per_zona": [{"id": z.id, "bangunan": int(np.count_nonzero(milik & m))}
                         for z, m in zip(zona or [], masker, strict=True)],
        })
    kec_out.sort(key=lambda r: -r["bangunan_terpapar"])
    tanpa_kec = int(np.count_nonzero((kec_i == -1) & (cin_i < len(radii))))

    return {
        "label": LABEL,
        "gunung": {"code": gunung.get("code"), "name": gunung.get("name"), "lat": vlat, "lng": vlng},
        "parameter": {"cincin_km": radii, "ukuran_rumah_tangga": ukuran_rt,
                      "ukuran_rumah_tangga_sumber": "asumsi perencanaan (bisa diubah), bukan angka resmi BPS",
                      "kecamatan_maks_km": kecamatan_maks_km},
        "total": {"bangunan_dalam_radius_terluar": kumulatif, "perkiraan_jiwa": jiwa(kumulatif),
                  "bangunan_tanpa_kecamatan": tanpa_kec, "bangunan_dalam_indeks": idx.jumlah},
        "cincin": cincin_out,
        "zona": zona_out,
        "kecamatan": kec_out,
        "geojson": {"type": "FeatureCollection", "features": fitur},
        "metode": [
            "Bangunan = objek OSM bertag building=* (way dan node), diwakili titik pusatnya.",
            "Perkiraan jiwa = jumlah bangunan x ukuran rumah tangga rata-rata (asumsi); tidak semua bangunan "
            "adalah rumah tinggal.",
            "Kecamatan ditentukan dari titik acuan kecamatan terdekat (pendekatan, bukan batas administrasi resmi).",
            "Wilayah dengan pemetaan OSM belum lengkap akan tampak lebih sedikit bangunannya.",
        ],
        "atribusi": [ATRIBUSI_OSM, "Koordinat puncak gunung: MAGMA Indonesia, PVMBG"],
        "sumber_osm": idx.sumber,
    }
