"""Differential privacy untuk statistik agregat publik (pengungsian dan warga rentan).

Mengapa: data rumah tangga rentan (lansia, disabilitas, ibu hamil, dll.) sensitif. Angka agregat yang dibuka
ke publik tetap bisa membocorkan individu bila dikurangkan satu sama lain (serangan diferensi). Mekanisme di
sini memberi jaminan epsilon-DP per rilis.

Mekanisme
- Hitungan (count) memakai mekanisme GEOMETRIK dua sisi (Ghosh, Roughgarden, Sundararajan 2009) alias Laplace
  diskret: P(Z = k) ∝ α^|k|, α = exp(-ε/Δ). Keluaran bilangan bulat, tidak bias (E[Z] = 0),
  Var[Z] = 2α / (1 − α)². Untuk hitungan lebih cocok daripada Laplace kontinu karena tidak perlu pembulatan.
- Laplace kontinu juga tersedia (`laplace`) untuk nilai non-bulat.
- Sensitivitas Δ: unit privasi = satu RUMAH TANGGA (satu check-in / satu KK). Kontribusi tiap KK dibatasi
  (clamp) agar Δ terbatas: jiwa per check-in ≤ `dp_batas_jiwa_per_kk` (bawaan 6) dan orang rentan per KK
  ≤ `dp_batas_rentan_per_kk` (bawaan 3). Untuk hitungan KK murni Δ = 1.
- Komposisi paralel: tiap KK hanya masuk satu pengungsian / satu kecamatan, jadi satu ε berlaku untuk seluruh
  vektor hitungan per pengungsian. Total kecamatan dari jumlah pengungsian = pasca-proses (gratis).
- Pasca-proses (tidak mengurangi jaminan): dijepit ≥ 0, dibulatkan, dan nilai TERNOISE < k ditampilkan "<k"
  (supresi). Supresi sengaja memakai nilai ternoise, bukan nilai asli: supresi berbasis nilai asli membocorkan
  "nilai asli < k" sehingga merusak jaminan DP. Akibatnya: angka kecil asli tidak pernah tampil persis (selalu
  "<k" atau angka yang sudah diberi noise).

RNG kriptografis
- Sampel noise memakai `secrets.SystemRandom` (os.urandom / CSPRNG sistem operasi). PRNG biasa (Mersenne
  Twister, PCG) bisa ditebak dari keluaran sebelumnya; bila penyerang bisa menebak noise, ia bisa mengurangkannya
  dan mendapatkan angka asli. Uji boleh menyuntikkan RNG berbiji agar deterministik.
- Sampling geometrik memakai transformasi invers dari uniform 53-bit; risiko celah floating-point (Mironov 2012)
  jauh lebih kecil daripada Laplace kontinu karena keluaran langsung bilangan bulat.

Anggaran privasi (ledger)
- Per dataset per hari (WIB) disimpan di KV (Valkey): `dp:anggaran:<dataset>:<YYYY-MM-DD>`. Tiap rilis baru
  memotong ε rilis. Bila anggaran harian habis, mode publik MENOLAK membuat rilis baru.
- Rilis disimpan (cache) selama `dp_rilis_ttl_s`; permintaan ulang dalam masa itu mendapat angka yang SAMA
  sehingga tidak bisa dirata-ratakan dan tidak memotong anggaran lagi.
- Bawaan: ε per rilis 1,0 (0,5 untuk jiwa per pengungsian + 0,5 untuk rentan per kecamatan), anggaran harian 4,0,
  TTL rilis 6 jam -> paling banyak 4 rilis per hari. Pilihan ε ≈ 1 per rilis lazim dipakai untuk statistik publik
  bergranularitas kecil (literatur umumnya memakai ε 0,1–10); dengan Δ = 6 simpangan baku noise per
  pengungsian ≈ 17 jiwa, cukup akurat untuk pengungsian berisi ratusan orang namun menyamarkan satu KK.
  Catatan: anggaran berlaku per hari; komposisi lintas hari bertambah (ε total = jumlah ε harian).
"""
from __future__ import annotations

