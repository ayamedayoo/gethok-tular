"""Mesin pencocok kabar ke kecamatan (PRD F04). Fungsi murni, tanpa DB, supaya mudah diuji.

| Jenis | Kecamatan relevan |
|---|---|
| VAR/VEN/VONA/LAPSUS gunung X | titik terdaftar (titik referensi kecamatan, pengungsian) dengan
  my-location.volcano.namobj == X, atau beririsan dengan zona resmi/zona kerja disetujui untuk X |
| EQ | kecamatan di kab/kota yang disebut laporan; bila berpotensi tsunami, kecamatan dengan
  tsunami != null di provinsi yang sama |
| GM | kecamatan di kab/kota lokasi kejadian |
"""
from __future__ import annotations

from dataclasses import dataclass, field

from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry

from app.alerts.normalize import Candidate
from app.magma.service import norm_name


@dataclass
class District:
    id: str
    name: str
    city_id: str
    city_name: str
    province_id: str
    ref: tuple[float, float] | None = None              # (lat, lng)
    hazard: dict | None = None                          # data my-location di titik referensi
    point_hazards: list[dict] = field(default_factory=list)  # my-location di pengungsian terdaftar
    points: list[tuple[float, float]] = field(default_factory=list)


@dataclass
class Zone:
    volcano_code: str | None
    geom: BaseGeometry


def _volcano_of(h: dict | None) -> str:
    return norm_name(((h or {}).get("volcano") or {}).get("namobj"))


def _city_key(name: str) -> str:
    n = norm_name(name)
    for p in ("KABUPATEN ", "KOTA ", "KAB "):
        if n.startswith(p):
            return n[len(p):]
    return n


def match(c: Candidate, districts: list[District], zones: list[Zone],
          volcano_names: dict[str, str]) -> list[tuple[str, str]]:
    out: dict[str, str] = {}
    if c.source_type in ("VAR", "VEN", "VONA", "LAPSUS") and c.volcano_code:
        target = norm_name(volcano_names.get(c.volcano_code) or c.meta.get("volcano_name"))
        zs = [z.geom for z in zones if z.volcano_code == c.volcano_code]
        for d in districts:
            if target and (_volcano_of(d.hazard) == target or any(_volcano_of(h) == target for h in d.point_hazards)):
                out[d.id] = f"titik terdaftar berada di zona gunung api {target} (my-location)"
                continue
            pts = ([d.ref] if d.ref else []) + d.points
            if zs and any(g.intersects(Point(lng, lat)) for g in zs for (lat, lng) in pts):
                out[d.id] = f"titik terdaftar beririsan dengan zona gunung {c.volcano_code}"
    elif c.source_type == "EQ":
        place = norm_name(c.meta.get("place"))
        hit_prov = set()
        for d in districts:
            if place and (place in _city_key(d.city_name) or _city_key(d.city_name) in place):
                out[d.id] = f"kab/kota disebut di laporan gempa ({c.meta.get('place')})"
                hit_prov.add(d.province_id)
        if c.meta.get("tsunami_potential"):
            for d in districts:
                if d.province_id in hit_prov and (d.hazard or {}).get("tsunami") is not None:
                    out.setdefault(d.id, "zona tsunami di provinsi yang sama (laporan berpotensi tsunami)")
    elif c.source_type == "GM":
        wanted = {_city_key(x) for x in c.meta.get("cities", [])}
        for d in districts:
            if _city_key(d.city_name) in wanted:
                out[d.id] = "kab/kota lokasi kejadian gerakan tanah"
    return sorted(out.items())
