"""Mata Kedua (PRD F23, P2) — khusus peran pengamat/admin.

- Maksimal 3 kamera (VISUAL_CAMERAS), satu panggilan `visual/{id}/detail` per kamera per 10 menit.
- Frame baru diunduh sekali (URL frame immutable), disimpan di luar repo maks 72 jam.
- Penanda "perubahan visual pada frame ini" = selisih terhadap median frame pada jam yang sama.
- Tidak ada notifikasi ke warga, tidak ada level, tidak ada kata "erupsi".
Mati secara bawaan sampai panitia menjawab pertanyaan penyimpanan frame (PRD Bagian 22).
"""
from __future__ import annotations

import hashlib
import io
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx
import numpy as np
from PIL import Image
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.models import VisualFrame
from app.magma.client import MagmaClient

log = logging.getLogger("visual")
ALLOWED_FRAME_HOSTS = {"vsi.esdm.go.id", "magma.vsi.esdm.go.id"}
THRESHOLD = 0.12
SIZE = (160, 90)
MAX_CAMERAS = 3
LABEL = "perubahan visual pada frame ini"


def cameras() -> list[str]:
    return [c.strip() for c in get_settings().visual_cameras.split(",") if c.strip()][:MAX_CAMERAS]


def to_vec(img_bytes: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(img_bytes)).convert("L").resize(SIZE)
    return np.asarray(img, dtype=np.float32) / 255.0


def change_score(current: np.ndarray, history: list[np.ndarray]) -> float | None:
    """Rata-rata selisih absolut terhadap median piksel frame historis (0..1)."""
    if len(history) < 3:
        return None
    median = np.median(np.stack(history), axis=0)
    return float(np.mean(np.abs(current - median)))


def _history(db: Session, cam: str, at: datetime) -> list[np.ndarray]:
    since = at - timedelta(hours=get_settings().visual_retention_h)
    rows = db.scalars(select(VisualFrame).where(VisualFrame.camera_id == cam, VisualFrame.captured_at >= since,
                                                VisualFrame.captured_at < at)).all()
    out = []
    for r in rows:
        dh = abs(r.captured_at.astimezone(timezone.utc).hour - at.astimezone(timezone.utc).hour)
        if min(dh, 24 - dh) <= 1 and Path(r.path).exists():
            out.append(to_vec(Path(r.path).read_bytes()))
    return out


def poll(db: Session, client: MagmaClient, http: httpx.Client | None = None) -> int:
    st = get_settings()
    if st.magma_mode != "live":
        return 0
    saved = 0
    base = Path(st.visual_dir)
    base.mkdir(parents=True, exist_ok=True)
    for cam in cameras():
        r = client.get(f"/api/v2/volcano/visual/{cam}/detail", ttl_s=540)
        data = (r.payload or {}).get("data") or {}
        for url in data.get("urls", [])[:1]:
            if urlparse(url).hostname not in ALLOWED_FRAME_HOSTS:
                continue
            if db.scalar(select(VisualFrame).where(VisualFrame.camera_id == cam, VisualFrame.frame_url == url)):
                continue
            if client.quota:
                client.quota.acquire("visual_frame", 2)
            resp = (http or httpx.Client(timeout=20)).get(url)
            if resp.status_code != 200 or not resp.headers.get("content-type", "").startswith("image/"):
                continue
            at = datetime.fromisoformat(data["captured_at"].replace("Z", "+00:00"))
            path = base / cam.replace(":", "_") / (hashlib.sha256(url.encode()).hexdigest()[:16] + ".jpg")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(resp.content)
            score = change_score(to_vec(resp.content), _history(db, cam, at))
            db.add(VisualFrame(camera_id=cam, frame_url=url, path=str(path), captured_at=at,
                               change_score=score, changed=bool(score is not None and score > THRESHOLD)))
            saved += 1
    db.commit()
    return saved


def cleanup(db: Session) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=get_settings().visual_retention_h)
    old = db.scalars(select(VisualFrame).where(VisualFrame.captured_at < cutoff)).all()
    for r in old:
        Path(r.path).unlink(missing_ok=True)
    db.execute(delete(VisualFrame).where(VisualFrame.captured_at < cutoff))
    db.commit()
    return len(old)


def timelapse(db: Session, cam: str, hours: int = 24) -> list[dict]:
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    rows = db.scalars(select(VisualFrame).where(VisualFrame.camera_id == cam, VisualFrame.captured_at >= since)
                      .order_by(VisualFrame.captured_at)).all()
    return [{"id": r.id, "captured_at": r.captured_at.isoformat(), "frame_url": r.frame_url,
             "change_score": float(r.change_score) if r.change_score is not None else None,
             "flag": LABEL if r.changed else None} for r in rows]
