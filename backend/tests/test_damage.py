"""Uji laporan kerusakan (F24): validasi unggahan R17, EXIF dibuang, RBAC, saran draf, verifikasi."""
from __future__ import annotations

import io

import pytest
from PIL import Image

from app.evac import damage
from tests.conftest import login


def jpeg_with_gps(size=(64, 48)) -> bytes:
    img = Image.new("RGB", size, (120, 110, 100))
    exif = Image.Exif()
    exif[0x010F] = "MerekHP"                        # Make
    exif[0x8825] = {1: "S", 2: (7.0, 35.0, 0.0)}    # GPSInfo
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif)
    return buf.getvalue()


@pytest.fixture
def damage_dir(tmp_path, monkeypatch):
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "damage_dir", tmp_path / "damage")
    damage.set_classifier(lambda img: {"ringan": 0.05, "sedang": 0.15, "berat": 0.7, "_lain": 0.1})
    yield tmp_path / "damage"
    damage.set_classifier(None, loaded=False)


def _post(api, headers, data: bytes, name="foto.jpg", ctype="image/jpeg", region="3404170"):
    return api.post("/api/ops/damage", headers=headers, files={"photo": (name, data, ctype)},
                    data={"lat": "-7.601", "lng": "110.452", "region_id": region, "note": "atap runtuh"})


def test_upload_suggest_verify_and_exif_removed(api, db, damage_dir):
    hd = login(api, "desa.cangkringan")
    r = _post(api, hd, jpeg_with_gps())
    assert r.status_code == 201, r.text
    d = r.json()["data"]
    assert d["status"] == "draf" and d["suggested_category"] == "berat" and d["suggestion_label"] == damage.LABEL
    assert d["suggestion"]["scores"]["berat"] == pytest.approx(0.7 / 0.9, abs=1e-3)
    saved = list(damage_dir.glob("*.jpg"))
    assert len(saved) == 1
    with Image.open(saved[0]) as im:
        assert not im.getexif()                      # GPS dan merek HP tidak ikut tersimpan
    photo = api.get(d["photo_url"], headers=hd)
    assert photo.status_code == 200 and photo.headers["content-type"] == "image/jpeg"
    assert api.get(d["photo_url"]).status_code == 401
    assert api.post(f"/api/ops/damage/{d['id']}/verify", json={"category": "sedang"}, headers=hd).status_code == 422
    v = api.post(f"/api/ops/damage/{d['id']}/verify", json={"category": "sedang", "confirm": True}, headers=hd)
    assert v.status_code == 200 and v.json()["data"]["verified_category"] == "sedang"
    assert v.json()["data"]["suggested_category"] == "berat"   # saran asli tetap tercatat
    assert api.post(f"/api/ops/damage/{d['id']}/verify", json={"category": "sedang", "confirm": True},
                    headers=login(api, "posko.pakem")).status_code == 403
    lst = api.get("/api/ops/damage?status=terverifikasi", headers=hd).json()["data"]
    assert [x["id"] for x in lst] == [d["id"]]
    assert api.get("/api/ops/damage?status=draf", headers=hd).json()["data"] == []


@pytest.mark.parametrize("data,name,ctype,status", [
    (b"%PDF-1.4 bukan foto", "x.jpg", "image/jpeg", 415),
    (b"\xff\xd8\xff" + b"\x00" * 100, "rusak.jpg", "image/jpeg", 415),           # magic benar, isi rusak
    (b"RIFF\x00\x00\x00\x00WAVEfmt ", "x.webp", "image/webp", 415),              # RIFF tapi bukan WebP
    (b"\xff\xd8\xff" + b"\x00" * (5 * 1024 * 1024), "besar.jpg", "image/jpeg", 413),
])
def test_upload_validation(api, db, damage_dir, data, name, ctype, status):
    r = _post(api, login(api, "desa.cangkringan"), data, name, ctype)
    assert r.status_code == status, r.text
    assert not list(damage_dir.glob("*")) if damage_dir.exists() else True


def test_scope_and_png_webp(api, db, damage_dir):
    hd = login(api, "desa.cangkringan")                   # cakupan 3404170
    assert _post(api, hd, jpeg_with_gps(), region="3404160").status_code == 403
    for fmt, ctype in (("PNG", "image/png"), ("WEBP", "image/webp")):
        buf = io.BytesIO()
        Image.new("RGB", (32, 32), (10, 20, 30)).save(buf, fmt)
        assert _post(api, hd, buf.getvalue(), f"f.{fmt.lower()}", ctype).status_code == 201


def test_no_suggestion_without_model_or_for_non_buildings(api, db, damage_dir):
    hd = login(api, "desa.cangkringan")
    damage.set_classifier(None)
    d = _post(api, hd, jpeg_with_gps()).json()["data"]
    assert d["suggested_category"] is None and d["suggestion"] is None
    damage.set_classifier(lambda img: {"ringan": 0.1, "sedang": 0.1, "berat": 0.1, "_lain": 0.7})
    d = _post(api, hd, jpeg_with_gps()).json()["data"]
    assert d["suggested_category"] is None and "bukan bangunan" in d["suggestion"]["note"]
