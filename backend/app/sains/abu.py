"""Estimasi sebaran hujan abu per kecamatan dari VONA MAGMA + angin Open-Meteo.

ESTIMASI — bukan informasi resmi PVMBG. Modul ini TIDAK membuat, mengubah, atau memprediksi
status/level gunung api (Juknis 8.3). Yang diestimasi hanya ke mana abu dari satu VONA kemungkinan
jatuh dalam beberapa jam ke depan, supaya BPBD bisa menyiapkan masker lebih awal.

Model (Lagrangian, partikel Monte Carlo = puff Gaussian yang dijumlahkan)
-------------------------------------------------------------------------
1. Sumber. Tinggi puncak kolom abu (m dpl) diambil berurutan dari: teks deskripsi VONA
   ("... (4576 M) above sea level"), `vch_asl` bila lebih tinggi dari puncak gunung, `vch_asl` sebagai
   tinggi di atas puncak, `vch_summit` sebagai tinggi di atas puncak, dan terakhir nilai bawaan
   (setting `abu_default_column_m`, di atas puncak). Sumber yang dipakai selalu dicantumkan di respons.
   Massa dilepas sekaligus pada waktu `issued_utc` di sepanjang kolom dari kawah sampai puncak kolom,
   condong ke bagian atas (distribusi Beta(4, 1.5), meniru bentuk Suzuki yang umum dipakai).
2. Partikel jatuh dengan kecepatan jatuh konstan per kelas butir (bawaan 0,3 / 1 / 3 m/s untuk abu halus,
   sedang, kasar dengan porsi massa 30/40/30 %). Pengaruh kerapatan udara terhadap kecepatan jatuh
   diabaikan.
3. Adveksi. Angin horizontal (u, v) diambil dari Open-Meteo per jam di beberapa lapisan tekanan
   (925–200 hPa) pada satu titik, yaitu lokasi gunung; tinggi tiap lapisan memakai geopotential height
   dari Open-Meteo (atau atmosfer standar bila kosong). Angin dianggap seragam secara horizontal di
   seluruh domain, berubah menurut jam dan ketinggian (interpolasi linear terhadap ketinggian).
4. Difusi. Turbulensi horizontal dimodelkan sebagai random walk dengan koefisien difusi K
   (bawaan 2000 m²/s), setara puff Gaussian dengan sigma = sqrt(2·K·t). Difusi vertikal diabaikan.
5. Pengendapan. Partikel dianggap mengendap ketika tingginya turun di bawah elevasi tanah rata-rata
   (bawaan 300 m dpl). Partikel yang belum mengendap sampai akhir horizon waktu dilaporkan sebagai
   fraksi yang masih melayang.
6. Kelas. Massa endapan dijumlahkan di grid (bawaan 1 km), dihaluskan Gaussian satu sel, lalu
   dinormalkan terhadap sel terberat. Kelas "tipis", "sedang", "tebal" bersifat RELATIF terhadap
   puncak endapan pada kejadian itu (bawaan ≥2 %, ≥15 %, ≥50 % dari maksimum), BUKAN ketebalan mm,
   karena massa erupsi tidak tersedia di VONA.
7. Waktu tiba per sel = waktu pengendapan partikel paling awal di sel itu (atau sel tetangganya).

Batasan: tidak memperhitungkan topografi, hujan (wet deposition), agregasi butir, erupsi berlanjut,
atau medan angin yang bervariasi secara horizontal. Hasil hanya untuk kesiapsiagaan, bukan peringatan.
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

import httpx
import numpy as np
from scipy import ndimage
from shapely.geometry import box, mapping
from shapely.ops import unary_union

from app.core.config import get_settings
from app.core.envelope import iso

log = logging.getLogger("sains.abu")

LABEL = "ESTIMASI — bukan informasi resmi PVMBG"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_ATTR = {
    "source": "Open-Meteo (open-meteo.com)",
    "license": "CC BY 4.0",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "url": "https://open-meteo.com",
}
# lapisan tekanan dan tinggi atmosfer standar (m) sebagai cadangan bila geopotential height kosong
LEVELS_HPA = (925, 850, 700, 600, 500, 400, 300, 250, 200)
STD_HEIGHT_M = {925: 760, 850: 1460, 700: 3010, 600: 4200, 500: 5570, 400: 7190, 300: 9160, 250: 10360,
                200: 11790}
KELAS = ("tipis", "sedang", "tebal")
KETERANGAN_KELAS = {
    "tipis": "Endapan relatif tipis dibanding area terberat pada estimasi ini",
    "sedang": "Endapan relatif sedang dibanding area terberat pada estimasi ini",
    "tebal": "Endapan relatif paling tebal pada estimasi ini",
}
M_PER_DEG_LAT = 110_540.0
M_PER_DEG_LNG_EQ = 111_320.0


class WindUnavailable(RuntimeError):
    """Data angin tidak bisa diambil; jangan pernah diganti data karangan."""


class VonaInvalid(ValueError):
    """VONA tidak memuat koordinat gunung atau waktu terbit."""


# ---------------------------------------------------------------- angin
@dataclass
class WindProfile:
    times: list[datetime]          # per jam, UTC
    heights_m: np.ndarray          # [T, K] tinggi lapisan (m dpl), naik menurut K
    u: np.ndarray                  # [T, K] komponen timur (m/s)
    v: np.ndarray                  # [T, K] komponen utara (m/s)
    fetched_at: datetime
    levels_hpa: tuple[int, ...] = LEVELS_HPA


class WindFetcher(Protocol):
    def __call__(self, lat: float, lng: float, start: datetime, hours: int) -> WindProfile: ...


def uv_from_speed_dir(speed: np.ndarray, direction_deg: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Arah meteorologis = arah ASAL angin (0 = dari utara)."""
    rad = np.deg2rad(direction_deg)
    return -speed * np.sin(rad), -speed * np.cos(rad)


