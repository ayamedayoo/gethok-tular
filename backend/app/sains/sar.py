"""Deteksi perubahan permukaan pascaerupsi dari citra radar Sentinel-1 (SAR).

ESTIMASI perubahan permukaan — perlu verifikasi lapangan, BUKAN informasi resmi PVMBG. Modul ini TIDAK
membuat, mengubah, atau memprediksi status/level gunung api (Juknis 8.3). Yang dihasilkan hanya peta kasar
DI MANA hamburan balik radar berubah tajam antara sebelum dan sesudah satu tanggal kejadian, supaya BPBD
tahu area mana yang perlu dicek lebih dulu (endapan awan panas, endapan lahar, bangunan rusak).

Kenapa radar: Sentinel-1 (pita C, 5,4 GHz) memancarkan gelombang sendiri, sehingga tetap "melihat" tanah
menembus awan, hujan, abu, dan pada malam hari. Citra optik pascaerupsi biasanya tertutup awan/abu berhari-hari.

Data
----
Produk yang dipakai adalah RTC (radiometric terrain corrected, gamma0, skala linear) Sentinel-1 IW GRD dari
koleksi `sentinel-1-rtc` di Microsoft Planetary Computer (aset `vv` dan `vh`, COG). Pekerjaan berat (mencari
adegan di STAC, membaca COG, reproyeksi ke grid lon/lat) dilakukan skrip luring `scripts/sar_change.py` yang
butuh `rasterio`; API hanya menyajikan hasil yang disimpan di direktori setting `sar_dir`. Inti algoritme di
modul ini murni numpy/scipy/shapely dan bekerja pada array.

Metode
------
1. Filter speckle tiap adegan (bawaan filter Lee adaptif jendela 5x5, ENL 4,4 untuk GRD IW; alternatif
   median). Nilai tidak sah (NaN, <= 0, di luar cakupan) diabaikan memakai konvolusi ternormalisasi.
2. Komposit: rata-rata LINEAR beberapa adegan sebelum (bawaan hingga 3) dan sesudah kejadian, lalu diubah
   ke dB (10·log10). Merata-ratakan beberapa adegan menurunkan speckle lebih jauh.
3. Indeks perubahan log-ratio: D = dB_sesudah − dB_sebelum (sama dengan 10·log10 rasio intensitas).
   D dikurangi median D seluruh citra untuk membuang selisih kalibrasi/kelembapan yang merata.
4. Ambang |D|: bawaan k·sigma dengan sigma robust (1,4826·MAD), k = 3; alternatif Otsu pada |D|.
   Ambang tidak pernah di bawah `ambang_min_db` (bawaan 1,5 dB) agar citra tanpa perubahan tidak menghasilkan
   apa-apa. Arah perubahan dicatat: "turun" (permukaan jadi lebih halus/basah, mis. endapan halus menutupi
   vegetasi) atau "naik" (permukaan lebih kasar, mis. bongkah endapan, puing bangunan).
5. Pembersihan morfologi (opening lalu closing 3x3) dan pembuangan kelompok piksel lebih kecil dari
   `luas_min_m2` (bawaan 2 ha).
6. Poligonisasi (gabungan run piksel per baris dengan shapely) ke GeoJSON lon/lat, luas per poligon km².
7. Ringkasan per kecamatan: tiap poligon dibagi ke kecamatan dengan titik referensi (`regions.ref_point`)
   terdekat (sel Voronoi), dibatasi radius `maks_km` dari titik itu. Ini pendekatan; batas administrasi
   sebenarnya tidak dipakai karena tabel wilayah hanya menyimpan titik referensi.

Batasan (wajib dibaca pengguna)
-------------------------------
- Lereng curam gunung api menimbulkan layover dan shadow radar: area itu tidak terbaca atau terdistorsi
  walaupun sudah dikoreksi medan (RTC). Lereng atas dekat kawah paling sering terkena.
- Perubahan vegetasi (panen, gugur daun), kelembapan tanah/hujan, genangan, dan aktivitas manusia juga
  mengubah hamburan balik sehingga menimbulkan alarm palsu.
- Adegan sebelum dan sesudah HARUS dari arah orbit (ascending/descending) dan orbit relatif yang sama;
  bila tidak, geometri pandang berbeda dan hasilnya tidak bermakna (diperiksa oleh `cek_konsistensi_orbit`).
- Resolusi efektif sekitar 20 m: bangunan rusak satu-satu tidak terdeteksi, yang terdeteksi adalah
  kelompok/area.
- Ambang statistik bersifat relatif terhadap citra itu sendiri, bukan kalibrasi lapangan.
"""
from __future__ import annotations

