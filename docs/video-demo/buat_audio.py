"""Musik latar dan efek suara sintetis untuk video demo 5 menit (karya sendiri, tanpa unduhan).

Membaca demo5/adegan.json untuk waktu adegan, menulis demo5/assets/latar.wav (44,1 kHz stereo).
"""
import json
import wave
from pathlib import Path

import numpy as np

P = Path(r"D:/Lomba/MAGMA-API-Hackathon-2026/video-tutorial/demo5")
SR = 44100
rng = np.random.default_rng(7)
adegan = {a["id"]: a for a in json.loads((P / "adegan.json").read_text(encoding="utf-8"))}
TOTAL = sum(a["durasi"] for a in adegan.values())
N = int(TOTAL * SR) + SR
musik = np.zeros((N, 2))
efek = np.zeros((N, 2))


def t0(cid, dt=0.0):
    return adegan[cid]["mulai"] + dt


def tambah(buf, start_s, sig, gain=1.0, pan=0.0):
    i = int(start_s * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    buf[i:i + len(sig), 0] += sig * gain * l
    buf[i:i + len(sig), 1] += sig * gain * r


def env(n, a=0.005, rel=None):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    if rel:
        e *= np.exp(-t / rel)
    return e


def nada(f, dur, harm=(1, 0.5, 0.25), rel=None, a=0.005):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = sum(h * np.sin(2 * np.pi * f * (k + 1) * t) for k, h in enumerate(harm))
    return s * env(n, a, rel)


def lowpass(x, alpha):
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):  # dipakai hanya untuk sinyal pendek
        acc += alpha * (x[i] - acc)
        y[i] = acc
    return y


def derau(dur):
    return rng.standard_normal(int(dur * SR))


# ---------- intensitas musik per adegan (0..1) ----------
INT = {"pembuka": 0.35, "celah": 0.55, "arsitektur": 0.7, "status": 0.5, "kabar": 0.5, "lokasirute": 0.55,
       "smswa": 0.7, "kentongan": 0.85, "masjid": 0.45, "videotron": 0.65, "darurat": 0.7, "petugas": 0.7,
       "evakuasi": 0.9, "sains": 0.8, "efektivitas": 0.75, "penutup": 0.4}
BPM = 100
BEAT = 60 / BPM
# progresi D minor: Dm - Bb - F - C (akar)
AKAR = [73.42, 58.27, 87.31, 65.41]
NADA_POLA = [146.83, 146.83, 174.61, 146.83, 220.0, 146.83, 196.0, 174.61]


def intensitas(t):
    for a in adegan.values():
        if a["mulai"] <= t < a["mulai"] + a["durasi"]:
            return INT[a["id"]]
    return 0.3


# ---------- drone (pad rendah) ----------
t = np.arange(N) / SR
bar = np.floor(t / (BEAT * 8)).astype(int) % 4
f_akar = np.array(AKAR)[bar]
fase = 2 * np.pi * np.cumsum(f_akar) / SR
lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t)
pad = (np.sin(fase) + 0.45 * np.sin(2 * fase) + 0.3 * np.sin(1.5 * fase) + 0.2 * np.sin(3.01 * fase)) * lfo
ints = np.array([intensitas(x) for x in np.arange(0, TOTAL + 1, 0.05)])
ints_s = np.interp(t, np.arange(0, TOTAL + 1, 0.05)[: len(ints)], ints)
pad *= 0.16 * (0.6 + 0.6 * ints_s)
musik[:, 0] += pad
musik[:, 1] += np.roll(pad, 300)

# ---------- ostinato 1/8 ----------
k = 0
x = 0.0
while x < TOTAL:
    I = intensitas(x)
    if I >= 0.45:
        b = int(x / (BEAT * 8)) % 4
        geser = [1.0, 0.7937, 1.1892, 0.8909][b]  # ikut akar progresi
        f = NADA_POLA[k % 8] * geser
        s = nada(f, BEAT * 0.5, (1, 0.35, 0.18, 0.08), rel=0.11)
        tambah(musik, x, s, 0.075 * I, pan=0.25 if k % 2 else -0.25)
    k += 1
    x += BEAT / 2

