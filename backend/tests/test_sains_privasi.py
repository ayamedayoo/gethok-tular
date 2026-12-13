"""Uji differential privacy: sifat statistik mekanisme, ledger anggaran, supresi, dan endpoint."""
from __future__ import annotations

import math
import random
import secrets

import pytest

from app.sains import privasi
from tests.conftest import login

N = 40_000


@pytest.fixture(autouse=True)
def _bersih():
    privasi.reset_lokal()
    privasi._rilis_lokal.clear()
    yield
    privasi.reset_lokal()
    privasi._rilis_lokal.clear()


# ======================= mekanisme =======================
@pytest.mark.parametrize(("eps", "sens"), [(0.5, 1.0), (1.0, 1.0), (0.5, 6.0)])
def test_geometrik_tak_bias_dan_varians(eps, sens):
    rng = random.Random(20261213)
    xs = [privasi.noise_geometrik(eps, sens, rng) for _ in range(N)]
    assert all(isinstance(x, int) for x in xs[:100])
    var_teori = privasi.varians_geometrik(eps, sens)
    mean = sum(xs) / N
    var = sum((x - mean) ** 2 for x in xs) / (N - 1)
    assert abs(mean) < 5 * math.sqrt(var_teori / N)           # rata-rata ~ 0 (tak bias)
    assert abs(var / var_teori - 1) < 0.08                    # varians sesuai 2α/(1−α)²


def test_geometrik_bentuk_distribusi():
    eps, rng = 1.0, random.Random(7)
    a = math.exp(-eps)
    xs = [privasi.noise_geometrik(eps, 1.0, rng) for _ in range(N)]
    p0 = xs.count(0) / N
    assert abs(p0 - (1 - a) / (1 + a)) < 0.01                 # P(0) Laplace diskret
    # rasio P(k+1)/P(k) ≈ α (ciri ε-DP: rasio peluang dua keluaran bertetangga dibatasi e^ε)
    p1, p2 = xs.count(1) / N, xs.count(2) / N
    assert abs(p2 / p1 - a) < 0.06
    assert abs(xs.count(-1) / N - p1) < 0.01                  # simetris


def test_laplace_tak_bias_dan_varians():
    rng = random.Random(3)
    eps, sens = 0.5, 1.0
    xs = [privasi.laplace(10.0, eps, sens, rng) for _ in range(N)]
    b = sens / eps
    mean = sum(xs) / N
    var = sum((x - mean) ** 2 for x in xs) / (N - 1)
    assert abs(mean - 10.0) < 5 * math.sqrt(2 * b * b / N)
    assert abs(var / (2 * b * b) - 1) < 0.08


def test_rng_bawaan_kriptografis_dan_validasi():
    assert isinstance(privasi._SYS, secrets.SystemRandom)
    vals = {privasi.noise_geometrik(0.1) for _ in range(50)}
    assert len(vals) > 5                                      # benar-benar acak tanpa rng suntikan
    with pytest.raises(ValueError):
        privasi.noise_geometrik(0)
    with pytest.raises(ValueError):
        privasi.laplace(1, 1, 0)


def test_pasca_proses_jepit_dan_supresi():
    assert privasi.pasca_proses(-7, 5) == "<5"
    assert privasi.pasca_proses(4.4, 5) == "<5"
    assert privasi.pasca_proses(5, 5) == 5
    assert privasi.pasca_proses(123.6, 5) == 124


def test_rilis_hitungan_angka_kecil_tidak_pernah_persis():
    rng = random.Random(11)
    for _ in range(500):
        out = privasi.rilis_hitungan({"a": 2, "b": 0, "c": 4}, 0.5, 1.0, 5, rng)
        for v in out.values():
            assert v["tampil"] == "<5" or (isinstance(v["tampil"], int) and v["tampil"] >= 5)


# ======================= ledger anggaran =======================
def test_anggaran_habis_kv(fake_kv):
    assert privasi.sisa("uji", 3.0) == 3.0
    assert privasi.potong("uji", 1.0, 3.0) == 2.0
    assert privasi.potong("uji", 1.5, 3.0) == 0.5
    with pytest.raises(privasi.AnggaranHabis) as e:
        privasi.potong("uji", 1.0, 3.0)
    assert e.value.sisa == pytest.approx(0.5)
    assert privasi.terpakai("uji") == pytest.approx(2.5)      # penolakan tidak memotong anggaran
    assert privasi.potong("uji", 0.5, 3.0) == 0.0
    assert any(k.startswith("dp:anggaran:uji:") for k in fake_kv.keys())
    assert privasi.sisa("lain", 3.0) == 3.0                   # per dataset


def test_anggaran_fallback_dalam_proses(monkeypatch):
    class Rusak:
        def __getattr__(self, _):
            def f(*_a, **_k):
                raise ConnectionError("kv mati")
            return f

    monkeypatch.setattr(privasi, "_kv", lambda: Rusak())
    assert privasi.potong("uji", 2.0, 3.0) == 1.0
    with pytest.raises(privasi.AnggaranHabis):
        privasi.potong("uji", 2.0, 3.0)
    assert privasi.terpakai("uji") == 2.0
    privasi.simpan_rilis("uji", {"x": 1}, 60)
    assert privasi.ambil_rilis("uji") == {"x": 1}