import json
import logging
import math
import re
import warnings
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry import MultiPoint, Point, box, mapping, shape
from shapely.ops import unary_union, voronoi_diagram

from app.core.config import get_settings
from app.core.envelope import iso

log = logging.getLogger("sains.sar")

LABEL = "ESTIMASI perubahan permukaan dari citra radar — perlu verifikasi lapangan, bukan informasi resmi PVMBG"
STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
KOLEKSI = "sentinel-1-rtc"
M_PER_DEG_LAT = 110_540.0
M_PER_DEG_LNG_EQ = 111_320.0
_RE_KODE = re.compile(r"^[A-Za-z]{3}$")

CATATAN_METODE = [
    "Perbandingan hamburan balik radar Sentinel-1 (log-ratio dB) antara komposit sebelum dan sesudah tanggal kejadian.",
    "Lereng curam menimbulkan layover/shadow radar; area itu bisa tidak terbaca atau terdistorsi.",
    "Perubahan vegetasi, kelembapan tanah, hujan, genangan, dan aktivitas manusia bisa menimbulkan alarm palsu.",
    "Adegan sebelum dan sesudah dari arah orbit dan orbit relatif yang sama.",
    "Ringkasan kecamatan memakai titik referensi kecamatan terdekat (Voronoi), bukan batas administrasi resmi.",
    "Estimasi ini tidak menyatakan atau memprediksi status/level gunung api; rujuk MAGMA Indonesia (PVMBG).",
]


def atribusi_copernicus(tahun: int | list[int] | None = None) -> dict[str, Any]:
    """Atribusi wajib lisensi Copernicus + produk RTC Planetary Computer."""
    if isinstance(tahun, list):
        th = ", ".join(str(t) for t in sorted(set(tahun))) or str(datetime.now(timezone.utc).year)
    else:
        th = str(tahun or datetime.now(timezone.utc).year)
    return {
        "source": "Copernicus Sentinel-1 (ESA/Uni Eropa) via Microsoft Planetary Computer",
        "attribution": f"Contains modified Copernicus Sentinel data {th}",
        "license": "Lisensi data Copernicus Sentinel (bebas dan terbuka); produk RTC Planetary Computer CC BY 4.0",
        "license_url": "https://sentinel.esa.int/documents/247904/690755/Sentinel_Data_Legal_Notice",
        "url": f"{STAC_URL}/collections/{KOLEKSI}",
        "processor": "Catalyst (koreksi radiometrik medan/RTC)",
    }