# ---------- perkusi: taiko + hi-hat ----------
def taiko():
    n = int(0.7 * SR)
    tt = np.arange(n) / SR
    f = 52 + 70 * np.exp(-tt * 18)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 6)
    s += 0.25 * rng.standard_normal(n) * np.exp(-tt * 40)
    return s


def hihat():
    s = derau(0.06)
    s = s - lowpass(s, 0.35)
    return s * env(len(s), 0.001, 0.015)


TK, HH = taiko(), hihat()
x, k = 0.0, 0
while x < TOTAL:
    I = intensitas(x)
    langkah = k % 16
    if I >= 0.5 and langkah in (0, 8):
        tambah(musik, x, TK, 0.42 * I)
    if I >= 0.75 and langkah in (6, 11, 14):
        tambah(musik, x, TK, 0.25 * I)
    if I >= 0.55 and langkah % 2 == 1:
        tambah(musik, x, HH, 0.09 * I, pan=0.4)
    k += 1
    x += BEAT / 4

# ---------- penutup: akor mayor mengembang ----------
s0 = t0("penutup")
for f in (146.83, 220.0, 293.66, 369.99):
    s = nada(f, 9, (1, 0.3, 0.1), a=1.5) * np.exp(-np.arange(int(9 * SR)) / SR / 5)
    tambah(musik, s0 + 0.3, s, 0.05)
for f in (110.0, 164.81, 220.0):  # efektivitas: warna lebih terang
    s = nada(f, adegan["efektivitas"]["durasi"], (1, 0.3), a=2.0) * 0.6
    tambah(musik, t0("efektivitas"), s, 0.05)

# ---------- efek ----------
def dentum():
    n = int(2.2 * SR)
    tt = np.arange(n) / SR
    f = 40 + 90 * np.exp(-tt * 9)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 2.2)
    s[: int(0.01 * SR)] += derau(0.01) * 0.6
    return s


def riser(dur=1.6):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    nz = derau(dur)
    # sapuan sederhana: derau dikalikan sinus naik
    f = 300 + 3000 * (tt / dur) ** 2
    s = nz * 0.5 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3
    return s * (tt / dur) ** 2


def whoosh(dur=0.5):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    s = derau(dur) * np.sin(np.pi * tt / dur) ** 2
    return s - np.concatenate([[0], s[:-1]]) * 0.6


def pop():
    return nada(880, 0.12, (1, 0.4), rel=0.03) + nada(1320, 0.12, (0.6,), rel=0.025)


def blip(f=1200):
    return nada(f, 0.09, (1, 0.2), rel=0.02)


def ding():
    return nada(1046.5, 0.9, (1, 0.5, 0.2, 0.1), rel=0.25) + nada(1568, 0.9, (0.4,), rel=0.18)


def ketuk():  # kentongan bambu: resonansi kayu pendek
    s = nada(620, 0.25, (1, 0.0, 0.35, 0.0, 0.15), rel=0.045) + nada(1460, 0.25, (0.4,), rel=0.02)
    s[: int(0.004 * SR)] += derau(0.004) * 0.8
    return s


def ketik():
    s = derau(0.025)
    return (s - lowpass(s, 0.5)) * env(len(s), 0.0005, 0.006)


def statis(dur):
    s = derau(dur) * (rng.random(int(dur * SR)) > 0.97)
    return s * 0.8


def nada_data(dur):  # Kentongan Suara Digital: 16 nada f = 1.875 + 125k Hz, simbol 100 ms
    out = []
    for _ in range(int(dur / 0.1)):
        f = 1875 + 125 * int(rng.integers(0, 16))
        out.append(nada(f, 0.1, (1,), a=0.004) * np.hanning(int(0.1 * SR)) ** 0.3)
    return np.concatenate(out)


DT, RS, WH = dentum(), riser(), whoosh()
# dentum + riser di pergantian adegan penting
for cid in ("celah", "arsitektur", "smswa", "kentongan", "petugas", "evakuasi", "efektivitas", "penutup"):
    tambah(efek, t0(cid) - 1.6, RS, 0.07)
    tambah(efek, t0(cid), DT, 0.55)
