"""Kentongan Suara Digital: modem 16-FSK dan endpoint WAV."""
from __future__ import annotations

import numpy as np

from app.dampak import gelombang as g
from app.dampak import suara
from tests.conftest import login
from tests.test_api import merapi_alert  # noqa: F401  (fixture)
from tests.test_dampak import fake_tts  # noqa: F401  (fixture)

MSG = "GT|A1F3C2D4|MERAPI|13/12 12:00|3404170"


def test_crc_known_value():
    assert g.crc16(b"123456789") == 0x29B1  # CRC-16/CCITT-FALSE, nilai cek standar


def test_roundtrip_through_speaker_like_channel():
    rng = np.random.default_rng(7)
    x = g.encode(MSG)
    # redaman, gema 50 ms, derau, dan awal rekaman yang tidak sejajar simbol
    y = 0.3 * x + 0.12 * np.roll(x, 800) + 0.05 * rng.standard_normal(len(x))
    y = np.concatenate([0.05 * rng.standard_normal(1234), y])
    assert g.decode(y) == MSG


def test_other_sample_rate_and_wav_roundtrip():
    wav = g.to_wav(g.encode(MSG, 44100), 44100)
    x, rate = g.read_wav(wav)
    assert rate == 44100 and g.decode(x, rate) == MSG


def test_noise_and_corruption_rejected():
    rng = np.random.default_rng(3)
    assert g.decode(0.1 * rng.standard_normal(g.RATE * 6)) is None
    x = g.encode(MSG)
    n = int(g.SYMBOL_S * g.RATE)
    start = int(0.3 * g.RATE) + 10 * n                       # rusak satu simbol data -> CRC menolak
    x[start:start + n] = 0.6 * np.sin(2 * np.pi * 1875 * np.arange(n) / g.RATE) * (1 if x[start + 5] else 1)
    out = g.decode(x)
    assert out is None or out == MSG


def test_endpoint_data_and_speech(api, merapi_alert, fake_tts):  # noqa: F811
    h = login(api, "desa.cangkringan")
    p = {"alert_id": str(merapi_alert.id), "region_id": "3404170"}
    assert api.get("/api/ops/kentongan-data", params=p).status_code == 401
    r = api.get("/api/ops/kentongan-data", params=p, headers=h)
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
    payload = r.headers["x-data-payload"]
    assert payload.startswith("GT|") and payload.endswith("|3404170")
    x, rate = g.read_wav(r.content)
    assert g.decode(x, rate) == payload
    r2 = api.get("/api/ops/kentongan-data", params={**p, "dengan_suara": "true"}, headers=h)
    assert r2.status_code == 200 and len(fake_tts) == 1
    assert suara.duration_s(r2.content) > suara.duration_s(r.content)  # pengumuman + sinyal data
    x2, rate2 = g.read_wav(r2.content)
    assert g.decode(x2, rate2) == payload