# ======================= endpoint =======================
def _checkin(db, people: list[int], prefix: str = "3404"):
    from sqlalchemy import select

    from app.core.models import Checkin, Shelter
    sh = db.scalars(select(Shelter).where(Shelter.region_id.startswith(prefix)).order_by(Shelter.name)).first()
    for n in people:
        db.add(Checkin(shelter_id=sh.id, people=n, composition={}))
    db.commit()
    return sh


def test_endpoint_publik_bentuk_dan_rilis_tetap(api, db):
    sh = _checkin(db, [3, 4, 5, 9])                           # 9 dijepit ke 6
    r = api.get("/api/public/statistik/pengungsian")
    assert r.status_code == 200, r.text
    body = r.json()
    d = body["data"]
    assert set(body) == {"data", "attribution", "simulated"}
    assert "differential privacy" in d["label"]
    assert d["rilis"]["epsilon"]["total"] == privasi.EPSILON_RILIS_BAWAAN and d["rilis"]["k"] == 5
    assert d["anggaran"]["sisa"] == privasi.ANGGARAN_HARIAN_BAWAAN - privasi.EPSILON_RILIS_BAWAAN
    row = next(s for s in d["pengungsian"] if s["id"] == str(sh.id))
    assert row["pengungsi"] == "<5" or isinstance(row["pengungsi"], int)
    assert {"region_id", "name", "pengungsi", "warga_rentan_terdata"} <= set(d["kecamatan"][0])
    teks = r.text
    for kunci in ("jiwa_terjepit", "mentah", "rentan_terjepit", '"kk"'):
        assert kunci not in teks                              # tidak ada angka pasti di publik
    again = api.get("/api/public/statistik/pengungsian").json()["data"]
    assert again["rilis"]["id"] == d["rilis"]["id"] and again["pengungsian"] == d["pengungsian"]
    assert again["anggaran"]["sisa"] == d["anggaran"]["sisa"]   # rilis cache tidak memotong anggaran


def test_endpoint_publik_menolak_saat_anggaran_habis(api, db, fake_kv):
    for i in range(int(privasi.ANGGARAN_HARIAN_BAWAAN / privasi.EPSILON_RILIS_BAWAAN)):
        r = api.get("/api/public/statistik/pengungsian")
        assert r.status_code == 200, (i, r.text)
        for k in fake_kv.keys("dp:rilis:*"):
            fake_kv.delete(k)                                 # paksa rilis baru
    r = api.get("/api/public/statistik/pengungsian")
    assert r.status_code == 429 and "Anggaran privasi" in r.json()["error"]["message"]


def test_publik_angka_kecil_tidak_bocor(api, db, fake_kv, monkeypatch):
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "dp_anggaran_harian", 1000.0)
    sh = _checkin(db, [2])                                    # angka asli 2 < k
    for _ in range(18):                                     # < batas 20/menit
        d = api.get("/api/public/statistik/pengungsian").json()["data"]
        v = next(s for s in d["pengungsian"] if s["id"] == str(sh.id))["pengungsi"]
        assert v == "<5" or (isinstance(v, int) and v >= 5)
        for s in d["pengungsian"] + d["kecamatan"]:
            for key in ("pengungsi", "warga_rentan_terdata"):
                x = s.get(key)
                assert x is None or x == "<5" or (isinstance(x, int) and x >= 5)
        for k in fake_kv.keys("dp:rilis:*"):
            fake_kv.delete(k)


def test_endpoint_operator(api, db):
    sh = _checkin(db, [3, 4, 9])
    assert api.get("/api/ops/statistik/pengungsian").status_code == 401
    assert api.get("/api/ops/statistik/pengungsian", headers=login(api, "posko.pakem")).status_code == 403
    assert api.get("/api/ops/statistik/pengungsian", headers=login(api, "pengamat")).status_code == 403
    hb = login(api, "bpbd.sleman")
    assert api.get("/api/ops/statistik/pengungsian?region=3308", headers=hb).status_code == 403
    r = api.get("/api/ops/statistik/pengungsian", headers=hb)
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert all(s["region_id"].startswith("3404") for s in d["pengungsian"] + d["kecamatan"])
    row = next(s for s in d["pengungsian"] if s["id"] == str(sh.id))
    assert row["jiwa"] == 16 and row["jiwa_terjepit"] == 13 and row["kk"] == 3 and "publik" in row
    assert d["rilis"] and d["rilis_baru_dibuat"] is True and d["anggaran"]["sisa"] == 3.0
    assert sum(k["rentan"] for k in d["kecamatan"]) > 0       # 144 KK sintetis memuat warga rentan
    assert d["simpangan_baku_noise"]["jiwa_per_pengungsian"] > 0
    ha = login(api, "admin")
    da = api.get("/api/ops/statistik/pengungsian", headers=ha).json()["data"]
    assert da["rilis"]["id"] == d["rilis"]["id"] and da["rilis_baru_dibuat"] is False
    assert any(not s["region_id"].startswith("3404") for s in da["pengungsian"])
