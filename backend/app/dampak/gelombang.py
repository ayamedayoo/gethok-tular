"""Kentongan Suara Digital: data lewat bunyi (data-over-sound) dengan 16-FSK.

Setelah pengumuman suara, pengeras suara masjid/balai desa memutar rangkaian nada pendek (±6 detik).
HP warga yang membuka halaman /dengar menangkapnya lewat mikrofon dan menampilkan ringkasan kabar beserta
kode cek, tanpa internet, tanpa pulsa, tanpa memasang aplikasi. Kode cek bisa dicocokkan di /cek
setelah sinyal kembali.

Modulasi (sama persis dengan dekoder JavaScript di frontend `src/lib/dengar.ts`):
- 16 nada, F0 = 1875 Hz, jarak 125 Hz (1875–3750 Hz): rentang yang masih dihasilkan corong toa dengan baik
  dan jauh dari dengung listrik/mesin. Satu nada = 4 bit (nibble), simbol 100 ms dengan tepi cosinus 8 ms.
- Bingkai: pembuka [15, 0, 15, 0] -> panjang (1 bita, 2 nibble) -> data ASCII -> CRC-16/CCITT-FALSE (4 nibble).
- Nibble ditulis bit tinggi dahulu.
Dekoder menyapu pergeseran waktu 5 ms untuk mencari pembuka, lalu memilih nada terkuat per simbol (Goertzel).
CRC menolak pesan yang rusak; dekoder tidak pernah menampilkan pesan yang CRC-nya salah.
"""
from __future__ import annotations

import io
import wave

import numpy as np

RATE = 16000
SYMBOL_S = 0.100
FADE_S = 0.008
F0 = 1875.0
DF = 125.0
N_TONES = 16
PREAMBLE = [15, 0, 15, 0]
MAX_LEN = 120
AMPLITUDE = 0.6


def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def _nibbles(data: bytes) -> list[int]:
    out = []
    for b in data:
        out += [b >> 4, b & 0xF]
    return out


def frame(text: str) -> list[int]:
    data = text.encode("ascii", "ignore")[:MAX_LEN]
    c = crc16(data)
    return PREAMBLE + _nibbles(bytes([len(data)])) + _nibbles(data) + _nibbles(bytes([c >> 8, c & 0xFF]))


def encode(text: str, rate: int = RATE) -> np.ndarray:
    n = int(round(SYMBOL_S * rate))
    t = np.arange(n) / rate
    fade = int(FADE_S * rate)
    env = np.ones(n)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fade))
    env[:fade], env[-fade:] = ramp, ramp[::-1]
    sym = [AMPLITUDE * env * np.sin(2 * np.pi * (F0 + DF * k) * t) for k in range(N_TONES)]
    lead = np.zeros(int(0.3 * rate))
    return np.concatenate([lead] + [sym[k] for k in frame(text)] + [lead])


def to_wav(samples: np.ndarray, rate: int = RATE) -> bytes:
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


def read_wav(blob: bytes) -> tuple[np.ndarray, int]:
    with wave.open(io.BytesIO(blob), "rb") as w:
        rate, ch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width != 2:
        raise ValueError("hanya WAV 16-bit")
    x = np.frombuffer(raw, dtype="<i2").astype(float) / 32768
    return (x.reshape(-1, ch).mean(axis=1) if ch > 1 else x), rate


def append_after(speech_wav: bytes, text: str, gap_s: float = 0.8) -> bytes:
    """Tempel sinyal data sesudah pengumuman suara (rate disamakan dengan WAV pengumuman)."""
    x, rate = read_wav(speech_wav)
    return to_wav(np.concatenate([x, np.zeros(int(gap_s * rate)), encode(text, rate)]), rate)


# ---------------- dekoder (rujukan untuk test; frontend memakai algoritma yang sama) ----------------
def _powers(x: np.ndarray, start: int, n: int, rate: int) -> np.ndarray:
    seg = x[start:start + n]
    if len(seg) < n:
        return np.zeros(N_TONES)
    seg = seg * np.hanning(n)
    t = np.arange(n) / rate
    f = F0 + DF * np.arange(N_TONES)
    return np.abs(np.exp(-2j * np.pi * np.outer(f, t)) @ seg) ** 2


def decode(x: np.ndarray, rate: int = RATE) -> str | None:
    n = int(round(SYMBOL_S * rate))
    core = int(n * 0.7)
    off = (n - core) // 2
    step = int(0.005 * rate)

    def sym(i0: int, k: int) -> np.ndarray:
        return _powers(x, i0 + k * n + off, core, rate)

    best, best_i = 0.0, -1
    for i0 in range(0, max(1, len(x) - n * 8), step):
        score = 0.0
        for k, want in enumerate(PREAMBLE):
            p = sym(i0, k)
            tot = p.sum()
            score += p[want] / tot if tot > 0 else 0
        if score > best:
            best, best_i = score, i0
    if best < 0.6 * len(PREAMBLE):
        return None
    i0 = best_i

    def nib(k: int) -> int:
        return int(np.argmax(sym(i0, k)))

    k = len(PREAMBLE)
    length = (nib(k) << 4) | nib(k + 1)
    k += 2
    if length > MAX_LEN or i0 + (k + 2 * length + 4) * n > len(x) + n:
        return None
    data = bytes(((nib(k + 2 * j) << 4) | nib(k + 2 * j + 1)) for j in range(length))
    k += 2 * length
    got = (nib(k) << 12) | (nib(k + 1) << 8) | (nib(k + 2) << 4) | nib(k + 3)
    if got != crc16(data):
        return None
    return data.decode("ascii", "replace")


def payload(alert, region_id: str) -> str:
    """Isi ringkas: GT|<kode cek>|<gunung>|<waktu WIB>|<kecamatan>[|SIM]. ±40 karakter, ±6 detik bunyi."""
    from app.alerts.formats import local_time
    vname = ((alert.meta or {}).get("volcano_name") or alert.volcano_code or alert.source_type).upper()
    when = local_time(alert.source_issued_at, (alert.meta or {}).get("tz", "WIB")).rsplit(" ", 1)[0]
    parts = ["GT", alert.short_code[:8], vname[:16], when, region_id]
    if alert.simulated:
        parts.append("SIM")
    return "|".join(parts)