def parse_open_meteo(payload: dict[str, Any], fetched_at: datetime) -> WindProfile:
    h = payload.get("hourly") or {}
    times_raw = h.get("time") or []
    if not times_raw:
        raise WindUnavailable("Respons Open-Meteo tidak memuat data per jam")
    times = [datetime.fromisoformat(t).replace(tzinfo=timezone.utc) for t in times_raw]
    levels, hs, us, vs = [], [], [], []
    for lvl in LEVELS_HPA:
        sp = h.get(f"wind_speed_{lvl}hPa")
        di = h.get(f"wind_direction_{lvl}hPa")
        if sp is None or di is None:
            continue
        sp_a = np.array([np.nan if x is None else x for x in sp], dtype=float)
        di_a = np.array([np.nan if x is None else x for x in di], dtype=float)
        if np.isnan(sp_a).any() or np.isnan(di_a).any():
            continue  # lapisan bolong dibuang, bukan diisi karangan
        gh = h.get(f"geopotential_height_{lvl}hPa")
        gh_a = np.array([np.nan if x is None else x for x in (gh or [None] * len(times))], dtype=float)
        gh_a = np.where(np.isnan(gh_a), STD_HEIGHT_M[lvl], gh_a)
        u, v = uv_from_speed_dir(sp_a, di_a)
        levels.append(lvl)
        hs.append(gh_a)
        us.append(u)
        vs.append(v)
    if len(levels) < 2:
        raise WindUnavailable("Data angin lapisan atas dari Open-Meteo tidak lengkap")
    heights = np.stack(hs, axis=1)
    order = np.argsort(heights.mean(axis=0))
    return WindProfile(times, heights[:, order], np.stack(us, axis=1)[:, order], np.stack(vs, axis=1)[:, order],
                       fetched_at, tuple(levels[i] for i in order))


