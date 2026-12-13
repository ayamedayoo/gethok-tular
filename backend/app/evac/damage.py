"""Laporan kerusakan (F24): foto + lokasi dari petugas, saran kategori dari OpenCLIP zero-shot.

- Validasi R17: JPEG/PNG/WebP, <= 5 MB, cek magic bytes, lalu dibuka dan disimpan ulang dengan Pillow.
  Simpan ulang membuang EXIF (termasuk GPS dan model HP) dan menolak berkas yang bukan gambar.
- Foto disimpan di luar repo (DAMAGE_DIR) dan hanya bisa dibuka lewat endpoint ops berotorisasi.
- Saran kategori ringan/sedang/berat HANYA draf. Kategori final ditetapkan petugas lewat verifikasi.
- OpenCLIP (MIT) dengan bobot LAION (MIT) bersifat opsional: tanpa paket `clip`, laporan tetap tersimpan
  dengan saran kosong.
"""
from __future__ import annotations

import io
import logging
import threading
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from geoalchemy2.shape import from_shape, to_shape
from PIL import Image, ImageOps, UnidentifiedImageError
from shapely.geometry import Point
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.envelope import iso
from app.core.models import DamageReport

log = logging.getLogger("evac.damage")
LABEL = "draf, diverifikasi petugas"
CATEGORIES = ("ringan", "sedang", "berat")
MAX_BYTES = 5 * 1024 * 1024
MAX_SIDE = 1600
MAGIC = {"jpeg": (b"\xff\xd8\xff",), "png": (b"\x89PNG\r\n\x1a\n",), "webp": (b"RIFF",)}

# Prompt bahasa Inggris: CLIP dilatih terutama dengan teks Inggris. Beberapa prompt per kelas dirata-ratakan.
PROMPTS = {
    "ringan": ["a photo of a house with minor damage, roof covered by a thin layer of volcanic ash",
               "a photo of a building that is mostly intact with light damage"],
    "sedang": ["a photo of a house with a partially collapsed roof and cracked walls",
               "a photo of a damaged building with broken roof tiles and heavy ash"],
    "berat": ["a photo of a destroyed house, a completely collapsed building",
              "a photo of a house buried by volcanic ash and debris"],
    "_lain": ["a photo of a person", "a photo of a document or screenshot", "a photo of food",
              "a photo of an empty landscape without buildings"],
}


class DamageError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


# ======================= validasi & simpan foto =======================
def sniff(data: bytes) -> str | None:
    for kind, sigs in MAGIC.items():
        if any(data.startswith(s) for s in sigs):
            if kind == "webp" and data[8:12] != b"WEBP":
                continue
            return kind
    return None


def clean_image(data: bytes) -> Image.Image:
    if len(data) > MAX_BYTES:
        raise DamageError(413, "too_large", "Foto lebih dari 5 MB.")
    if not sniff(data):
        raise DamageError(415, "type", "Foto harus JPEG, PNG, atau WebP.")
    try:
        with Image.open(io.BytesIO(data)) as probe:
            probe.verify()
        img = Image.open(io.BytesIO(data))
        img = ImageOps.exif_transpose(img)      # hormati orientasi, lalu EXIF dibuang saat disimpan ulang
        img = img.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise DamageError(415, "type", "Berkas bukan gambar yang valid.") from exc
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    return img


