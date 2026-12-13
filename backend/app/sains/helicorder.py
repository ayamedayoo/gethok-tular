"""Pembaca gambar helicorder MAGMA dengan computer vision sederhana (numpy + Pillow).

Alur:
1. Gambar drum seismogram diubah menjadi peta "tinta" (255 - min(R, G, B)), lalu dibinerkan (Otsu).
2. Garis jejak horizontal dideteksi dari profil tinta per baris piksel: periode antarbaris dari
   autokorelasi, puncak yang sejajar kisi periode dan cukup panjang dianggap satu baris waktu.
3. Untuk setiap baris, amplitudo per kolom = jarak piksel tinta terjauh yang tersambung dengan garis
   dasar (flood fill vertikal), sehingga coretan baris tetangga tidak ikut terhitung.
4. Semua baris disambung menjadi satu deret waktu, lalu sinyal dicari dengan pemicu STA/LTA
   (LTA dibekukan selama pemicu aktif).

Keluaran hanya hitungan sinyal dari gambar. Modul ini TIDAK pernah menurunkan atau menyiratkan
status/level gunung api (aturan Teknis 8.3) dan bukan klasifikasi gempa resmi PVMBG.
"""
from __future__ import annotations

import io
import json
import logging
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

import httpx
import numpy as np
from PIL import Image, ImageSequence, UnidentifiedImageError

log = logging.getLogger("sains.helicorder")

LABEL = "Jumlah sinyal terdeteksi otomatis dari gambar helicorder — bukan klasifikasi gempa resmi PVMBG"
CATATAN_HEURISTIK = ("Kelas durasi (pendek/panjang) adalah heuristik dari lebar sinyal pada gambar, "
                     "bukan jenis gempa.")
CATATAN_WAKTU = "Waktu dihitung relatif terhadap awal baris pertama gambar (menit ke-0)."
PESAN_FIXTURE = "helicorder belum tersedia di mode fixture"

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 30_000_000
TTL_DETAIL_S = 180  # gambar penuh dirender ulang tiap beberapa menit (dokumentasi MAGMA)
TTL_S = 600                     # helicorder diperbarui per beberapa menit; 10 menit cukup hemat kuota
IMAGE_TYPES = {"image/png": "png", "image/jpeg": "jpeg", "image/jpg": "jpeg", "image/gif": "gif"}
MAGIC = {"png": (b"\x89PNG\r\n\x1a\n",), "jpeg": (b"\xff\xd8\xff",), "gif": (b"GIF87a", b"GIF89a")}
_SCNL_RX = re.compile(r"^[A-Za-z0-9_.:\-]{1,64}$")
_IMG_EXT = (".png", ".jpg", ".jpeg", ".gif")
_URL_KEYS = ("url", "urls", "image", "image_url", "img", "helicorder", "file", "thumbnail", "src", "link")


class HelicorderError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


@dataclass(frozen=True)
class Parameter:
    menit_per_baris: float = 30.0       # rentang waktu satu baris jejak
    sta_detik: float = 10.0             # jendela rata-rata pendek
    lta_detik: float = 120.0            # jendela rata-rata panjang (sebelum jendela STA)
    ambang_on: float = 2.5              # STA/LTA untuk memicu
    ambang_off: float = 1.5             # STA/LTA untuk mengakhiri
    min_durasi_detik: float = 5.0
    gabung_jeda_detik: float = 10.0     # dua sinyal berjarak lebih pendek dari ini digabung
    min_amp_px: float = 3.0             # puncak minimal di atas amplitudo derau median
    batas_panjang_detik: float = 60.0   # heuristik kelas durasi
    toleransi_pusat_px: int = 3         # jarak maksimum tinta dari garis dasar agar dianggap jejak
    titik_jejak: int = 600              # jumlah titik maksimum array "jejak"

    def cek(self) -> None:
        if not 1 <= self.menit_per_baris <= 240:
            raise HelicorderError(422, "parameter", "menit_per_baris harus 1–240.")
        if not 0 < self.sta_detik < self.lta_detik:
            raise HelicorderError(422, "parameter", "sta_detik harus > 0 dan < lta_detik.")
        if not self.ambang_on > self.ambang_off > 0:
            raise HelicorderError(422, "parameter", "ambang_on harus > ambang_off > 0.")