@dataclass
class OpenMeteoFetcher:
    """Pengambil angin dari Open-Meteo (httpx, timeout pendek, cache di KV bila tersedia)."""
    base_url: str = OPEN_METEO_URL
    timeout_s: float = 5.0
    cache_ttl_s: int = 1800
    http: httpx.Client | None = None
    _memo: dict[str, tuple[float, dict]] = field(default_factory=dict)

    def __call__(self, lat: float, lng: float, start: datetime, hours: int) -> WindProfile:
        start_h = start.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
        end_h = start_h + timedelta(hours=hours + 1)
        vars_ = [f"{p}_{lvl}hPa" for lvl in LEVELS_HPA
                 for p in ("wind_speed", "wind_direction", "geopotential_height")]
        params = {
            "latitude": f"{lat:.3f}", "longitude": f"{lng:.3f}", "hourly": ",".join(vars_),
            "wind_speed_unit": "ms", "timezone": "GMT",
            "start_hour": start_h.strftime("%Y-%m-%dT%H:%M"), "end_hour": end_h.strftime("%Y-%m-%dT%H:%M"),
        }
        key = "sains:abu:angin:" + hashlib.sha1(json.dumps(params, sort_keys=True).encode()).hexdigest()
        cached = self._cache_get(key)
        if cached:
            return parse_open_meteo(cached["payload"], datetime.fromisoformat(cached["fetched_at"]))
        try:
            client = self.http or httpx.Client(timeout=self.timeout_s, headers={"User-Agent": "GethokTular/1.0"})
            try:
                resp = client.get(self.base_url, params=params)
            finally:
                if self.http is None:
                    client.close()
            resp.raise_for_status()
            payload = resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise WindUnavailable(f"Open-Meteo tidak dapat dihubungi: {exc}") from exc
        now = datetime.now(timezone.utc)
        prof = parse_open_meteo(payload, now)
        self._cache_put(key, {"payload": payload, "fetched_at": now.isoformat()})
        return prof

    def _cache_get(self, key: str) -> dict | None:
        try:
            from app.core.kv import get_kv
            raw = get_kv().get(key)
            if raw:
                return json.loads(raw)
        except Exception:  # noqa: BLE001 - KV mati tidak boleh menggagalkan estimasi
            hit = self._memo.get(key)
            if hit and hit[0] > datetime.now(timezone.utc).timestamp():
                return hit[1]
        return None

    def _cache_put(self, key: str, value: dict) -> None:
        try:
            from app.core.kv import get_kv
            get_kv().setex(key, self.cache_ttl_s, json.dumps(value))
        except Exception:  # noqa: BLE001
            self._memo[key] = (datetime.now(timezone.utc).timestamp() + self.cache_ttl_s, value)


def default_fetcher() -> OpenMeteoFetcher:
    st = get_settings()
    return OpenMeteoFetcher(base_url=getattr(st, "open_meteo_url", OPEN_METEO_URL),
                            timeout_s=float(getattr(st, "open_meteo_timeout_s", 5.0)),
                            cache_ttl_s=int(getattr(st, "open_meteo_cache_s", 1800)))


# ---------------------------------------------------------------- VONA
@dataclass
class Sumber:
    lat: float
    lng: float
    elevasi_m: float
    puncak_kolom_m_dpl: float
    sumber_tinggi: str
    catatan_tinggi: str
    waktu: datetime


_RE_ASL = re.compile(r"\(\s*([\d.,]+)\s*M\s*\)\s*above sea level", re.IGNORECASE)


def _num(x: Any) -> float:
    try:
        return float(x or 0)
    except (TypeError, ValueError):
        return 0.0


def sumber_dari_vona(vona: dict[str, Any], default_above_summit_m: float) -> Sumber:
    vi = vona.get("volcano_information") or {}
    lat, lng = vi.get("latitude"), vi.get("longitude")
    issued = vona.get("issued_utc")
    if lat is None or lng is None or not issued:
        raise VonaInvalid("VONA tidak memuat koordinat gunung atau waktu terbit")
    elev = _num(vi.get("elevation"))
    waktu = datetime.fromisoformat(str(issued).replace("Z", "+00:00"))
    if waktu.tzinfo is None:
        waktu = waktu.replace(tzinfo=timezone.utc)
    desc = " ".join(str(vona.get(k) or "") for k in ("description", "vch_other"))
    m = _RE_ASL.search(desc)
    vch_asl, vch_summit = _num(vona.get("vch_asl")), _num(vona.get("vch_summit"))
    if m and _num(m.group(1).replace(",", "")) > elev:
        top, src, note = _num(m.group(1).replace(",", "")), "deskripsi_vona", "Dari teks deskripsi VONA (m dpl)."
    elif vch_asl > elev:
        top, src, note = vch_asl, "vch_asl", "Dari kolom vch_asl VONA (m dpl)."
    elif vch_asl > 0:
        top, src, note = elev + vch_asl, "vch_asl_di_atas_puncak", "vch_asl dianggap tinggi di atas puncak."
    elif vch_summit > 0:
        top, src, note = elev + vch_summit, "vch_summit", "Dari kolom vch_summit VONA (di atas puncak)."
    else:
        top, src = elev + default_above_summit_m, "bawaan"
        note = (f"VONA tidak mencantumkan tinggi kolom abu; dipakai nilai bawaan {default_above_summit_m:.0f} m "
                "di atas puncak. Hasil sangat bergantung pada asumsi ini.")
    return Sumber(float(lat), float(lng), elev, float(top), src, note, waktu)


