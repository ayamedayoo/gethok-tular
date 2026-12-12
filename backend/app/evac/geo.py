"""Geometri sederhana untuk zona dan rute (SRID 4326, koordinat lng/lat).

Lingkaran dan irisan dibuat dengan pendekatan sferis lokal; galat < 0,5% untuk radius puluhan km,
cukup untuk zona kerja operator yang memang diberi label "bukan peta resmi".
"""
from __future__ import annotations

import math

from shapely.geometry import MultiPolygon, Point, Polygon, mapping, shape
from shapely.geometry.base import BaseGeometry

KM_PER_DEG_LAT = 110.574


def km_per_deg_lng(lat: float) -> float:
    return 111.320 * math.cos(math.radians(lat))


def offset(lat: float, lng: float, km: float, bearing_deg: float) -> tuple[float, float]:
    """Titik sejauh `km` dari (lat, lng) ke arah azimut (0 = utara, searah jarum jam). Hasil (lng, lat)."""
    b = math.radians(bearing_deg)
    dlat = km * math.cos(b) / KM_PER_DEG_LAT
    dlng = km * math.sin(b) / km_per_deg_lng(lat)
    return lng + dlng, lat + dlat


def circle(lat: float, lng: float, km: float, n: int = 72) -> Polygon:
    return Polygon([offset(lat, lng, km, 360.0 * i / n) for i in range(n)])


def sector(lat: float, lng: float, km: float, from_deg: float, to_deg: float, step: float = 5.0) -> Polygon:
    """Irisan lingkaran dari azimut `from_deg` searah jarum jam sampai `to_deg`."""
    span = (to_deg - from_deg) % 360 or 360.0
    k = max(2, int(span / step) + 1)
    arc = [offset(lat, lng, km, from_deg + span * i / (k - 1)) for i in range(k)]
    return Polygon([(lng, lat), *arc])


def as_multi(g: BaseGeometry) -> MultiPolygon:
    if isinstance(g, MultiPolygon):
        return g
    if isinstance(g, Polygon):
        return MultiPolygon([g])
    polys = [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon)]
    return MultiPolygon(polys)


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def buffer_m(g: BaseGeometry, meters: float) -> BaseGeometry:
    """Buffer dalam meter dengan skala derajat di lintang pusat geometri."""
    c = g.centroid
    deg = meters / 1000.0 / ((KM_PER_DEG_LAT + km_per_deg_lng(c.y)) / 2)
    return g.buffer(deg, quad_segs=8)


def exit_point(zone: BaseGeometry, lat: float, lng: float, margin_m: float = 200.0) -> tuple[float, float]:
    """Titik terdekat di luar zona dari (lat, lng): titik batas terdekat lalu digeser `margin_m` menjauh."""
    from shapely.ops import nearest_points

    p = Point(lng, lat)
    b = nearest_points(zone.boundary, p)[0]
    dx = (b.x - lng) * km_per_deg_lng(lat)
    dy = (b.y - lat) * KM_PER_DEG_LAT
    d = math.hypot(dx, dy) or 1e-9
    bearing = math.degrees(math.atan2(dx, dy))
    out_lng, out_lat = offset(b.y, b.x, margin_m / 1000.0, bearing if d > 1e-6 else 0.0)
    return out_lat, out_lng


def geojson(g: BaseGeometry) -> dict:
    return mapping(g)


def from_geojson(d: dict) -> BaseGeometry:
    return shape(d)