# ======================= validasi gambar =======================
def sniff(data: bytes) -> str | None:
    for kind, sigs in MAGIC.items():
        if any(data.startswith(s) for s in sigs):
            return kind
    return None


def muat_gambar(data: bytes) -> Image.Image:
    """Validasi ukuran, tanda tangan berkas, dan isi (Pillow verify). Kembalikan RGB."""
    if len(data) > MAX_BYTES:
        raise HelicorderError(413, "too_large", "Gambar lebih dari 5 MB.")
    if not sniff(data):
        raise HelicorderError(415, "type", "Gambar harus PNG, JPEG, atau GIF.")
    try:
        with Image.open(io.BytesIO(data)) as probe:
            probe.verify()
        img = Image.open(io.BytesIO(data))
        if img.width * img.height > MAX_PIXELS:
            raise HelicorderError(413, "too_large", "Resolusi gambar terlalu besar.")
        if getattr(img, "is_animated", False):
            img = next(ImageSequence.Iterator(img))
        img = img.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise HelicorderError(415, "type", "Berkas bukan gambar yang valid.") from exc
    if img.width < 50 or img.height < 30:
        raise HelicorderError(422, "too_small", "Gambar terlalu kecil untuk dianalisis.")
    return img


# ======================= computer vision =======================
def peta_tinta(img: Image.Image) -> np.ndarray:
    """0 = kertas putih, 255 = tinta pekat. Garis berwarna (merah/biru) juga terhitung tinta."""
    rgb = np.asarray(img.convert("RGB"), dtype=np.int16)
    return (255 - rgb.min(axis=2)).astype(np.uint8)


def ambang_otsu(values: np.ndarray) -> int:
    hist = np.bincount(values.ravel(), minlength=256).astype(np.float64)
    total = hist.sum()
    w0 = np.cumsum(hist)
    mu = np.cumsum(hist * np.arange(256))
    w1 = total - w0
    with np.errstate(divide="ignore", invalid="ignore"):
        between = (mu[-1] * w0 / total - mu) ** 2 / (w0 * w1)
    between[~np.isfinite(between)] = 0
    return int(np.argmax(between))


def binerkan(img: Image.Image) -> np.ndarray:
    ink = peta_tinta(img)
    return ink > max(ambang_otsu(ink), 40)


def _halus(x: np.ndarray, k: int = 3) -> np.ndarray:
    return np.convolve(x, np.ones(k) / k, mode="same")


def periode_baris(profil: np.ndarray) -> float | None:
    """Jarak antarbaris (piksel) dari puncak autokorelasi pertama profil tinta per baris."""
    p = profil - profil.mean()
    if not np.any(p):
        return None
    ac = np.correlate(p, p, mode="full")[len(p) - 1:]
    neg = np.nonzero(ac < 0)[0]
    if len(neg) == 0:
        return None
    start, stop = int(neg[0]), len(p) // 2
    if stop <= start + 1:
        return None
    return float(start + int(np.argmax(ac[start:stop])))


def _cakupan(b: np.ndarray, y: int, tol: int) -> np.ndarray:
    """Kolom yang memiliki tinta dalam ±tol piksel dari baris y."""
    return b[max(0, y - tol):y + tol + 1].any(axis=0)


def deteksi_baris(b: np.ndarray, tol: int = 3) -> tuple[list[int], list[int], float]:
    """Kembalikan (y garis dasar, indeks baris waktu, periode). Indeks memperhitungkan baris kosong."""
    h, w = b.shape
    prof = _halus(b.sum(axis=1).astype(np.float64))
    period = periode_baris(prof)
    if period is None or period < 6:
        period = float(h)
    win = max(2, int(period * 0.4))
    tinggi = np.percentile(prof, 99)
    kandidat = []
    for y in range(h):
        lo, hi = max(0, y - win), min(h, y + win + 1)
        if prof[y] > 0 and prof[y] == prof[lo:hi].max() and prof[y] >= 0.2 * tinggi:
            if not kandidat or y - kandidat[-1] > win:
                cov = _cakupan(b, y, tol).mean()
                if cov >= 0.2:
                    kandidat.append(y)
    if not kandidat:
        return [], [], period
    # sejajarkan ke kisi periode, berjangkar pada baris dengan cakupan terluas
    cov = [_cakupan(b, y, tol).mean() for y in kandidat]
    jangkar = kandidat[int(np.argmax(cov))]
    ys, idx = [], []
    for y in kandidat:
        k = (y - jangkar) / period
        if abs(k - round(k)) <= 0.25 or len(kandidat) == 1:
            ys.append(y)
            idx.append(round(k))
    k0 = min(idx)
    return ys, [k - k0 for k in idx], period


