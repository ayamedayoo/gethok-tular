"""Proksi layer peta resmi: whitelist, batas ukuran, cache, dan cache lama saat MAGMA gagal."""
import httpx
import pytest
from fastapi.testclient import TestClient

from app.magma.client import MagmaClient, MagmaUnavailable, MemoryCacheStore
from app.magma.whitelist import EndpointNotAllowed

WMS = "/api/public/geohazard/map-layer/wms"
PNG = bytes.fromhex("89504e470d0a1a0a") + b"isi-gambar"


def _getmap(layer="pmbgi:ga_rek", **extra):
    p = {"service": "WMS", "version": "1.1.1", "request": "GetMap", "layers": layer, "styles": "",
         "format": "image/png", "transparent": "true", "width": "256", "height": "256",
         "srs": "EPSG:3857", "bbox": "12288224,-841458,12298008,-831674"}
    p.update(extra)
    return p


def _live(handler) -> MagmaClient:
    return MagmaClient(mode="live", base_url="https://magma.test", cache=MemoryCacheStore(),
                       http=httpx.Client(transport=httpx.MockTransport(handler)))


def test_live_cache_lalu_basi_saat_gagal(fake_kv):
    hit = {"n": 0, "gagal": False}

    def handler(req):
        hit["n"] += 1
        assert req.url.path == "/api/public/geohazard/map-layer/wms"
        if hit["gagal"]:
            raise httpx.ConnectTimeout("timeout")
        return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})

    c = _live(handler)
    assert c.get_image(WMS, _getmap()) == (PNG, "image/png", False)
    assert c.get_image(WMS, _getmap()) == (PNG, "image/png", False)
    assert hit["n"] == 1  # kedua dari cache
    for k in list(fake_kv.scan_iter("wmsimg:*:segar")):
        fake_kv.delete(k)
    hit["gagal"] = True
    assert c.get_image(WMS, _getmap()) == (PNG, "image/png", True)


def test_live_tanpa_cache_gagal_dan_bukan_gambar(fake_kv):
    c = _live(lambda req: httpx.Response(403, text="<html>diblokir</html>", headers={"content-type": "text/html"}))
    with pytest.raises(MagmaUnavailable):
        c.get_image(WMS, _getmap())
    c = _live(lambda req: httpx.Response(200, text="<html/>", headers={"content-type": "text/html"}))
    with pytest.raises(MagmaUnavailable):
        c.get_image(WMS, _getmap())


def test_layer_di_luar_daftar_ditolak(fake_kv):
    c = _live(lambda req: pytest.fail("tidak boleh memanggil MAGMA"))
    with pytest.raises(EndpointNotAllowed):
        c.get_image(WMS, _getmap(layer="stakeholder_pvmbg:Jabar_Zonasi"))
    with pytest.raises(EndpointNotAllowed):
        c.get_image("/api/v2/volcano/list", {})


def test_rute_publik():
    from app.main import create_app

    api = TestClient(create_app())
    r = api.get("/api/public/peta/wms", params=_getmap())
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    assert r.content.startswith(bytes.fromhex("89504e47"))
    assert r.headers["x-sumber"] == "MAGMA Indonesia, PVMBG"
    assert r.headers["cache-control"] == "no-store"
    assert api.get("/api/public/peta/wms", params=_getmap(request="GetFeatureInfo")).status_code == 400
    assert api.get("/api/public/peta/wms", params=_getmap(width="4096")).status_code == 400
    assert api.get("/api/public/peta/wms", params=_getmap(format="image/jpeg")).status_code == 400
    assert api.get("/api/public/peta/wms", params=_getmap(layer="pmbgi:rahasia")).status_code == 400
    assert api.get("/api/public/peta/wms", params=_getmap(bbox="-1,-1,1")).status_code == 400


def test_rute_publik_tidak_menampilkan_tile_basi(monkeypatch):
    from app.main import create_app

    monkeypatch.setattr(MagmaClient, "get_image", lambda self, path, params: (PNG, "image/png", True))
    api = TestClient(create_app())
    assert api.get("/api/public/peta/wms", params=_getmap()).status_code == 503


def test_jatah_tile_tidak_menghabiskan_kuota_data(fake_kv):
    from app.magma import client as client_mod

    n = {"x": 0}

    def handler(req):
        n["x"] += 1
        return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})

    c = _live(handler)
    for i in range(client_mod.PETA_PER_MENIT):
        c.get_image(WMS, _getmap(bbox=f"{i},0,{i + 1},1"))
    with pytest.raises(MagmaUnavailable):
        c.get_image(WMS, _getmap(bbox="999,0,1000,1"))
    assert n["x"] == client_mod.PETA_PER_MENIT