# ---------------------------------------------------------------- simulasi
@dataclass
class Parameter:
    jam: int = 6
    partikel: int = 4000
    dt_s: float = 120.0
    kecepatan_jatuh_m_s: tuple[float, ...] = (0.3, 1.0, 3.0)
    porsi_massa: tuple[float, ...] = (0.3, 0.4, 0.3)
    difusi_m2_s: float = 2000.0
    tanah_m_dpl: float = 300.0
    sel_m: float = 1000.0
    ambang: tuple[float, float, float] = (0.02, 0.15, 0.5)
    seed: int = 0

    @classmethod
    def dari_setting(cls, jam: int, seed: int) -> Parameter:
        st = get_settings()
        return cls(jam=jam, seed=seed,
                   partikel=int(getattr(st, "abu_particles", 4000)),
                   difusi_m2_s=float(getattr(st, "abu_diffusion_m2_s", 2000.0)),
                   tanah_m_dpl=float(getattr(st, "abu_ground_m", 300.0)),
                   sel_m=float(getattr(st, "abu_cell_m", 1000.0)))


@dataclass
class Jejak:
    """Hasil simulasi di grid lokal (meter, timur/utara dari kawah)."""
    sumber: Sumber
    x0: float
    y0: float
    sel_m: float
    rel: np.ndarray                # [ny, nx] massa relatif 0..1
    tiba_s: np.ndarray             # [ny, nx] waktu tiba (detik sejak erupsi), inf bila tidak ada
    fraksi_mengendap: float
    ambang: tuple[float, float, float]

    def ke_lnglat(self, x: float, y: float) -> tuple[float, float]:
        s = self.sumber
        return (s.lng + x / (M_PER_DEG_LNG_EQ * math.cos(math.radians(s.lat))), s.lat + y / M_PER_DEG_LAT)

    def ke_xy(self, lng: float, lat: float) -> tuple[float, float]:
        s = self.sumber
        return ((lng - s.lng) * M_PER_DEG_LNG_EQ * math.cos(math.radians(s.lat)), (lat - s.lat) * M_PER_DEG_LAT)

    def bbox(self) -> tuple[float, float, float, float]:
        ny, nx = self.rel.shape
        a = self.ke_lnglat(self.x0, self.y0)
        b = self.ke_lnglat(self.x0 + nx * self.sel_m, self.y0 + ny * self.sel_m)
        return (a[0], a[1], b[0], b[1])

    def kelas_di(self, x: float, y: float) -> tuple[str | None, float | None]:
        ix, iy = int((x - self.x0) // self.sel_m), int((y - self.y0) // self.sel_m)
        ny, nx = self.rel.shape
        if not (0 <= ix < nx and 0 <= iy < ny):
            return None, None
        r = float(self.rel[iy, ix])
        kelas = None
        for nama, amb in zip(KELAS, self.ambang, strict=True):
            if r >= amb:
                kelas = nama
        t = float(self.tiba_s[iy, ix])
        return kelas, (t if math.isfinite(t) else None)


def _profil_di(wind: WindProfile, idx: int, z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    hz = wind.heights_m[idx]
    return np.interp(z, hz, wind.u[idx]), np.interp(z, hz, wind.v[idx])


def simulasi(sumber: Sumber, wind: WindProfile, p: Parameter) -> Jejak:
    rng = np.random.default_rng(p.seed)
    n = p.partikel
    kolom = max(sumber.puncak_kolom_m_dpl - sumber.elevasi_m, 1.0)
    z = sumber.elevasi_m + kolom * rng.beta(4.0, 1.5, n)
    kelas_butir = rng.choice(len(p.kecepatan_jatuh_m_s), size=n, p=np.array(p.porsi_massa) / sum(p.porsi_massa))
    vs = np.array(p.kecepatan_jatuh_m_s)[kelas_butir]
    x = np.zeros(n)
    y = np.zeros(n)
    aktif = np.ones(n, dtype=bool)
    endap_x, endap_y, endap_t = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    offset_s = (sumber.waktu - wind.times[0]).total_seconds()
    sig = math.sqrt(2.0 * p.difusi_m2_s * p.dt_s)
    langkah = int(math.ceil(p.jam * 3600 / p.dt_s))
    nt = len(wind.times)
    for k in range(1, langkah + 1):
        t = k * p.dt_s
        idx = min(max(int((offset_s + t - p.dt_s / 2) // 3600), 0), nt - 1)
        a = np.flatnonzero(aktif)
        if a.size == 0:
            break
        u, v = _profil_di(wind, idx, z[a])
        x[a] += u * p.dt_s + rng.normal(0.0, sig, a.size)
        y[a] += v * p.dt_s + rng.normal(0.0, sig, a.size)
        z[a] -= vs[a] * p.dt_s
        jatuh = a[z[a] <= p.tanah_m_dpl]
        if jatuh.size:
            endap_x[jatuh], endap_y[jatuh], endap_t[jatuh] = x[jatuh], y[jatuh], t
            aktif[jatuh] = False

    ok = ~np.isnan(endap_t)
    fraksi = float(ok.mean())
    if not ok.any():
        kosong = np.zeros((1, 1))
        return Jejak(sumber, -p.sel_m / 2, -p.sel_m / 2, p.sel_m, kosong, np.full((1, 1), np.inf), 0.0, p.ambang)
    ex, ey, et = endap_x[ok], endap_y[ok], endap_t[ok]
    pad = 3 * p.sel_m
    x0 = math.floor((ex.min() - pad) / p.sel_m) * p.sel_m
    y0 = math.floor((ey.min() - pad) / p.sel_m) * p.sel_m
    nx = int(math.ceil((ex.max() + pad - x0) / p.sel_m))
    ny = int(math.ceil((ey.max() + pad - y0) / p.sel_m))
    ix = ((ex - x0) // p.sel_m).astype(int)
    iy = ((ey - y0) // p.sel_m).astype(int)
    massa = np.zeros((ny, nx))
    np.add.at(massa, (iy, ix), 1.0)
    massa = ndimage.gaussian_filter(massa, sigma=1.0, mode="constant")
    rel = massa / massa.max()
    tiba = np.full((ny, nx), np.inf)
    np.minimum.at(tiba, (iy, ix), et)
    tiba = ndimage.minimum_filter(tiba, size=3, mode="constant", cval=np.inf)
    tiba = np.where(rel >= p.ambang[0], tiba, np.inf)
    return Jejak(sumber, x0, y0, p.sel_m, rel, tiba, fraksi, p.ambang)


# ---------------------------------------------------------------- keluaran
def footprint_geojson(j: Jejak) -> dict[str, Any]:
    """Pita kelas eksklusif (tipis tidak tumpang tindih dengan sedang/tebal)."""
    union = []
    ny, nx = j.rel.shape
    for amb in j.ambang:
        kotak = []
        for iy, ix in zip(*np.nonzero(j.rel >= amb), strict=True):
            a = j.ke_lnglat(j.x0 + ix * j.sel_m, j.y0 + iy * j.sel_m)
            b = j.ke_lnglat(j.x0 + (ix + 1) * j.sel_m, j.y0 + (iy + 1) * j.sel_m)
            kotak.append(box(a[0], a[1], b[0], b[1]))
        union.append(unary_union(kotak) if kotak else None)
    fitur = []
    for i, nama in enumerate(KELAS):
        g = union[i]
        if g is None or g.is_empty:
            continue
        if i + 1 < len(union) and union[i + 1] is not None:
            g = g.difference(union[i + 1])
        if g.is_empty:
            continue
        g = g.simplify(0.0005, preserve_topology=True)
        tiba = j.tiba_s[(j.rel >= j.ambang[i]) & np.isfinite(j.tiba_s)]
        fitur.append({
            "type": "Feature",
            "geometry": json.loads(json.dumps(mapping(g))),
            "properties": {"kelas": nama, "ambang_relatif": j.ambang[i], "keterangan": KETERANGAN_KELAS[nama],
                           "tiba_paling_awal_jam": round(float(tiba.min()) / 3600, 2) if tiba.size else None,
                           "label": LABEL},
        })
    return {"type": "FeatureCollection", "features": fitur}


ARAH = ("utara", "timur laut", "timur", "tenggara", "selatan", "barat daya", "barat", "barat laut")


def arah_mata_angin(dx: float, dy: float) -> str:
    deg = (math.degrees(math.atan2(dx, dy)) + 360) % 360
    return ARAH[int((deg + 22.5) // 45) % 8]


@dataclass
class Kecamatan:
    id: str
    nama: str
    kabupaten: str | None
    lat: float
    lng: float


def kecamatan_terdampak(j: Jejak, daftar: list[Kecamatan]) -> list[dict[str, Any]]:
    out = []
    for k in daftar:
        x, y = j.ke_xy(k.lng, k.lat)
        kelas, t = j.kelas_di(x, y)
        if kelas is None:
            continue
        out.append({
            "id": k.id, "nama": k.nama, "kabupaten": k.kabupaten, "kelas": kelas,
            "perkiraan_tiba_jam": round(t / 3600, 2) if t is not None else None,
            "perkiraan_tiba_utc": iso(j.sumber.waktu + timedelta(seconds=t)) if t is not None else None,
            "jarak_km": round(math.hypot(x, y) / 1000, 1), "arah_dari_gunung": arah_mata_angin(x, y),
        })
    rank = {n: i for i, n in enumerate(KELAS)}
    out.sort(key=lambda d: (d["perkiraan_tiba_jam"] if d["perkiraan_tiba_jam"] is not None else 1e9,
                            -rank[d["kelas"]], d["nama"]))
    return out


def seed_dari(vona: dict[str, Any]) -> int:
    key = f"{vona.get('noticenumber')}|{vona.get('uuid')}|{vona.get('issued_utc')}"
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16)


CATATAN_MODEL = [
    "Model partikel Lagrangian (puff Gaussian) dengan adveksi angin Open-Meteo, difusi horizontal, dan kecepatan "
    "jatuh tetap per kelas butir.",
    "Kelas tipis/sedang/tebal relatif terhadap endapan terberat pada estimasi ini, bukan ketebalan dalam mm.",
    "Angin dari satu titik (lokasi gunung), dianggap seragam secara horizontal; topografi dan hujan diabaikan.",
    "Erupsi dianggap satu kali pelepasan pada waktu terbit VONA.",
    "Estimasi ini tidak menyatakan atau memprediksi status/level gunung api; rujuk MAGMA Indonesia (PVMBG).",
]


def ringkas_vona(v: dict[str, Any]) -> dict[str, Any]:
    vi = v.get("volcano_information") or {}
    return {
        "noticenumber": v.get("noticenumber"), "uuid": v.get("uuid"), "gunung": v.get("volcano") or vi.get("name"),
        "kode_gunung": v.get("code_id") or vi.get("code"), "issued_utc": v.get("issued_utc"), "vas": v.get("vas"),
        "deskripsi": v.get("description"), "magma_url": (v.get("share") or {}).get("url"),
    }


def susun_hasil(vona: dict[str, Any], j: Jejak, wind: WindProfile, p: Parameter,
                kecamatan: list[dict[str, Any]], now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    s = j.sumber
    peringatan = []
    if s.sumber_tinggi == "bawaan":
        peringatan.append(s.catatan_tinggi)
    umur_jam = (now - s.waktu).total_seconds() / 3600
    if umur_jam > p.jam:
        peringatan.append(f"VONA terbit {umur_jam:.0f} jam lalu; estimasi ini bersifat historis untuk kejadian "
                          "tersebut, bukan kondisi sekarang.")
    return {
        "label": LABEL,
        "vona": ringkas_vona(vona),
        "kolom_abu": {"puncak_m_dpl": round(s.puncak_kolom_m_dpl), "elevasi_kawah_m": round(s.elevasi_m),
                      "sumber": s.sumber_tinggi, "catatan": s.catatan_tinggi},
        "waktu_mulai_utc": iso(s.waktu), "waktu_akhir_utc": iso(s.waktu + timedelta(hours=p.jam)),
        "jam": p.jam,
        "angin": {"sumber": OPEN_METEO_ATTR["source"], "lisensi": OPEN_METEO_ATTR["license"],
                  "lapisan_hpa": list(wind.levels_hpa), "diambil_pada": iso(wind.fetched_at)},
        "parameter": {"partikel": p.partikel, "kecepatan_jatuh_m_s": list(p.kecepatan_jatuh_m_s),
                      "porsi_massa": list(p.porsi_massa), "difusi_m2_s": p.difusi_m2_s,
                      "tanah_m_dpl": p.tanah_m_dpl, "ukuran_sel_m": p.sel_m,
                      "ambang_kelas_relatif": dict(zip(KELAS, p.ambang, strict=True))},
        "fraksi_massa_mengendap": round(j.fraksi_mengendap, 3),
        "footprint": footprint_geojson(j),
        "kecamatan": kecamatan,
        "catatan": CATATAN_MODEL,
        "peringatan": peringatan,
    }