def rentang_plot(b: np.ndarray, ys: list[int], tol: int) -> tuple[int, int]:
    """Rentang kolom area jejak: kolom yang tertutup tinta pada >=50% baris, run terpanjang."""
    cov = np.mean([_cakupan(b, y, tol) for y in ys], axis=0) >= 0.5
    # tutup celah kecil (<=3 px)
    gaps = cov.copy()
    for s in range(1, 4):
        gaps[:-s] |= cov[s:] & cov[:-s]
    best, cur, best_rng = 0, 0, (0, b.shape[1])
    start = 0
    for x, v in enumerate(gaps):
        if v:
            if cur == 0:
                start = x
            cur += 1
            if cur > best:
                best, best_rng = cur, (start, x + 1)
        else:
            cur = 0
    return best_rng


def amplitudo_baris(b: np.ndarray, y: int, half: int, x0: int, x1: int, tol: int) -> np.ndarray:
    """Amplitudo (px) per kolom: jarak tinta terjauh yang tersambung ke garis dasar. NaN = tak ada jejak."""
    top, bot = max(0, y - half), min(b.shape[0], y + half + 1)
    band = b[top:bot, x0:x1]
    c = y - top
    rows = np.arange(band.shape[0])[:, None]
    m = band & (np.abs(rows - c) <= tol)
    for _ in range(band.shape[0]):
        g = m.copy()
        g[1:] |= m[:-1]
        g[:-1] |= m[1:]
        g[2:] |= m[:-2]       # izinkan celah 1 px (garis antialias/pindaian)
        g[:-2] |= m[2:]
        g &= band
        if np.array_equal(g, m):
            break
        m = g
    has = m.any(axis=0)
    dist = np.where(m, np.abs(rows - c), -1).max(axis=0).astype(np.float64)
    dist[~has] = np.nan
    return dist


def _sta_lta_trigger(env: np.ndarray, valid: np.ndarray, ns: int, nl: int, on: float, off: float,
                     lantai: float) -> list[tuple[int, int, int]]:
    """Kembalikan daftar (indeks_on, indeks_off, indeks_lta_beku)."""
    n = len(env)
    cs = np.concatenate([[0.0], np.cumsum(env)])
    i = np.arange(n)
    s0 = np.maximum(i + 1 - ns, 0)
    sta = (cs[i + 1] - cs[s0]) / (i + 1 - s0)
    l0 = np.maximum(s0 - nl, 0)
    cnt = s0 - l0
    med = float(np.median(env))
    with np.errstate(divide="ignore", invalid="ignore"):
        lta = np.where(cnt >= 2 * ns, (cs[s0] - cs[l0]) / np.maximum(cnt, 1), med)
    lta = np.maximum(lta, lantai)
    out, aktif, mulai, beku = [], False, 0, lantai
    for j in range(n):
        if not aktif:
            if valid[j] and sta[j] / lta[j] > on:
                aktif, mulai, beku = True, j, lta[j]
        elif sta[j] / beku < off or not valid[j]:
            out.append((mulai, j, beku))
            aktif = False
    if aktif:
        out.append((mulai, n - 1, beku))
    return out