def store(img: Image.Image, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{uuid.uuid4().hex}.jpg"
    img.save(path, "JPEG", quality=85, optimize=True)   # tanpa exif=: metadata tidak ikut tersimpan
    return path


# ======================= OpenCLIP (opsional) =======================
Classifier = Callable[[Image.Image], dict[str, float]]
_classifier: Classifier | None = None
_loaded = False
_lock = threading.Lock()


def set_classifier(fn: Classifier | None, loaded: bool = True) -> None:
    global _classifier, _loaded
    _classifier, _loaded = fn, loaded


def _load_openclip() -> Classifier | None:
    from app.core.config import get_settings
    st = get_settings()
    if not st.damage_clip_enabled:
        return None
    try:
        import open_clip
        import torch
    except ImportError:
        log.warning("open_clip tidak terpasang; saran kategori kerusakan dimatikan")
        return None
    model, _, preprocess = open_clip.create_model_and_transforms(st.damage_clip_model,
                                                                 pretrained=st.damage_clip_pretrained)
    model.eval()
    tokenizer = open_clip.get_tokenizer(st.damage_clip_model)
    labels = [k for k, ps in PROMPTS.items() for _ in ps]
    with torch.no_grad():
        text = model.encode_text(tokenizer([p for ps in PROMPTS.values() for p in ps]))
        text = text / text.norm(dim=-1, keepdim=True)

    def classify(img: Image.Image) -> dict[str, float]:
        with torch.no_grad():
            feat = model.encode_image(preprocess(img).unsqueeze(0))
            feat = feat / feat.norm(dim=-1, keepdim=True)
            probs = (100.0 * feat @ text.T).softmax(dim=-1)[0].tolist()
        out: dict[str, float] = {}
        for k, p in zip(labels, probs, strict=True):
            out[k] = out.get(k, 0.0) + p
        return out

    log.info("OpenCLIP %s/%s dimuat", st.damage_clip_model, st.damage_clip_pretrained)
    return classify


def classifier() -> Classifier | None:
    global _classifier, _loaded
    if _loaded:
        return _classifier
    with _lock:
        if not _loaded:
            try:
                _classifier = _load_openclip()
            except Exception as exc:  # noqa: BLE001 - model gagal dimuat tidak boleh menggagalkan laporan
                log.error("OpenCLIP gagal dimuat: %s", exc)
                _classifier = None
            _loaded = True
    return _classifier


def suggest(img: Image.Image) -> tuple[str | None, dict | None]:
    fn = classifier()
    if fn is None:
        return None, None
    raw = fn(img)
    building = sum(raw.get(c, 0.0) for c in CATEGORIES)
    scores = {c: round(raw.get(c, 0.0) / building, 3) if building else 0.0 for c in CATEGORIES}
    meta = {"scores": scores, "building_likelihood": round(building, 3)}
    if building < 0.5:
        return None, {**meta, "note": "Foto tampaknya bukan bangunan; tidak ada saran kategori."}
    return max(scores, key=scores.get), meta


# ======================= data =======================
def report_dict(r: DamageReport) -> dict:
    p = to_shape(r.geom)
    return {"id": str(r.id), "lat": round(p.y, 6), "lng": round(p.x, 6), "region_id": r.region_id,
            "suggested_category": r.suggested_category, "suggestion": r.scores, "suggestion_label": LABEL,
            "verified_category": r.verified_category, "verified_at": iso(r.verified_at),
            "status": "terverifikasi" if r.verified_category else "draf",
            "note": r.note, "created_at": iso(r.created_at), "photo_url": f"/api/ops/damage/{r.id}/photo",
            "simulated": bool(r.simulation_run)}


def create(db: Session, data: bytes, lat: float, lng: float, region_id: str, note: str | None,
           user_id: uuid.UUID, run: str, directory: Path) -> DamageReport:
    img = clean_image(data)
    category, meta = suggest(img)
    path = store(img, directory)
    r = DamageReport(geom=from_shape(Point(lng, lat), srid=4326), photo_path=str(path), suggested_category=category,
                     scores=meta, region_id=region_id, note=(note or None), reported_by=user_id, simulation_run=run)
    db.add(r)
    db.commit()
    return r


def list_reports(db: Session, can_access, run: str, status: str | None = None) -> list[dict]:
    q = select(DamageReport).where(DamageReport.simulation_run == run).order_by(DamageReport.created_at.desc())
    if status == "draf":
        q = q.where(DamageReport.verified_category.is_(None))
    elif status == "terverifikasi":
        q = q.where(DamageReport.verified_category.is_not(None))
    return [report_dict(r) for r in db.scalars(q.limit(500)).all() if not r.region_id or can_access(r.region_id)]


def verify(db: Session, r: DamageReport, category: str, user_id: uuid.UUID) -> DamageReport:
    r.verified_category, r.verified_by, r.verified_at = category, user_id, datetime.now(timezone.utc)
    db.commit()
    return r