import json
import logging
import math
import secrets
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

log = logging.getLogger("sains.privasi")

WIB = timezone(timedelta(hours=7))
EPSILON_RILIS_BAWAAN = 1.0
ANGGARAN_HARIAN_BAWAAN = 4.0
RILIS_TTL_S_BAWAAN = 6 * 3600
K_SUPRESI_BAWAAN = 5
BATAS_JIWA_PER_KK_BAWAAN = 6
BATAS_RENTAN_PER_KK_BAWAAN = 3


class Rng(Protocol):
    def random(self) -> float: ...


_SYS = secrets.SystemRandom()


class AnggaranHabis(RuntimeError):
    def __init__(self, dataset: str, sisa: float, butuh: float):
        super().__init__(f"Anggaran privasi harian untuk '{dataset}' habis (sisa ε={sisa:.2f}, butuh {butuh:.2f}).")
        self.dataset, self.sisa, self.butuh = dataset, sisa, butuh


# ======================= mekanisme =======================
def _uniform_open(rng: Rng) -> float:
    """Uniform di (0, 1]."""
    return 1.0 - rng.random()


def _geometrik_satu_sisi(alpha: float, rng: Rng) -> int:
    """G ≥ 0 dengan P(G = k) = (1 − α) α^k (jumlah kegagalan sebelum sukses)."""
    if alpha <= 0.0:
        return 0
    return int(math.floor(math.log(_uniform_open(rng)) / math.log(alpha)))


def noise_geometrik(epsilon: float, sensitivitas: float = 1.0, rng: Rng | None = None) -> int:
    """Noise Laplace diskret: selisih dua geometrik iid. E = 0, Var = 2α/(1−α)², α = exp(−ε/Δ)."""
    if epsilon <= 0 or sensitivitas <= 0:
        raise ValueError("epsilon dan sensitivitas harus > 0")
    rng = rng or _SYS
    alpha = math.exp(-epsilon / sensitivitas)
    return _geometrik_satu_sisi(alpha, rng) - _geometrik_satu_sisi(alpha, rng)


def geometrik(nilai: int, epsilon: float, sensitivitas: float = 1.0, rng: Rng | None = None) -> int:
    return int(nilai) + noise_geometrik(epsilon, sensitivitas, rng)


def laplace(nilai: float, epsilon: float, sensitivitas: float = 1.0, rng: Rng | None = None) -> float:
    """Mekanisme Laplace kontinu: skala b = Δ/ε (Var = 2b²)."""
    if epsilon <= 0 or sensitivitas <= 0:
        raise ValueError("epsilon dan sensitivitas harus > 0")
    rng = rng or _SYS
    b = sensitivitas / epsilon
    u = rng.random() - 0.5
    while u == -0.5:                      # hindari log(0)
        u = rng.random() - 0.5
    return float(nilai) - b * math.copysign(1.0, u) * math.log(1 - 2 * abs(u))


def varians_geometrik(epsilon: float, sensitivitas: float = 1.0) -> float:
    a = math.exp(-epsilon / sensitivitas)
    return 2 * a / (1 - a) ** 2


def pasca_proses(nilai_noise: float, k: int) -> int | str:
    """Jepit ≥ 0, bulatkan, dan supresi nilai ternoise < k menjadi "<k"."""
    v = max(0, int(round(nilai_noise)))
    return f"<{k}" if v < k else v


# ======================= ledger anggaran =======================
_lokal: dict[str, float] = {}
_lokal_lock = threading.Lock()


def _kunci(dataset: str, hari: str | None = None) -> str:
    hari = hari or datetime.now(WIB).strftime("%Y-%m-%d")
    return f"dp:anggaran:{dataset}:{hari}"


def _kv():
    try:
        from app.core.kv import get_kv
        return get_kv()
    except Exception:  # noqa: BLE001
        return None