def deteksi_sinyal(env_px: np.ndarray, dt: float, p: Parameter) -> list[dict[str, Any]]:
    """STA/LTA pada deret amplitudo (px). Kembalikan sinyal dalam indeks sampel."""
    valid = np.isfinite(env_px)
    if not valid.any():
        return []
    derau = float(np.nanmedian(env_px))
    env = np.where(valid, env_px, derau) + 1.0      # +1 agar garis diam tidak bernilai nol
    ns = max(1, round(p.sta_detik / dt))
    nl = max(ns + 1, round(p.lta_detik / dt))
    trig = _sta_lta_trigger(env, valid, ns, nl, p.ambang_on, p.ambang_off, lantai=max(2.0, derau + 1.0))
    sinyal = []
    for a, z, beku in trig:
        batas = p.ambang_off * beku
        lo = a
        while lo > max(0, a - ns) and env[lo - 1] > batas:
            lo -= 1
        hi = z
        while hi > lo and env[hi] <= batas:
            hi -= 1
        sinyal.append([lo, hi])
    # gabung sinyal yang berdekatan
    gab: list[list[int]] = []
    jeda = round(p.gabung_jeda_detik / dt)
    for s in sinyal:
        if gab and s[0] - gab[-1][1] <= jeda:
            gab[-1][1] = max(gab[-1][1], s[1])
        else:
            gab.append(s)
    out = []
    for lo, hi in gab:
        dur = (hi - lo + 1) * dt
        puncak = float(np.nanmax(env_px[lo:hi + 1])) if valid[lo:hi + 1].any() else 0.0
        if dur < p.min_durasi_detik or puncak - derau < p.min_amp_px:
            continue
        out.append({"lo": lo, "hi": hi, "durasi_detik": dur, "puncak_px": puncak})
    return out


def deteksi_kerapatan(b: np.ndarray, ys: list[int], idx: list[int], half: int, x0: int, x1: int,
                      dt: float, p: Parameter) -> list[dict[str, Any]]:
    """Detektor kedua untuk helicorder nyata yang ramai derau.

    Pada gambar Winston asli, derau latar sering sudah memenuhi pita baris sehingga amplitudo
    jejak jenuh dan STA/LTA tidak memicu. Kerapatan tinta per kolom (piksel tinta dalam pita)
    tetap naik saat ada peristiwa. Ambang dihitung relatif ke garis dasar median bergerak ±5 menit
    tiap baris (median + 3·MAD), dan minimal 1,4× garis dasar.
    """
    from scipy import ndimage

    lebar = x1 - x0
    tinggi = 2 * half + 1
    win = max(15, int(round(300 / dt)) | 1)
    out = []
    for y, k in zip(ys, idx, strict=True):
        d = b[max(0, y - half):y + half + 1, x0:x1].sum(axis=0).astype(np.float64)
        if not d.any():
            continue
        # Lantai garis dasar = median kolom bertinta pada baris ini, agar tepi celah data
        # (stasiun mulai/berhenti mengirim di tengah baris) tidak terbaca sebagai peristiwa.
        base = np.maximum(ndimage.median_filter(d, size=win, mode="nearest"), float(np.median(d[d > 0])))
        mad = ndimage.median_filter(np.abs(d - base), size=win, mode="nearest") * 1.4826
        sm = ndimage.uniform_filter1d(d, 5)
        ambang = np.maximum(np.minimum(base + 3 * mad + 2, 0.8 * tinggi), 1.4 * base)
        on = ndimage.binary_closing(sm > ambang, iterations=3)
        lab, n = ndimage.label(on)
        for j in range(1, n + 1):
            cols = np.where(lab == j)[0]
            if len(cols) * dt < max(p.min_durasi_detik, 12.0):
                continue
            out.append({"lo": k * lebar + int(cols[0]), "hi": k * lebar + int(cols[-1]),
                        "durasi_detik": len(cols) * dt, "puncak_px": None})
    return out


def _gabung(a: list[dict[str, Any]], b: list[dict[str, Any]], jeda: int) -> list[dict[str, Any]]:
    semua = sorted(a + b, key=lambda s: s["lo"])
    gab: list[dict[str, Any]] = []
    for s in semua:
        if gab and s["lo"] - gab[-1]["hi"] <= jeda:
            g = gab[-1]
            g["hi"] = max(g["hi"], s["hi"])
            g["metode"] = sorted(set(g["metode"]) | set(s["metode"]))
        else:
            gab.append({**s, "metode": list(s["metode"])})
    return gab


