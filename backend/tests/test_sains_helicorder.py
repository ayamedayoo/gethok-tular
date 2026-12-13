"""Test pembaca helicorder: gambar sintetis dengan sinyal yang disisipkan di posisi diketahui."""
from __future__ import annotations

import io
import json
from pathlib import Path

import httpx
import numpy as np
import pytest
from PIL import Image, ImageDraw

from app.magma.client import MagmaClient, MemoryCacheStore
from app.sains import helicorder as heli

W, H_HEADER, SPACING, X0, X1 = 1200, 60, 40, 60, 1180
COLORS = [(60, 60, 60), (200, 0, 0), (0, 0, 200), (0, 130, 0)]


def sintetis(n_baris: int = 8, bursts=(), seed: int = 1, warna: bool = False, label: bool = True,
             fmt: str = "PNG") -> bytes:
    """bursts: (baris, kolom_mulai, lebar_px, amplitudo_px). Kolom relatif terhadap X0."""
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (W, H_HEADER + n_baris * SPACING + 20), "white")
    d = ImageDraw.Draw(img)
    d.text((400, 15), "MEJA EHZ VG 00  helicorder sintetis", fill=(0, 0, 0))
    sub = 4
    n = (X1 - X0) * sub
    for i in range(n_baris):
        y0 = H_HEADER + i * SPACING
        y = rng.normal(0, 1.2, n)
        for (bi, c0, lebar, amp) in bursts:
            if bi != i:
                continue
            s0, s1 = c0 * sub, (c0 + lebar) * sub
            t = np.arange(s1 - s0)
            env = amp * np.exp(-3.0 * t / (s1 - s0)) * np.minimum(1, t / 8)
            y[s0:s1] += env * np.sin(t * 1.7)
        pts = [(X0 + k / sub, y0 + float(v)) for k, v in enumerate(y)]
        fill = COLORS[i % 4] if warna else (60, 60, 60)
        d.line(pts, fill=fill, width=1)
        if label:
            d.text((5, y0 - 5), f"{i:02d}:00", fill=(0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, fmt)
    return buf.getvalue()


def menit(baris: int, kolom: int, mpb: float = 30.0) -> float:
    return baris * mpb + kolom / (X1 - X0) * mpb


BURSTS = ((1, 300, 25, 14.0), (4, 700, 140, 16.0), (6, 100, 30, 10.0))


def test_deteksi_sinyal_sesuai_posisi():
    r = heli.analisis_bytes(sintetis(bursts=BURSTS), heli.Parameter(menit_per_baris=30))
    assert r["meta"]["jumlah_baris"] == 8
    assert abs(r["meta"]["jarak_baris_px"] - SPACING) <= 1
    x0, x1 = r["meta"]["area_plot_x"]
    assert abs(x0 - X0) <= 3 and abs(x1 - X1) <= 3
    assert r["jumlah_sinyal"] == len(BURSTS), r["sinyal"]
    for ev, (b, c0, _lebar, _amp) in zip(r["sinyal"], BURSTS, strict=True):
        assert ev["baris"] == b
        assert abs(ev["mulai_menit"] - menit(b, c0)) <= 1.0, ev
        assert ev["amplitudo_maks_px"] >= 6
        assert 0 < ev["amplitudo_relatif"] <= 1
    # sinyal panjang (140 px ≈ 3,7 menit) vs pendek (25 px ≈ 40 detik): heuristik durasi
    assert r["sinyal"][1]["kelas_durasi_heuristik"] == "panjang"
    assert r["sinyal"][0]["kelas_durasi_heuristik"] == "pendek"
    per_jam = {x["jam_ke"]: x["jumlah"] for x in r["per_jam"]}
    assert len(r["per_jam"]) == 4 and per_jam[0] == 1 and per_jam[2] == 1 and per_jam[3] == 1
    assert r["label"] == heli.LABEL
    assert len(r["jejak"]["t_menit"]) == len(r["jejak"]["amplitudo_px"]) <= 600
    teks = json.dumps(r).lower()
    assert "level" not in teks.replace("parameter", "") and "siaga" not in teks and "awas" not in teks


def test_derau_saja_tidak_memicu():
    for seed in (2, 3, 4):
        r = heli.analisis_bytes(sintetis(n_baris=10, seed=seed), heli.Parameter(menit_per_baris=15))
        assert r["meta"]["jumlah_baris"] == 10
        assert r["jumlah_sinyal"] == 0, r["sinyal"]
        assert all(x["jumlah"] == 0 for x in r["per_jam"])


def test_garis_berwarna_dan_jpeg():
    bursts = ((2, 500, 40, 14.0),)
    r = heli.analisis_bytes(sintetis(bursts=bursts, warna=True, fmt="JPEG", seed=7),
                            heli.Parameter(menit_per_baris=15))
    assert r["jumlah_sinyal"] == 1, r["sinyal"]
    assert abs(r["sinyal"][0]["mulai_menit"] - menit(2, 500, 15)) <= 0.5


def test_validasi_gambar():
    with pytest.raises(heli.HelicorderError) as e:
        heli.muat_gambar(b"bukan gambar sama sekali")
    assert e.value.status == 415
    with pytest.raises(heli.HelicorderError) as e:
        heli.muat_gambar(b"\x89PNG\r\n\x1a\n" + b"\0" * 100)
    assert e.value.status == 415
    with pytest.raises(heli.HelicorderError) as e:
        heli.muat_gambar(b"\x89PNG\r\n\x1a\n" + b"\0" * (heli.MAX_BYTES + 1))
    assert e.value.status == 413
    blank = io.BytesIO()
    Image.new("RGB", (400, 300), "white").save(blank, "PNG")
    with pytest.raises(heli.HelicorderError) as e:
        heli.analisis_bytes(blank.getvalue())
    assert e.value.code == "no_trace"


# ======================= sisi klien MAGMA =======================
def _client(mode: str, tmp_path, http=None) -> MagmaClient:
    return MagmaClient(mode=mode, base_url="https://magma.test", cache=MemoryCacheStore(),
                       fixtures_dir=tmp_path, http=http)


def test_fixture_tanpa_berkas_503(tmp_path):
    with pytest.raises(heli.HelicorderError) as e:
        heli.ambil_dan_analisis(_client("fixture", tmp_path), "MER")
    assert e.value.status == 503 and e.value.message == heli.PESAN_FIXTURE


def test_fixture_dengan_berkas(tmp_path):
    (tmp_path / "helicorder_list.json").write_text(json.dumps(
        {"success": True, "data": [{"scnl": "MEJA_EHZ_VG_00", "volcano_code": "MER",
                                     "updated_at": "2026-12-13T01:00:00Z"}]}))
    (tmp_path / "helicorder_img").mkdir()
    (tmp_path / "helicorder_img" / "MEJA_EHZ_VG_00.png").write_bytes(sintetis(bursts=BURSTS[:1]))
    # tanpa URL di daftar -> detail dipanggil; fixture detail ada
    (tmp_path / "helicorder_detail.json").write_text(json.dumps({"data": {"scnl": "MEJA_EHZ_VG_00"}}))
    data, src = heli.ambil_dan_analisis(_client("fixture", tmp_path), "mer")
    assert data["jumlah_sinyal"] == 1 and data["sumber"]["scnl"] == "MEJA_EHZ_VG_00"
    assert src.endpoint == "helicorder_detail"


def test_live_bentuk_respons_tak_pasti(tmp_path):
    png = sintetis(bursts=BURSTS[:2])
    img_url = "https://magma.esdm.go.id/storage/helicorder/MEJA_EHZ_VG_00.png"
    seen = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(str(req.url))
        if req.url.path == "/api/v2/volcano/helicorder":
            return httpx.Response(200, json={"data": {"items": [
                {"id": "KLUD_EHZ_VG_00", "gunung_api": {"code": "KLU"}},
                {"id": "MEJA_EHZ_VG_00", "gunung_api": {"code": "MER"}}]}})
        if req.url.path == "/api/v2/volcano/helicorder/MEJA_EHZ_VG_00/detail":
            return httpx.Response(200, json={"data": {"image": img_url, "date": "2026-12-13 08:00:00"}})
        if str(req.url) == img_url:
            return httpx.Response(200, content=png, headers={"content-type": "image/png"})
        return httpx.Response(404)

    c = _client("live", tmp_path, http=httpx.Client(transport=httpx.MockTransport(handler)))

    class Tok:
        def get(self):
            return "t"

    c.tokens = Tok()
    data, src = heli.ambil_dan_analisis(c, "MER")
    assert data["jumlah_sinyal"] == 2
    assert data["sumber"]["url_gambar"] == img_url and data["sumber"]["waktu_sumber"] == "2026-12-13 08:00:00"
    assert src.endpoint == "helicorder_detail"
    assert all("magma.test/api/v2/volcano/helicorder" in u or u == img_url for u in seen)


def test_live_tolak_host_asing_dan_tipe(tmp_path):
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/api/v2/volcano/helicorder":
            return httpx.Response(200, json=[{"scnl": "MEJA", "volcano_code": "MER",
                                              "url": "https://evil.example/x.png"}])
        if req.url.path.endswith("/detail"):
            return httpx.Response(200, json={"url": "https://vsi.esdm.go.id/h.png"})
        return httpx.Response(200, content=b"<html>", headers={"content-type": "text/html"})

    c = _client("live", tmp_path, http=httpx.Client(transport=httpx.MockTransport(handler)))
    c.tokens = type("T", (), {"get": lambda self: "t"})()
    with pytest.raises(heli.HelicorderError) as e:
        heli.ambil_dan_analisis(c, "MER")
    assert e.value.status == 502 and "Tipe konten" in e.value.message


# ======================= endpoint =======================
def _app():
    from fastapi.testclient import TestClient

    from app.core.ratelimit import limiter
    from app.main import create_app
    from app.sains.helicorder_routes import ops_router

    limiter.reset()
    app = create_app()
    if not any(getattr(r, "path", "").startswith("/api/ops/sains") for r in app.routes):
        app.include_router(ops_router)
    return TestClient(app, base_url="https://testserver")


@pytest.fixture
def sapi(migrated):
    with _app() as c:
        yield c


def test_endpoint_analyze_wajib_login_dan_valid(sapi, db):
    from tests.conftest import login

    png = sintetis(bursts=BURSTS)
    files = {"image": ("heli.png", png, "image/png")}
    assert sapi.post("/api/ops/sains/helicorder/analyze", files=files).status_code == 401
    assert sapi.post("/api/ops/sains/helicorder/analyze", files=files,
                     headers={"Authorization": "Bearer x"}).status_code == 401
    assert sapi.post("/api/ops/sains/helicorder/analyze", files=files,
                     headers=login(sapi, "desa.cangkringan")).status_code == 403
    h = login(sapi, "pengamat")
    r = sapi.post("/api/ops/sains/helicorder/analyze", files=files, data={"menit_per_baris": "30"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"data", "attribution", "simulated"}
    assert body["data"]["jumlah_sinyal"] == 3 and body["data"]["label"] == heli.LABEL
    bad = sapi.post("/api/ops/sains/helicorder/analyze", headers=h,
                    files={"image": ("x.png", b"<?php echo 1;", "image/png")})
    assert bad.status_code == 415
    txt = sapi.post("/api/ops/sains/helicorder/analyze", headers=h,
                    files={"image": ("x.txt", png, "text/plain")})
    assert txt.status_code == 415


def test_endpoint_get_fixture_503(sapi, db):
    from tests.conftest import login

    assert sapi.get("/api/ops/sains/helicorder?volcano=MER").status_code == 401
    # fixtures/magma/helicorder_list.json = contoh respons resmi (Postman MAGMA): hanya memuat AGU.
    r = sapi.get("/api/ops/sains/helicorder?volcano=MER", headers=login(sapi, "pengamat"))
    assert r.status_code == 404
    r = sapi.get("/api/ops/sains/helicorder?volcano=AGU", headers=login(sapi, "pengamat"))
    assert r.status_code == 503 and r.json()["error"]["message"] == heli.PESAN_FIXTURE
    assert sapi.get("/api/ops/sains/helicorder?volcano=M%2FX", headers=login(sapi, "admin")).status_code == 422



# ======================= data resmi / gambar nyata =======================
DATA = Path(__file__).parent / "data"
FIX = Path(__file__).resolve().parents[1] / "fixtures" / "magma"


def test_gambar_helicorder_nyata_avo():
    """Helicorder Winston asli (AVO/USGS, domain publik), derau latar memenuhi pita baris.

    Peristiwa yang terlihat jelas pada gambar: baris 04:00 (+13 menit), 04:30 (+14,5 menit), 23:30 (+18 menit).
    """
    d = heli.analisis_bytes((DATA / "heli_avo_auch_bhz.png").read_bytes())
    assert d["meta"]["jarak_baris_px"] == pytest.approx(24, abs=1)
    pos = {(e["baris"], round(e["mulai_menit"] % 30)) for e in d["sinyal"]}
    for baris, menit in ((8, 13), (9, 14), (47, 18)):
        assert any(b == baris and abs(m - menit) <= 1 for b, m in pos), (baris, menit, pos)
    assert d["jumlah_sinyal"] <= 8      # derau latar tidak boleh membanjiri hasil


def test_gambar_stasiun_mati_ditolak_rapi():
    with pytest.raises(heli.HelicorderError) as e:
        heli.analisis_bytes((DATA / "heli_avo_bogo_kosong.png").read_bytes())
    assert e.value.code == "no_trace" and "tidak mengirim data" in e.value.message


def test_live_dengan_bentuk_respons_resmi(tmp_path):
    """Daftar & detail memakai badan respons contoh resmi MAGMA (Postman); gambar = helicorder nyata."""
    daftar = json.loads((FIX / "helicorder_list.json").read_text(encoding="utf-8"))
    detail = json.loads((FIX / "helicorder_detail.json").read_text(encoding="utf-8"))
    img = (DATA / "heli_avo_auch_bhz.png").read_bytes()
    seen = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(str(req.url))
        if req.url.path == "/api/v2/volcano/helicorder":
            assert req.url.params.get("volcano_code") == "AGU"
            return httpx.Response(200, json=daftar)
        if req.url.path == "/api/v2/volcano/helicorder/GTOH_EHZ_VG_00/detail":
            return httpx.Response(200, json=detail)
        if req.url.host == "vsi.esdm.go.id" and req.url.path.endswith("/image"):
            assert req.url.params.get("size") == "full"
            return httpx.Response(200, content=img, headers={"content-type": "image/png"})
        return httpx.Response(404)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    c = _client("live", tmp_path, http=http)

    class Tok:
        def get(self):
            return "t"

    c.tokens = Tok()
    data, src = heli.ambil_dan_analisis(c, "agu", http=http)
    assert src.endpoint == "helicorder_detail"
    assert data["sumber"]["scnl"] == "GTOH_EHZ_VG_00"
    assert data["sumber"]["url_gambar"].endswith("size=full")
    assert "PSAG_EHZ_VG_00" in data["sumber"]["stasiun_lain"]
    assert data["jumlah_sinyal"] >= 3