# ---------------------------------------------------------------- geometri grid
@dataclass(frozen=True)
class GridGeo:
    """Grid lon/lat (EPSG:4326). (lon0, lat0) = pojok KIRI-ATAS piksel [0, 0]; dlat negatif (utara ke selatan)."""

    lon0: float
    lat0: float
    dlon: float
    dlat: float

    def lon_lat_pusat(self, baris: np.ndarray, kolom: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return self.lon0 + (kolom + 0.5) * self.dlon, self.lat0 + (baris + 0.5) * self.dlat

    def luas_piksel_m2(self, tinggi: int) -> np.ndarray:
        """Luas piksel per baris (m²), memperhitungkan cos(lintang)."""
        lat = self.lat0 + (np.arange(tinggi) + 0.5) * self.dlat
        return np.abs(self.dlon * M_PER_DEG_LNG_EQ * np.cos(np.radians(lat)) * self.dlat * M_PER_DEG_LAT)

    def bbox(self, tinggi: int, lebar: int) -> tuple[float, float, float, float]:
        lons = (self.lon0, self.lon0 + lebar * self.dlon)
        lats = (self.lat0, self.lat0 + tinggi * self.dlat)
        return min(lons), min(lats), max(lons), max(lats)


@dataclass(frozen=True)
class Parameter:
    filter: str = "lee"              # "lee" | "median" | "tanpa"
    ukuran_filter: int = 5           # jendela filter speckle (piksel, ganjil)
    enl: float = 4.4                 # equivalent number of looks GRD IW
    metode_ambang: str = "ksigma"    # "ksigma" | "otsu"
    k_sigma: float = 3.0
    ambang_min_db: float = 1.5
    iterasi_morfologi: int = 1
    luas_min_m2: float = 20_000.0    # 2 ha
    simplify_piksel: float = 0.5     # toleransi simplifikasi poligon dalam satuan piksel

    def __post_init__(self) -> None:
        if self.filter not in ("lee", "median", "tanpa"):
            raise ValueError("filter harus 'lee', 'median', atau 'tanpa'")
        if self.metode_ambang not in ("ksigma", "otsu"):
            raise ValueError("metode_ambang harus 'ksigma' atau 'otsu'")
        if self.ukuran_filter < 1 or self.ukuran_filter % 2 == 0:
            raise ValueError("ukuran_filter harus bilangan ganjil positif")


# ---------------------------------------------------------------- inti numerik
def ke_db(linear: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Intensitas linear -> dB. Nilai <= 0 atau tidak hingga menjadi NaN."""
    a = np.asarray(linear, dtype=np.float64)
    out = np.full(a.shape, np.nan)
    ok = np.isfinite(a) & (a > 0)
    out[ok] = 10.0 * np.log10(np.maximum(a[ok], eps))
    return out


def _mask_sah(a: np.ndarray) -> np.ndarray:
    return np.isfinite(a) & (a > 0)


def _rerata_lokal(a: np.ndarray, m: np.ndarray, ukuran: int) -> tuple[np.ndarray, np.ndarray]:
    """Rata-rata dan rata-rata kuadrat lokal yang mengabaikan piksel tidak sah (konvolusi ternormalisasi)."""
    x = np.where(m, a, 0.0)
    w = ndimage.uniform_filter(m.astype(np.float64), ukuran, mode="reflect")
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = ndimage.uniform_filter(x, ukuran, mode="reflect") / w
        sq = ndimage.uniform_filter(x * x, ukuran, mode="reflect") / w
    return mean, sq


def filter_lee(linear: np.ndarray, ukuran: int = 5, enl: float = 4.4) -> np.ndarray:
    """Filter speckle Lee adaptif pada intensitas linear.

    out = mean + W·(x − mean), W = 1 − Cu²/Ci², Cu² = 1/ENL (koefisien variasi speckle), Ci² = var/mean².
    Di area homogen W ~ 0 (dihaluskan penuh), di tepi/objek kuat W ~ 1 (detail dipertahankan).
    """
    a = np.asarray(linear, dtype=np.float64)
    m = _mask_sah(a)
    mean, sq = _rerata_lokal(a, m, ukuran)
    var = np.maximum(sq - mean * mean, 0.0)
    cu2 = 1.0 / enl
    with np.errstate(invalid="ignore", divide="ignore"):
        ci2 = var / (mean * mean)
        w = np.clip(1.0 - cu2 / ci2, 0.0, 1.0)
    w = np.where(np.isfinite(w), w, 0.0)
    out = mean + w * (np.where(m, a, mean) - mean)
    out[~m] = np.nan
    return out


def filter_median(linear: np.ndarray, ukuran: int = 5) -> np.ndarray:
    a = np.asarray(linear, dtype=np.float64)
    m = _mask_sah(a)
    mean, _ = _rerata_lokal(a, m, ukuran)
    isi = np.where(m, a, np.nan_to_num(mean, nan=0.0))
    out = ndimage.median_filter(isi, size=ukuran, mode="reflect")
    out[~m] = np.nan
    return out


def saring(linear: np.ndarray, p: Parameter) -> np.ndarray:
    if p.filter == "lee":
        return filter_lee(linear, p.ukuran_filter, p.enl)
    if p.filter == "median":
        return filter_median(linear, p.ukuran_filter)
    a = np.asarray(linear, dtype=np.float64).copy()
    a[~_mask_sah(a)] = np.nan
    return a


def komposit_db(stack: np.ndarray | list[np.ndarray], p: Parameter) -> np.ndarray:
    """Filter speckle tiap adegan, rata-rata linear (abaikan NaN), lalu ke dB."""
    arr = np.asarray(stack, dtype=np.float64)
    if arr.ndim == 2:
        arr = arr[None]
    if arr.ndim != 3 or arr.shape[0] == 0:
        raise ValueError("stack harus berbentuk (N, tinggi, lebar) dengan N >= 1")
    disaring = np.stack([saring(a, p) for a in arr])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)  # piksel NaN di semua adegan
        rata = np.nanmean(disaring, axis=0)
    return ke_db(rata)


def log_rasio(pre_db: np.ndarray, post_db: np.ndarray) -> np.ndarray:
    """Indeks perubahan log-ratio dalam dB (sesudah − sebelum)."""
    if pre_db.shape != post_db.shape:
        raise ValueError("Ukuran komposit sebelum dan sesudah berbeda")
    return post_db - pre_db


def ambang_otsu(nilai: np.ndarray, bins: int = 256) -> float:
    """Ambang Otsu (memaksimalkan varians antarkelas) pada nilai 1-D."""
    v = np.asarray(nilai, dtype=np.float64)
    v = v[np.isfinite(v)]
    if v.size == 0 or float(v.max()) == float(v.min()):
        return float("inf")
    hist, tepi = np.histogram(v, bins=bins)
    pusat = (tepi[:-1] + tepi[1:]) / 2
    w0 = np.cumsum(hist).astype(np.float64)
    w1 = w0[-1] - w0
    s0 = np.cumsum(hist * pusat)
    with np.errstate(invalid="ignore", divide="ignore"):
        m0 = s0 / w0
        m1 = (s0[-1] - s0) / w1
        antar = w0 * w1 * (m0 - m1) ** 2
    antar = np.where(np.isfinite(antar), antar, -1.0)
    i = int(np.argmax(antar[:-1]))
    return float(tepi[i + 1])


def sigma_robust(nilai: np.ndarray) -> tuple[float, float]:
    """(median, 1,4826·MAD) — tahan terhadap area berubah selama < 50 % citra."""
    v = np.asarray(nilai, dtype=np.float64)
    v = v[np.isfinite(v)]
    if v.size == 0:
        return 0.0, 0.0
    med = float(np.median(v))
    return med, float(1.4826 * np.median(np.abs(v - med)))


def tentukan_ambang(d_terpusat: np.ndarray, p: Parameter) -> dict[str, float]:
    """Ambang |D| (dB). d_terpusat sudah dikurangi median."""
    absd = np.abs(d_terpusat[np.isfinite(d_terpusat)])
    _, sig = sigma_robust(d_terpusat)
    ks = p.k_sigma * sig
    ot = ambang_otsu(absd) if absd.size else float("inf")
    dasar = ot if p.metode_ambang == "otsu" else ks
    return {"ambang_db": float(max(p.ambang_min_db, dasar)), "ksigma_db": float(ks), "otsu_db": float(ot),
            "sigma_robust_db": float(sig)}


def bersihkan(mask: np.ndarray, grid: GridGeo, p: Parameter) -> tuple[np.ndarray, int]:
    """Opening+closing 3x3 lalu buang komponen < luas_min_m2. Mengembalikan (label, jumlah)."""
    st = ndimage.generate_binary_structure(2, 1)
    m = mask
    if p.iterasi_morfologi > 0:
        m = ndimage.binary_opening(m, structure=st, iterations=p.iterasi_morfologi)
        m = ndimage.binary_closing(m, structure=st, iterations=p.iterasi_morfologi)
    lab, n = ndimage.label(m, structure=st)
    if n == 0:
        return lab, 0
    luas_baris = grid.luas_piksel_m2(mask.shape[0])
    luas = ndimage.sum_labels(np.broadcast_to(luas_baris[:, None], mask.shape), lab, index=np.arange(1, n + 1))
    simpan = np.zeros(n + 1, dtype=bool)
    simpan[1:] = luas >= p.luas_min_m2
    lab = np.where(simpan[lab], lab, 0)
    # beri nomor ulang 1..k
    unik = np.unique(lab[lab > 0])
    peta = np.zeros(n + 1, dtype=np.int32)
    peta[unik] = np.arange(1, unik.size + 1)
    return peta[lab], int(unik.size)


def poligon_komponen(m: np.ndarray, grid: GridGeo, r0: int = 0, c0: int = 0):
    """Mask biner -> geometri shapely lon/lat via gabungan run piksel per baris."""
    kotak = []
    for i in range(m.shape[0]):
        baris = m[i]
        if not baris.any():
            continue
        d = np.diff(np.concatenate(([0], baris.astype(np.int8), [0])))
        awal = np.flatnonzero(d == 1)
        akhir = np.flatnonzero(d == -1)
        lat_a = grid.lat0 + (r0 + i) * grid.dlat
        lat_b = lat_a + grid.dlat
        for a, b in zip(awal, akhir, strict=True):
            lon_a = grid.lon0 + (c0 + a) * grid.dlon
            lon_b = grid.lon0 + (c0 + b) * grid.dlon
            kotak.append(box(min(lon_a, lon_b), min(lat_a, lat_b), max(lon_a, lon_b), max(lat_a, lat_b)))
    return unary_union(kotak)


def ke_meter(geom, lon0: float, lat0: float):
    """Proyeksi ekuirektangular lokal (m) di sekitar (lon0, lat0) — cukup untuk area puluhan km."""
    kx = M_PER_DEG_LNG_EQ * math.cos(math.radians(lat0))

    def f(xy: np.ndarray) -> np.ndarray:
        return np.column_stack(((xy[:, 0] - lon0) * kx, (xy[:, 1] - lat0) * M_PER_DEG_LAT))

    return shapely.transform(geom, f)


def luas_km2(geom) -> float:
    if geom.is_empty:
        return 0.0
    c = geom.centroid
    return float(ke_meter(geom, c.x, c.y).area / 1e6)


@dataclass
class HasilDeteksi:
    fitur: list[dict[str, Any]]
    ambang: dict[str, float]
    median_d_db: float
    piksel_sah: int
    piksel_berubah: int
    bentuk: tuple[int, int]
    mask: np.ndarray = field(repr=False)
    d_db: np.ndarray = field(repr=False)

    @property
    def total_luas_km2(self) -> float:
        return float(sum(f["properties"]["luas_km2"] for f in self.fitur))


def deteksi_perubahan(pre_stack, post_stack, grid: GridGeo, p: Parameter | None = None) -> HasilDeteksi:
    """Pipa lengkap: filter -> komposit dB -> log-ratio -> ambang -> morfologi -> poligon GeoJSON."""
    p = p or Parameter()
    pre_db = komposit_db(pre_stack, p)
    post_db = komposit_db(post_stack, p)
    d = log_rasio(pre_db, post_db)
    sah = np.isfinite(d)
    if not sah.any():
        raise ValueError("Tidak ada piksel sah yang tumpang tindih antara komposit sebelum dan sesudah")
    med, _ = sigma_robust(d)
    dc = d - med
    amb = tentukan_ambang(dc, p)
    mentah = sah & (np.abs(np.nan_to_num(dc)) >= amb["ambang_db"])
    lab, n = bersihkan(mentah, grid, p)
    mask = lab > 0
    fitur = []
    tol = p.simplify_piksel * min(abs(grid.dlon), abs(grid.dlat))
    for k, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        sub = lab[sl] == k
        g = poligon_komponen(sub, grid, sl[0].start, sl[1].start)
        if tol > 0:
            g = g.simplify(tol, preserve_topology=True)
        if g.is_empty:
            continue
        nilai = dc[sl][sub]
        nilai = nilai[np.isfinite(nilai)]
        rerata = float(nilai.mean()) if nilai.size else 0.0
        c = g.representative_point()
        fitur.append({
            "type": "Feature",
            "geometry": mapping(g),
            "properties": {
                "id": k,
                "luas_km2": round(luas_km2(g), 4),
                "arah": "naik" if rerata > 0 else "turun",
                "rerata_perubahan_db": round(rerata, 2),
                "titik_wakil": [round(c.x, 5), round(c.y, 5)],
            },
        })
    fitur.sort(key=lambda f: -f["properties"]["luas_km2"])
    return HasilDeteksi(fitur, amb, med, int(sah.sum()), int(mask.sum()), tuple(mask.shape), mask, d)


def iou(a: np.ndarray, b: np.ndarray) -> float:
    a = a.astype(bool)
    b = b.astype(bool)
    u = np.logical_or(a, b).sum()
    return float(np.logical_and(a, b).sum() / u) if u else 1.0


# ---------------------------------------------------------------- orbit
class OrbitTidakKonsisten(ValueError):
    pass


def cek_konsistensi_orbit(adegan_pre: list[dict[str, Any]], adegan_post: list[dict[str, Any]]) -> tuple[str, int]:
    """Semua adegan wajib sama `sat:orbit_state` dan `sat:relative_orbit`. Mengembalikan (arah, orbit relatif)."""
    if not adegan_pre or not adegan_post:
        raise OrbitTidakKonsisten("Perlu minimal satu adegan sebelum dan satu adegan sesudah kejadian")
    kunci = {(a.get("orbit_state"), a.get("relative_orbit")) for a in adegan_pre + adegan_post}
    if len(kunci) != 1 or None in next(iter(kunci)):
        raise OrbitTidakKonsisten(f"Adegan berasal dari geometri orbit berbeda/kosong: {sorted(map(str, kunci))}")
    arah, orbit = next(iter(kunci))
    return str(arah), int(orbit)


# ---------------------------------------------------------------- ringkasan kecamatan
@dataclass(frozen=True)
class Kecamatan:
    id: str
    nama: str
    kabupaten: str | None
    lat: float
    lng: float


def ringkas_per_kecamatan(fitur: list[dict[str, Any]], daftar: list[Kecamatan],
                          maks_km: float = 25.0) -> tuple[list[dict[str, Any]], float]:
    """Bagi luas perubahan ke kecamatan dengan titik referensi terdekat (Voronoi), dibatasi radius maks_km.

    Mengembalikan (ringkasan terurut luas menurun, luas yang tidak terpetakan ke kecamatan mana pun km²).
    """
    geoms = [shape(f["geometry"]) for f in fitur]
    geoms = [g for g in geoms if not g.is_empty]
    if not geoms:
        return [], 0.0
    gab = unary_union(geoms)
    c = gab.centroid
    lon0, lat0 = c.x, c.y
    gm = ke_meter(gab, lon0, lat0)
    total = float(gm.area / 1e6)
    if not daftar:
        return [], round(total, 4)
    titik = [ke_meter(Point(k.lng, k.lat), lon0, lat0) for k in daftar]
    r = maks_km * 1000.0
    batas = unary_union([gm.envelope, *[t.buffer(r) for t in titik]]).envelope.buffer(r)
    if len(titik) == 1:
        sel = [batas]
    else:
        vor = voronoi_diagram(MultiPoint(titik), envelope=batas)
        sel = []
        for t in titik:
            cocok = [s for s in vor.geoms if s.covers(t)]
            sel.append(cocok[0] if cocok else t.buffer(0))
    out = []
    terpakai = 0.0
    for k, t, s in zip(daftar, titik, sel, strict=True):
        zona = s.intersection(t.buffer(r, quad_segs=32))
        bagian = gm.intersection(zona)
        a = float(bagian.area / 1e6)
        if a <= 0:
            continue
        terpakai += a
        jarak = float(t.distance(bagian)) / 1000.0
        out.append({"id": k.id, "nama": k.nama, "kabupaten": k.kabupaten, "luas_berubah_km2": round(a, 4),
                    "jarak_titik_ke_perubahan_km": round(jarak, 2)})
    out.sort(key=lambda d: (-d["luas_berubah_km2"], d["nama"]))
    return out, round(max(total - terpakai, 0.0), 4)


# ---------------------------------------------------------------- hasil & penyimpanan
def kode_sah(kode: str) -> str:
    if not _RE_KODE.match(kode or ""):
        raise ValueError("Kode gunung harus 3 huruf (mis. MER)")
    return kode.upper()


def susun_hasil(*, kode: str, nama: str | None, lat: float | None, lng: float | None, tanggal_kejadian: str,
                polarisasi: str, adegan_pre: list[dict[str, Any]], adegan_post: list[dict[str, Any]],
                grid: GridGeo, hasil: HasilDeteksi, p: Parameter, sintetis: bool = False) -> dict[str, Any]:
    """Dokumen JSON yang disimpan skrip luring ke sar_dir dan disajikan API."""
    arah, orbit = cek_konsistensi_orbit(adegan_pre, adegan_post) if not sintetis else ("sintetis", 0)
    tahun = sorted({int(str(a.get("datetime", ""))[:4]) for a in adegan_pre + adegan_post
                    if str(a.get("datetime", ""))[:4].isdigit()})
    return {
        "versi": 1,
        "label": LABEL,
        "sintetis": sintetis,
        "gunung": {"kode": kode_sah(kode), "nama": nama, "lat": lat, "lng": lng},
        "tanggal_kejadian": tanggal_kejadian,
        "dibuat_pada": iso(datetime.now(timezone.utc)),
        "sumber_data": {"stac": STAC_URL, "koleksi": KOLEKSI, "aset": polarisasi.lower(),
                        "arah_orbit": arah, "orbit_relatif": orbit,
                        "adegan_sebelum": adegan_pre, "adegan_sesudah": adegan_post,
                        "tahun_data": tahun},
        "grid": {**asdict(grid), "tinggi": hasil.bentuk[0], "lebar": hasil.bentuk[1],
                 "bbox": list(grid.bbox(*hasil.bentuk))},
        "parameter": asdict(p),
        "statistik": {**{k: round(v, 3) for k, v in hasil.ambang.items()},
                      "median_log_rasio_db": round(hasil.median_d_db, 3),
                      "piksel_sah": hasil.piksel_sah, "piksel_berubah": hasil.piksel_berubah},
        "total_luas_berubah_km2": round(hasil.total_luas_km2, 4),
        "perubahan": {"type": "FeatureCollection", "features": hasil.fitur},
        "catatan": CATATAN_METODE,
    }


def sar_dir() -> Path:
    return Path(getattr(get_settings(), "sar_dir", Path("./data/sar")))


def nama_berkas(dok: dict[str, Any]) -> str:
    kode = dok["gunung"]["kode"]
    tgl = re.sub(r"[^0-9]", "", dok["tanggal_kejadian"])[:8]
    dibuat = re.sub(r"[^0-9T]", "", dok["dibuat_pada"])[:15]
    return f"sar_{kode}_{tgl}_{dibuat}.json"


def simpan(dok: dict[str, Any], direktori: Path | None = None) -> Path:
    d = Path(direktori or sar_dir())
    d.mkdir(parents=True, exist_ok=True)
    path = d / nama_berkas(dok)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(dok, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return path


def _baca(path: Path) -> dict[str, Any] | None:
    try:
        dok = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(dok, dict) or "gunung" not in dok or "perubahan" not in dok:
            return None
        kode_sah(dok["gunung"]["kode"])
        return dok
    except (OSError, ValueError, KeyError, TypeError):
        log.warning("berkas hasil SAR tidak terbaca: %s", path.name)
        return None


def semua_hasil(direktori: Path | None = None) -> list[tuple[str, dict[str, Any]]]:
    """[(id, dokumen)] terurut terbaru dulu (tanggal kejadian, lalu waktu dibuat)."""
    d = Path(direktori or sar_dir())
    if not d.is_dir():
        return []
    out = []
    for p in d.glob("sar_*.json"):
        dok = _baca(p)
        if dok is not None:
            out.append((p.stem, dok))
    out.sort(key=lambda x: (str(x[1].get("tanggal_kejadian", "")), str(x[1].get("dibuat_pada", ""))), reverse=True)
    return out


def terbaru(kode: str, direktori: Path | None = None) -> tuple[str, dict[str, Any]] | None:
    kode = kode_sah(kode)
    for sid, dok in semua_hasil(direktori):
        if dok["gunung"]["kode"] == kode:
            return sid, dok
    return None


def ringkasan_daftar(sid: str, dok: dict[str, Any]) -> dict[str, Any]:
    sd = dok.get("sumber_data") or {}
    return {
        "id": sid,
        "gunung": {"kode": dok["gunung"]["kode"], "nama": dok["gunung"].get("nama")},
        "tanggal_kejadian": dok.get("tanggal_kejadian"),
        "dibuat_pada": dok.get("dibuat_pada"),
        "sintetis": bool(dok.get("sintetis")),
        "arah_orbit": sd.get("arah_orbit"),
        "orbit_relatif": sd.get("orbit_relatif"),
        "jumlah_adegan_sebelum": len(sd.get("adegan_sebelum") or []),
        "jumlah_adegan_sesudah": len(sd.get("adegan_sesudah") or []),
        "jumlah_area": len((dok.get("perubahan") or {}).get("features") or []),
        "total_luas_berubah_km2": dok.get("total_luas_berubah_km2"),
    }


# ---------------------------------------------------------------- data sintetis (test & demo luring)
def speckle(rng: np.random.Generator, intensitas: np.ndarray, looks: float = 4.4) -> np.ndarray:
    """Speckle multiplikatif: intensitas · Gamma(L, 1/L)."""
    return intensitas * rng.gamma(looks, 1.0 / looks, size=intensitas.shape)


def adegan_sintetis(rng: np.random.Generator, bentuk: tuple[int, int] = (200, 200), n_pre: int = 3, n_post: int = 2,
                    patch: tuple[slice, slice] | None = None, faktor: float = 0.2,
                    looks: float = 4.4) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Latar sigma0 bertekstur halus + speckle gamma; patch opsional dikalikan `faktor` pada adegan sesudah.

    Mengembalikan (pre_stack, post_stack, mask_kebenaran).
    """
    h, w = bentuk
    yy, xx = np.mgrid[0:h, 0:w]
    latar_db = -9.0 + 2.0 * np.sin(xx / 23.0) * np.cos(yy / 31.0) + ndimage.gaussian_filter(
        rng.normal(0, 3.0, bentuk), 6)
    latar = 10 ** (latar_db / 10)
    benar = np.zeros(bentuk, dtype=bool)
    if patch is not None:
        benar[patch] = True
    pre = np.stack([speckle(rng, latar, looks) for _ in range(n_pre)])
    post_int = np.where(benar, latar * faktor, latar)
    post = np.stack([speckle(rng, post_int, looks) for _ in range(n_post)])
    return pre, post, benar
