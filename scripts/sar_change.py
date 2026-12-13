#!/usr/bin/env python3
"""Pekerjaan LURING deteksi perubahan permukaan pascaerupsi dari Sentinel-1 RTC (Planetary Computer).

ESTIMASI perubahan permukaan dari citra radar — perlu verifikasi lapangan, bukan informasi resmi PVMBG.
Skrip ini tidak pernah membaca atau menulis status/level gunung api.

Alur:
1. Cari adegan `sentinel-1-rtc` (STAC Microsoft Planetary Computer) yang mencakup gunung, `--pre-hari` sebelum
   dan `--post-hari` sesudah `--tanggal` kejadian.
2. Pilih satu geometri orbit (arah + orbit relatif) yang punya adegan sebelum DAN sesudah, dengan adegan
   sesudah paling awal. Ambil hingga `--maks-pre` adegan sebelum terakhir dan `--maks-post` adegan sesudah awal.
3. Tandatangani URL aset dengan token SAS publik Planetary Computer, baca COG (aset `vv`/`vh`, gamma0 linear)
   dan reproyeksi ke grid lon/lat ~`--res-m` meter di radius `--radius-km` dari gunung (rasterio WarpedVRT).
4. Jalankan inti `app.sains.sar.deteksi_perubahan` lalu simpan JSON ke `sar_dir` (atau `--keluar`).

Ketergantungan tambahan (HANYA untuk skrip ini, tidak dipakai API):
    rasterio >= 1.4 (BSD-3-Clause, https://pypi.org/project/rasterio/) — wheel PyPI sudah membawa GDAL.
    pip install "rasterio>=1.4,<2"

Contoh (dari folder backend):
    python ../scripts/sar_change.py --volcano MER --tanggal 2026-12-05
    python ../scripts/sar_change.py --volcano MER --tanggal 2026-12-05 --sintetis   # demo tanpa jaringan
Atribusi wajib saat menampilkan hasil: "Contains modified Copernicus Sentinel data [tahun]".
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.sains import sar  # noqa: E402

DAFTAR_GUNUNG = ROOT / "backend" / "fixtures" / "magma" / "volcano_list.json"
SAS_URL = "https://planetarycomputer.microsoft.com/api/sas/v1/token/" + sar.KOLEKSI
UA = {"User-Agent": "gethok-tular-sar/1.0"}


def cari_gunung(kode: str, lat: float | None, lon: float | None) -> tuple[str, str | None, float, float]:
    """Kode, nama, lat, lon dari daftar gunung MAGMA (fixture); --lat/--lon menimpa. Status tidak dibaca."""
    kode = sar.kode_sah(kode)
    nama = None
    if DAFTAR_GUNUNG.exists():
        for g in json.loads(DAFTAR_GUNUNG.read_text(encoding="utf-8")):
            if str(g.get("ga_code", "")).upper() == kode:
                nama = g.get("ga_nama_gapi")
                lat = lat if lat is not None else float(g["ga_lat_gapi"])
                lon = lon if lon is not None else float(g["ga_lon_gapi"])
                break
    if lat is None or lon is None:
        raise SystemExit(f"Koordinat gunung {kode} tidak ditemukan; beri --lat dan --lon")
    return kode, nama, lat, lon


def buat_grid(lat: float, lon: float, radius_km: float, res_m: float) -> tuple[sar.GridGeo, int, int]:
    dlat = res_m / sar.M_PER_DEG_LAT
    dlon = res_m / (sar.M_PER_DEG_LNG_EQ * math.cos(math.radians(lat)))
    n = int(math.ceil(2 * radius_km * 1000 / res_m))
    grid = sar.GridGeo(lon0=lon - n / 2 * dlon, lat0=lat + n / 2 * dlat, dlon=dlon, dlat=-dlat)
    return grid, n, n


# ---------------------------------------------------------------- STAC
def cari_adegan(c: httpx.Client, bbox: tuple[float, float, float, float], mulai: datetime,
                selesai: datetime) -> list[dict[str, Any]]:
    body: dict[str, Any] | None = {
        "collections": [sar.KOLEKSI], "bbox": list(bbox), "limit": 100,
        "datetime": f"{mulai.strftime('%Y-%m-%dT%H:%M:%SZ')}/{selesai.strftime('%Y-%m-%dT%H:%M:%SZ')}",
    }
    url = f"{sar.STAC_URL}/search"
    out: list[dict[str, Any]] = []
    for _ in range(10):  # batas halaman
        r = c.post(url, json=body)
        r.raise_for_status()
        js = r.json()
        out.extend(js.get("features") or [])
        nxt = next((ln for ln in js.get("links") or [] if ln.get("rel") == "next"), None)
        if not nxt:
            break
        url, body = nxt["href"], nxt.get("body") or body
    return out


def meta(item: dict[str, Any], pol: str) -> dict[str, Any]:
    p = item.get("properties") or {}
    return {"id": item.get("id"), "datetime": p.get("datetime"), "platform": p.get("platform"),
            "orbit_state": p.get("sat:orbit_state"), "relative_orbit": p.get("sat:relative_orbit"),
            "aset": pol, "href": ((item.get("assets") or {}).get(pol) or {}).get("href")}


def cakupan(it: dict[str, Any], aoi_bbox: tuple[float, float, float, float] | None) -> float:
    """Bagian wilayah kajian yang tertutup jejak adegan (0..1). Tanpa geometri/bbox dianggap penuh."""
    if not aoi_bbox or not it.get("geometry"):
        return 1.0
    from shapely.geometry import box, shape
    aoi = box(*aoi_bbox)
    return float(shape(it["geometry"]).intersection(aoi).area / aoi.area)


CAKUPAN_MIN = 0.8


def pilih_adegan(items: list[dict[str, Any]], kejadian: datetime, pol: str, maks_pre: int, maks_post: int,
                 orbit_state: str | None, rel: int | None,
                 aoi_bbox: tuple[float, float, float, float] | None = None) -> tuple[list[dict], list[dict]]:
    """Kelompokkan per (arah orbit, orbit relatif); pilih grup yang menutup wilayah kajian, lalu yang adegan
    sesudahnya paling awal. Adegan di tepi lintasan (cakupan < 80%) dibuang supaya hasil "0 perubahan" tidak
    muncul hanya karena sebagian besar wilayah tidak terpotret."""
    grup: dict[tuple, dict[str, list]] = {}
    for it in items:
        if cakupan(it, aoi_bbox) < CAKUPAN_MIN:
            continue
        m = meta(it, pol)
        if not m["href"] or not m["datetime"] or m["orbit_state"] is None or m["relative_orbit"] is None:
            continue
        if orbit_state and m["orbit_state"] != orbit_state:
            continue
        if rel is not None and int(m["relative_orbit"]) != rel:
            continue
        t = datetime.fromisoformat(m["datetime"].replace("Z", "+00:00"))
        g = grup.setdefault((m["orbit_state"], int(m["relative_orbit"])), {"pre": [], "post": []})
        g["pre" if t < kejadian else "post"].append(m)
    calon = []
    for k, g in grup.items():
        if g["pre"] and g["post"]:
            pre = sorted(g["pre"], key=lambda x: x["datetime"])[-maks_pre:]
            post = sorted(g["post"], key=lambda x: x["datetime"])[:maks_post]
            calon.append((post[0]["datetime"], -len(pre), k, pre, post))
    if not calon:
        raise SystemExit("Tidak ada geometri orbit yang menutup wilayah kajian dan punya adegan sebelum dan sesudah "
                         "kejadian; perlebar jendela")
    calon.sort()
    _, _, k, pre, post = calon[0]
    print(f"orbit terpilih: {k[0]} relatif {k[1]} — {len(pre)} adegan sebelum, {len(post)} sesudah")
    return pre, post


def token_sas(c: httpx.Client) -> str:
    r = c.get(SAS_URL)
    r.raise_for_status()
    return r.json()["token"]


def baca_adegan(adegan: list[dict], token: str, grid: sar.GridGeo, h: int, w: int) -> np.ndarray:
    try:
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.transform import from_origin
        from rasterio.vrt import WarpedVRT
    except ImportError as exc:  # pragma: no cover - lingkungan operator
        raise SystemExit('rasterio belum terpasang: pip install "rasterio>=1.4,<2"') from exc
    tr = from_origin(grid.lon0, grid.lat0, grid.dlon, -grid.dlat)
    out = []
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="3"):
        for a in adegan:
            print(f"  baca {a['id']} ({a['aset']})")
            with rasterio.open(f"{a['href']}?{token}") as src, WarpedVRT(
                    src, crs="EPSG:4326", transform=tr, width=w, height=h, resampling=Resampling.average) as vrt:
                arr = vrt.read(1, masked=True).astype("float64").filled(np.nan)
            arr[~np.isfinite(arr) | (arr <= 0)] = np.nan
            out.append(arr)
    return np.stack(out)


# ---------------------------------------------------------------- demo sintetis
def data_sintetis(h: int, w: int, kejadian: datetime) -> tuple[np.ndarray, np.ndarray, list[dict], list[dict]]:
    """Speckle gamma + dua area berubah buatan (bukan data nyata; ditandai `sintetis: true`)."""
    rng = np.random.default_rng(int(kejadian.timestamp()) % 2**32)
    pre, post, _ = sar.adegan_sintetis(rng, (h, w), n_pre=3, n_post=2,
                                       patch=(slice(h // 2 + h // 20, h // 2 + h // 6), slice(w // 2, w // 2 + w // 25)),
                                       faktor=0.25)

    def m(i: int, t: datetime) -> dict:
        return {"id": f"SINTETIS_{i}", "datetime": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "platform": "sintetis",
                "orbit_state": "sintetis", "relative_orbit": 0, "aset": "vv", "href": None}

    pre_m = [m(i, kejadian - timedelta(days=12 * (3 - i))) for i in range(3)]
    post_m = [m(10 + i, kejadian + timedelta(days=2 + 12 * i)) for i in range(2)]
    return pre, post, pre_m, post_m


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--volcano", required=True, help="Kode gunung MAGMA 3 huruf, mis. MER")
    ap.add_argument("--tanggal", required=True, type=date.fromisoformat, help="Tanggal kejadian (UTC) YYYY-MM-DD")
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--radius-km", type=float, default=12.0)
    ap.add_argument("--res-m", type=float, default=20.0)
    ap.add_argument("--pre-hari", type=int, default=48)
    ap.add_argument("--post-hari", type=int, default=24)
    ap.add_argument("--maks-pre", type=int, default=3)
    ap.add_argument("--maks-post", type=int, default=2)
    ap.add_argument("--polarisasi", choices=("vv", "vh"), default="vv")
    ap.add_argument("--orbit-state", choices=("ascending", "descending"))
    ap.add_argument("--relative-orbit", type=int)
    ap.add_argument("--metode-ambang", choices=("ksigma", "otsu"), default="ksigma")
    ap.add_argument("--k-sigma", type=float, default=3.0)
    ap.add_argument("--ambang-min-db", type=float, default=1.5)
    ap.add_argument("--luas-min-m2", type=float, default=20_000.0)
    ap.add_argument("--keluar", type=Path, help="Direktori hasil (bawaan: setting sar_dir)")
    ap.add_argument("--sintetis", action="store_true", help="Demo tanpa jaringan/rasterio; hasil ditandai sintetis")
    a = ap.parse_args(argv)

    kode, nama, lat, lon = cari_gunung(a.volcano, a.lat, a.lon)
    kejadian = datetime(a.tanggal.year, a.tanggal.month, a.tanggal.day, tzinfo=timezone.utc)
    grid, h, w = buat_grid(lat, lon, a.radius_km, a.res_m)
    p = sar.Parameter(metode_ambang=a.metode_ambang, k_sigma=a.k_sigma, ambang_min_db=a.ambang_min_db,
                      luas_min_m2=a.luas_min_m2)
    print(f"{kode} {nama or ''} ({lat:.4f}, {lon:.4f}) grid {h}x{w} @ {a.res_m:g} m, kejadian {a.tanggal}")

    if a.sintetis:
        pre, post, pre_m, post_m = data_sintetis(h, w, kejadian)
    else:
        with httpx.Client(timeout=60, headers=UA, follow_redirects=True) as c:
            items = cari_adegan(c, grid.bbox(h, w), kejadian - timedelta(days=a.pre_hari),
                                kejadian + timedelta(days=a.post_hari))
            print(f"{len(items)} adegan {sar.KOLEKSI} ditemukan")
            pre_m, post_m = pilih_adegan(items, kejadian, a.polarisasi, a.maks_pre, a.maks_post, a.orbit_state,
                                         a.relative_orbit, grid.bbox(h, w))
            token = token_sas(c)
        pre = baca_adegan(pre_m, token, grid, h, w)
        post = baca_adegan(post_m, token, grid, h, w)

    hasil = sar.deteksi_perubahan(pre, post, grid, p)
    dok = sar.susun_hasil(kode=kode, nama=nama, lat=lat, lng=lon, tanggal_kejadian=a.tanggal.isoformat(),
                          polarisasi=a.polarisasi, adegan_pre=pre_m, adegan_post=post_m, grid=grid, hasil=hasil,
                          p=p, sintetis=a.sintetis)
    keluar = a.keluar
    if keluar is None:
        try:
            keluar = sar.sar_dir()
        except Exception:  # noqa: BLE001 - setting app tidak lengkap di mesin operator
            keluar = Path("./data/sar")
    path = sar.simpan(dok, keluar)
    print(f"ambang {hasil.ambang['ambang_db']:.2f} dB, {len(hasil.fitur)} area, "
          f"total {hasil.total_luas_km2:.3f} km² -> {path}")
    print(sar.LABEL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