for cid in ("status", "kabar", "lokasirute", "masjid", "videotron", "darurat", "sains"):
    tambah(efek, t0(cid) + 0.5, WH, 0.12)
# pembuka: angka muncul
tambah(efek, t0("pembuka", 0.5), DT, 0.45)
tambah(efek, t0("pembuka", 5.3), DT, 0.45)
tambah(efek, t0("pembuka", 10.3), RS[::-1] * 0.5, 0.05)
# celah: kartu rantai, lalu putus (statis), logo
for i in range(4):
    tambah(efek, t0("celah", 1.2 + i * 0.9), blip(700 + i * 90), 0.18)
tambah(efek, t0("celah", 5.6), statis(0.8), 0.25)
tambah(efek, t0("celah", 9.9), DT, 0.6)
tambah(efek, t0("celah", 9.9), ding(), 0.12)
# arsitektur: kanal muncul, denyut data
for i in range(6):
    tambah(efek, t0("arsitektur", 7.9 + i * 0.35), blip(900 + i * 80), 0.12)
for t_ in (11.0, 14.0, 20.0, 23.0):
    tambah(efek, t0("arsitektur", t_), WH[::2], 0.08)
    for i in range(6):
        tambah(efek, t0("arsitektur", t_ + 1.4 + i * 0.12), blip(1500 + i * 60), 0.07, pan=0.5)
# warga: tiap poin
for cid, dts in (("status", [3.0, 4.2, 5.4]), ("kabar", [2.2, 3.6, 5.0]), ("lokasirute", [10.4, 11.6])):
    for x in dts:
        tambah(efek, t0(cid, x), blip(1100), 0.08)
# SMS: pop gelembung
for x in (1.4, 3.0, 5.2, 8.4):
    tambah(efek, t0("smswa", x), pop(), 0.22)
tambah(efek, t0("smswa", 11.5), WH, 0.12)
# kentongan: pola titir saat gelombang, ketikan pesan
KT = ketuk()
for mulai in (6.0, 9.0):
    for j in range(8):
        tambah(efek, t0("kentongan", mulai + j * 0.16), KT, 0.5, pan=-0.3 + 0.08 * j)
for j in range(64):
    tambah(efek, t0("kentongan", 7.0 + j * 0.05), ketik(), 0.12)
tambah(efek, t0("kentongan", 13.8), WH, 0.12)
# masjid: nada data asli + bisikan ketukan
tambah(efek, t0("masjid", 1.0), nada_data(4.2), 0.08)
tambah(efek, t0("masjid", 6.4), nada_data(3.0), 0.07)
# efektivitas: ding tiap centang
for i in range(6):
    tambah(efek, t0("efektivitas", 0.9 + i * 1.5), ding(), 0.07)
# evakuasi dan sains: whoosh tiap layar
for i in range(5):
    tambah(efek, t0("evakuasi", 1.0 + i * 5.8), WH, 0.1)
    tambah(efek, t0("sains", 1.2 + i * 4.4), WH, 0.09)

# ---------- campur: musik ditekan saat nada data ----------
duck = np.ones(N)
for a, b in ((t0("masjid", 0.8), t0("masjid", 9.6)),):
    i, j = int(a * SR), int(b * SR)
    duck[i:j] = 0.35
duck = np.convolve(duck, np.ones(4410) / 4410, mode="same")
campur = musik * duck[:, None] + efek
# masuk dan keluar halus
fi, fo = int(1.5 * SR), int(4 * SR)
campur[:fi] *= np.linspace(0, 1, fi)[:, None]
akhir = int(TOTAL * SR)
campur[akhir - fo:akhir] *= np.linspace(1, 0, fo)[:, None]
campur[akhir:] = 0
campur = campur[:akhir]
puncak = np.max(np.abs(campur))
campur = np.tanh(campur / puncak * 1.6) / np.tanh(1.6) * 0.89
data = (campur * 32767).astype(np.int16)
with wave.open(str(P / "assets" / "latar.wav"), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(data.tobytes())
print("latar.wav", round(TOTAL, 1), "detik")