def terpakai(dataset: str) -> float:
    k = _kunci(dataset)
    r = _kv()
    if r is not None:
        try:
            v = r.get(k)
            return float(v) if v is not None else 0.0
        except Exception as exc:  # noqa: BLE001 - KV mati -> fallback dalam proses
            log.warning("ledger DP via KV gagal, pakai memori proses: %s", exc)
    with _lokal_lock:
        return _lokal.get(k, 0.0)


def sisa(dataset: str, anggaran: float) -> float:
    return max(0.0, round(anggaran - terpakai(dataset), 6))


def potong(dataset: str, epsilon: float, anggaran: float) -> float:
    """Pesan ε dari anggaran harian secara atomik. Mengembalikan sisa; AnggaranHabis bila tidak cukup.

    INCRBYFLOAT lalu dibatalkan bila melewati anggaran: dua permintaan bersamaan paling buruk sama-sama ditolak,
    tidak pernah melampaui anggaran.
    """
    k = _kunci(dataset)
    r = _kv()
    if r is not None:
        try:
            baru = float(r.incrbyfloat(k, epsilon))
            r.expire(k, 3 * 86400)
            if baru > anggaran + 1e-9:
                r.incrbyfloat(k, -epsilon)
                raise AnggaranHabis(dataset, max(0.0, anggaran - (baru - epsilon)), epsilon)
            return round(anggaran - baru, 6)
        except AnggaranHabis:
            raise
        except Exception as exc:  # noqa: BLE001
            log.warning("ledger DP via KV gagal, pakai memori proses: %s", exc)
    with _lokal_lock:
        cur = _lokal.get(k, 0.0)
        if cur + epsilon > anggaran + 1e-9:
            raise AnggaranHabis(dataset, max(0.0, anggaran - cur), epsilon)
        _lokal[k] = cur + epsilon
        return round(anggaran - _lokal[k], 6)


def reset_lokal() -> None:
    """Untuk uji."""
    with _lokal_lock:
        _lokal.clear()


# ======================= cache rilis =======================
_rilis_lokal: dict[str, tuple[float, str]] = {}


def simpan_rilis(dataset: str, rilis: dict[str, Any], ttl_s: int) -> None:
    k, body = f"dp:rilis:{dataset}", json.dumps(rilis)
    r = _kv()
    if r is not None:
        try:
            r.set(k, body, ex=max(1, int(ttl_s)))
            return
        except Exception as exc:  # noqa: BLE001
            log.warning("cache rilis DP via KV gagal: %s", exc)
    with _lokal_lock:
        _rilis_lokal[k] = (datetime.now(timezone.utc).timestamp() + ttl_s, body)


def ambil_rilis(dataset: str) -> dict[str, Any] | None:
    k = f"dp:rilis:{dataset}"
    r = _kv()
    if r is not None:
        try:
            v = r.get(k)
            return json.loads(v) if v else None
        except Exception as exc:  # noqa: BLE001
            log.warning("cache rilis DP via KV gagal: %s", exc)
    with _lokal_lock:
        item = _rilis_lokal.get(k)
    if item and item[0] > datetime.now(timezone.utc).timestamp():
        return json.loads(item[1])
    return None


# ======================= rilis vektor hitungan =======================
def rilis_hitungan(hitungan: dict[str, int], epsilon: float, sensitivitas: float, k: int,
                   rng: Rng | None = None) -> dict[str, dict[str, Any]]:
    """Beri noise geometrik pada tiap sel (komposisi paralel: sel saling lepas). Mengembalikan nilai mentah
    ternoise (untuk dijumlahkan sebagai pasca-proses) dan nilai tampil yang sudah dijepit/disupresi."""
    out = {}
    for key, n in hitungan.items():
        mentah = geometrik(n, epsilon, sensitivitas, rng)
        out[key] = {"mentah": mentah, "tampil": pasca_proses(mentah, k)}
    return out
