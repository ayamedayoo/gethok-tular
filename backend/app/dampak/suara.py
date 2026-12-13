"""Pengumuman suara: naskah F17 diubah menjadi audio WAV untuk pengeras suara masjid atau HT.

Mesin bawaan eSpeak NG (GPL-3.0, paket Debian `espeak-ng`, suara `id`). Piper (GPL-3.0) bisa dipakai bila
operator memasang suara yang lisensinya sesuai: suara Indonesia resmi Piper (`id_ID-news_tts`) dilatih dari
dataset CC BY-NC-SA, jadi tidak dipasang bawaan. Teks tidak diubah; audio hanya membacakan naskah.
Hasil disimpan per hash teks sehingga naskah yang sama tidak disintesis ulang.
"""
from __future__ import annotations

import hashlib
import io
import shutil
import subprocess
import tempfile
import wave
from collections.abc import Callable
from pathlib import Path

from app.core.config import get_settings

MAX_CHARS = 2000


class TTSUnavailable(RuntimeError):
    pass


Synth = Callable[[str], bytes]
_override: Synth | None = None


def set_synth(fn: Synth | None) -> None:
    """Untuk pengujian."""
    global _override
    _override = fn


def _espeak(text: str) -> bytes:
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        raise TTSUnavailable("eSpeak NG belum terpasang di server")
    st = get_settings()
    # Tulis ke berkas (-w): mode --stdout memberi header WAV dengan panjang palsu.
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "a.wav"
        res = subprocess.run([exe, "-v", st.tts_espeak_voice, "-s", str(st.tts_speed_wpm), "-w", str(out)],
                             input=text.encode("utf-8"), capture_output=True, timeout=60, check=False)
        wav = out.read_bytes() if out.exists() else b""
    if res.returncode != 0 or not wav.startswith(b"RIFF"):
        raise TTSUnavailable("eSpeak NG gagal membuat audio")
    return wav


def _piper(text: str) -> bytes:
    st = get_settings()
    if not st.tts_piper_voice or not Path(st.tts_piper_voice).exists():
        raise TTSUnavailable("Suara Piper belum dipasang (TTS_PIPER_VOICE)")
    try:
        from piper import PiperVoice
    except ImportError as exc:
        raise TTSUnavailable("Paket piper-tts belum terpasang") from exc
    voice = PiperVoice.load(str(st.tts_piper_voice))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        voice.synthesize_wav(text, wf)
    return buf.getvalue()


def engine_name() -> str:
    return "uji" if _override else get_settings().tts_engine


def synthesize(text: str) -> tuple[bytes, bool]:
    """Kembalikan (wav, dari_cache)."""
    text = " ".join(text.split())[:MAX_CHARS]
    if not text:
        raise ValueError("naskah kosong")
    st = get_settings()
    key = hashlib.sha256(f"{engine_name()}|{st.tts_espeak_voice}|{st.tts_speed_wpm}|{text}".encode()).hexdigest()
    path = Path(st.tts_dir) / f"{key[:32]}.wav"
    if path.exists():
        return path.read_bytes(), True
    if _override:
        wav = _override(text)
    elif st.tts_engine == "piper":
        wav = _piper(text)
    elif st.tts_engine == "espeak":
        wav = _espeak(text)
    else:
        raise TTSUnavailable("Pengumuman suara dimatikan (TTS_ENGINE=none)")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(wav)
    tmp.replace(path)
    return wav, False


def duration_s(wav: bytes) -> float | None:
    try:
        with wave.open(io.BytesIO(wav)) as wf:
            return round(wf.getnframes() / float(wf.getframerate()), 1)
    except (wave.Error, EOFError, ZeroDivisionError):
        return None