def _jejak(env: np.ndarray, dt: float, n_titik: int) -> dict[str, list]:
    n = len(env)
    bins = max(1, math.ceil(n / max(1, n_titik)))
    t, a = [], []
    for s in range(0, n, bins):
        seg = env[s:s + bins]
        t.append(round((s + len(seg) / 2) * dt / 60, 2))
        a.append(round(float(np.nanmax(seg)), 1) if np.isfinite(seg).any() else None)
    return {"t_menit": t, "amplitudo_px": a}


def analisis_gambar(img: Image.Image, p: Parameter | None = None) -> dict[str, Any]:
    """Pipeline lengkap gambar -> ringkasan sinyal. Tanpa status/level gunung api."""
    p = p or Parameter()
    p.cek()
    b = binerkan(img)
    tol = p.toleransi_pusat_px
    ys, idx, period = deteksi_baris(b, tol)
    if not ys:
        raise HelicorderError(422, "no_trace", "Garis jejak helicorder tidak ditemukan pada gambar "
                                               "(stasiun mungkin sedang tidak mengirim data).")
    x0, x1 = rentang_plot(b, ys, tol)
    lebar = x1 - x0
    if lebar < 20:
        raise HelicorderError(422, "no_trace", "Jejak helicorder kosong atau terlalu sempit "
                                               "(stasiun mungkin sedang tidak mengirim data).")
    half = max(2, int(period / 2)) if len(ys) > 1 else max(2, b.shape[0] // 2)
    n_baris = max(idx) + 1
    env = np.full(n_baris * lebar, np.nan)
    amp_per_baris = {}
    for y, k in zip(ys, idx, strict=True):
        a = amplitudo_baris(b, y, half, x0, x1, tol)
        env[k * lebar:(k + 1) * lebar] = a
        amp_per_baris[k] = a
    dt = p.menit_per_baris * 60.0 / lebar
    raw = [{**s, "metode": ["sta_lta"]} for s in deteksi_sinyal(env, dt, p)]
    raw2 = [{**s, "metode": ["kerapatan"]} for s in deteksi_kerapatan(b, ys, idx, half, x0, x1, dt, p)]
    raw = _gabung(raw, raw2, round(p.gabung_jeda_detik / dt))
    derau = float(np.nanmedian(env))

    events = []
    for s in raw:
        mulai = s["lo"] * dt
        seg = env[s["lo"]:s["hi"] + 1]
        puncak = float(np.nanmax(seg)) if np.isfinite(seg).any() else 0.0
        dur = (s["hi"] - s["lo"] + 1) * dt
        events.append({
            "mulai_menit": round(mulai / 60, 2),
            "selesai_menit": round((s["hi"] + 1) * dt / 60, 2),
            "durasi_detik": round(dur, 1),
            "baris": int(s["lo"] // lebar),
            "amplitudo_maks_px": round(puncak, 1),
            "amplitudo_relatif": round(min(1.0, puncak / half), 3),
            "metode": s["metode"],
            "kelas_durasi_heuristik": "pendek" if dur < p.batas_panjang_detik else "panjang",
        })
    total_detik = n_baris * p.menit_per_baris * 60
    n_jam = max(1, math.ceil(total_detik / 3600))
    per_jam = [0] * n_jam
    for e in events:
        per_jam[min(n_jam - 1, int(e["mulai_menit"] * 60 // 3600))] += 1
    return {
        "label": LABEL,
        "jumlah_sinyal": len(events),
        "per_jam": [{"jam_ke": i, "jumlah": n} for i, n in enumerate(per_jam)],
        "sinyal": events,
        "jejak": _jejak(env, dt, p.titik_jejak),
        "meta": {
            "lebar_px": img.width, "tinggi_px": img.height, "jumlah_baris": n_baris,
            "baris_terdeteksi": len(ys), "jarak_baris_px": round(period, 1),
            "area_plot_x": [int(x0), int(x1)], "detik_per_px": round(dt, 3),
            "durasi_gambar_menit": round(total_detik / 60, 1),
            "amplitudo_derau_median_px": round(derau, 2) if math.isfinite(derau) else None,
            "parameter": asdict(p),
        },
        "catatan": [CATATAN_WAKTU, CATATAN_HEURISTIK,
                    "Hasil otomatis dari citra; bukan informasi tingkat aktivitas gunung api."],
    }


def analisis_bytes(data: bytes, p: Parameter | None = None) -> dict[str, Any]:
    return analisis_gambar(muat_gambar(data), p)


# ======================= sisi klien MAGMA =======================
def _dicts(obj: Any):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _dicts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _dicts(v)


def _kode_gunung(d: dict) -> set[str]:
    out = set()
    for k in ("volcano_code", "code", "ga_code", "kode", "volcano", "gunung_api"):
        v = d.get(k)
        if isinstance(v, str):
            out.add(v.upper())
        elif isinstance(v, dict):
            for kk in ("code", "ga_code", "volcano_code"):
                if isinstance(v.get(kk), str):
                    out.add(v[kk].upper())
    return out


def scnl_entri(d: dict) -> str | None:
    for k in ("scnl", "id", "channel_id", "code_scnl", "kode_scnl"):
        v = d.get(k)
        if isinstance(v, str) and _SCNL_RX.match(v):
            return v
    return None


def cari_entri(payload: Any, volcano: str, scnl: str | None = None) -> dict | None:
    """Cari entri helicorder untuk kode gunung (atau SCNL tertentu) pada bentuk respons apa pun."""
    volcano = volcano.upper()
    for d in _dicts(payload):
        s = scnl_entri(d)
        if scnl:
            if s == scnl:
                return d
        elif s and (volcano in _kode_gunung(d) or s.upper().startswith(volcano)):
            return d
    return None


def _url_gambar_sah(url: str) -> bool:
    u = urlparse(url)
    host = (u.hostname or "").lower()
    return u.scheme == "https" and (host == "esdm.go.id" or host.endswith(".esdm.go.id"))


def cari_url_gambar(obj: Any) -> str | None:
    """Cari URL gambar pada payload dengan bentuk tak pasti (kunci url/image/… atau akhiran gambar)."""
    kandidat: list[tuple[int, str]] = []

    def walk(o: Any, key: str = "") -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, str(k).lower())
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
        elif isinstance(o, str) and o.startswith("https://") and _url_gambar_sah(o):
            path = urlparse(o).path.lower()
            if path.endswith(_IMG_EXT):
                kandidat.append((0, o))
            elif any(h in key for h in _URL_KEYS):
                kandidat.append((1, o))

    walk(obj)
    return sorted(kandidat, key=lambda x: x[0])[0][1] if kandidat else None


def waktu_sumber(obj: Any) -> str | None:
    for d in _dicts(obj):
        for k in ("captured_at", "updated_at", "datetime", "date", "time", "created_at"):
            v = d.get(k)
            if isinstance(v, str) and v:
                return v
    return None


def unduh_gambar(client: Any, url: str, http: httpx.Client | None = None) -> bytes:
    """Unduh gambar helicorder (host *.esdm.go.id, https, maks 5 MB, content-type gambar)."""
    if not _url_gambar_sah(url):
        raise HelicorderError(502, "bad_source", "URL gambar helicorder di luar domain MAGMA.")
    if client.quota:
        client.quota.acquire("helicorder_image", 2)
    own = http is None and client.http is None
    h = http or client.http or httpx.Client(timeout=20, headers={"User-Agent": "GethokTular/1.0"})
    try:
        with h.stream("GET", url, headers={"Accept": "image/png,image/jpeg,image/gif"},
                      follow_redirects=False) as resp:
            if resp.status_code != 200:
                raise HelicorderError(502, "upstream", f"Gambar helicorder tidak bisa diunduh ({resp.status_code}).")
            ctype = resp.headers.get("content-type", "").split(";")[0].strip().lower()
            if ctype not in IMAGE_TYPES:
                raise HelicorderError(502, "upstream", f"Tipe konten gambar tak terduga: {ctype or '-'}.")
            cl = resp.headers.get("content-length")
            if cl and cl.isdigit() and int(cl) > MAX_BYTES:
                raise HelicorderError(502, "upstream", "Gambar helicorder lebih dari 5 MB.")
            buf = bytearray()
            for chunk in resp.iter_bytes():
                buf += chunk
                if len(buf) > MAX_BYTES:
                    raise HelicorderError(502, "upstream", "Gambar helicorder lebih dari 5 MB.")
            return bytes(buf)
    finally:
        if own:
            h.close()


def _gambar_fixture(fixtures_dir: Path, scnl: str, url: str | None) -> bytes | None:
    d = fixtures_dir / "helicorder_img"
    names = [Path(urlparse(url).path).name] if url else []
    safe = re.sub(r"[^A-Za-z0-9_.\-]", "_", scnl)
    names += [safe + ext for ext in _IMG_EXT]
    for n in names:
        f = d / n
        if n and f.is_file() and f.resolve().parent == d.resolve():
            return f.read_bytes()
    return None


def ambil_dan_analisis(client: Any, volcano: str, scnl: str | None = None, p: Parameter | None = None,
                       http: httpx.Client | None = None, kv: Any = None) -> tuple[dict[str, Any], Any]:
    """Ambil daftar/detail helicorder lewat MagmaClient (whitelist + kuota + cache), unduh, analisis.

    Kembalikan (data, MagmaResult terakhir) untuk atribusi.
    """
    from app.magma.client import MagmaUnavailable
    from app.magma.quota import QuotaBlocked

    p = p or Parameter()
    p.cek()
    fixture = client.mode == "fixture"
    try:
        # Dokumentasi resmi: daftar berhalaman (page mulai 0, size bawaan 10) dan bisa disaring volcano_code.
        lst = client.get("/api/v2/volcano/helicorder", {"volcano_code": volcano.upper(), "size": 50},
                         ttl_s=TTL_S)
        entri = cari_entri(lst.payload, volcano, scnl)
        if entri is None:
            raise HelicorderError(404, "not_found", "Helicorder untuk gunung api ini tidak ditemukan di MAGMA.")
        kode = scnl_entri(entri) or ""
        stasiun = [k for e in _dicts(lst.payload) if _kode_gunung(e) & {volcano.upper()} and (k := scnl_entri(e))]
        # Daftar hanya memuat gambar kecil (size=thumb); gambar penuh untuk CV ada di detail (size=full).
        # Gambar dirender ulang tiap beberapa menit, jadi detail di-cache singkat.
        src = lst
        url = None
        if kode:
            det = client.get(f"/api/v2/volcano/helicorder/{quote(kode, safe=':._-')}/detail", ttl_s=TTL_DETAIL_S)
            url, src = cari_url_gambar(det.payload), det
            if isinstance(det.payload, dict):
                entri = det.payload.get("data", det.payload) if isinstance(det.payload.get("data"), dict) else entri
        url = url or cari_url_gambar(entri)
        if fixture:
            data = _gambar_fixture(client.fixtures_dir, kode, url) if client.fixtures_dir else None
            if data is None:
                raise HelicorderError(503, "fixture", PESAN_FIXTURE)
        else:
            if url is None:
                raise HelicorderError(502, "upstream", "Respons MAGMA tidak memuat URL gambar helicorder.")
            ck = f"sains:heli:{url}:{json.dumps(asdict(p), sort_keys=True)}"
            if kv is not None and (hit := kv.get(ck)):
                return json.loads(hit), src
            data = unduh_gambar(client, url, http)
    except MagmaUnavailable as exc:
        if fixture:
            raise HelicorderError(503, "fixture", PESAN_FIXTURE) from exc
        raise HelicorderError(503, "magma_unavailable", "Data helicorder MAGMA sedang tidak tersedia.") from exc
    except QuotaBlocked as exc:
        raise HelicorderError(503, "quota", "Kuota MAGMA sedang dijaga; coba lagi nanti.") from exc
    except httpx.HTTPError as exc:
        raise HelicorderError(502, "upstream", "Gambar helicorder gagal diunduh.") from exc

    hasil = analisis_bytes(data, p)
    hasil["sumber"] = {"volcano": volcano.upper(), "scnl": kode, "url_gambar": url,
                       "waktu_sumber": waktu_sumber(entri), "stasiun_lain": [k for k in stasiun if k != kode]}
    if not fixture and kv is not None:
        kv.set(ck, json.dumps(hasil), ex=TTL_S)
    return hasil, src
