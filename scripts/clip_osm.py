"""Potong ekstrak OSM (mis. Geofabrik java-latest.osm.pbf) menjadi jalan di kotak wilayah demo, untuk Valhalla.

Membangun tile Valhalla untuk seluruh Jawa butuh RAM > 8 GB. Wilayah demo cukup kotak sekitar gunung.
Hanya way bertag `highway` (beserta node yang dirujuk) yang disimpan.

    pip install osmium            # pyosmium, BSD-2-Clause (alat pengembangan, bukan dependensi runtime)
    python scripts/clip_osm.py java-latest.osm.pbf merapi.osm.pbf --bbox 110.20,-7.85,110.65,-7.40

Data: © OpenStreetMap contributors, ODbL 1.0. Hasil potongan juga berlisensi ODbL (lihat docs/DEPENDENCIES.md).
"""
from __future__ import annotations

import argparse
import time

import osmium


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--bbox", default="110.20,-7.85,110.65,-7.40", help="minlng,minlat,maxlng,maxlat")
    a = ap.parse_args()
    x0, y0, x1, y1 = (float(v) for v in a.bbox.split(","))
    t = time.time()
    inside: set[int] = set()
    for n in osmium.FileProcessor(a.src, osmium.osm.NODE):
        loc = n.location
        if loc.valid() and x0 <= loc.lon <= x1 and y0 <= loc.lat <= y1:
            inside.add(n.id)
    print(f"node di kotak: {len(inside):,} ({time.time() - t:.0f} dtk)")
    ways = 0
    with osmium.BackReferenceWriter(a.dst, ref_src=a.src, overwrite=True) as w:
        for way in osmium.FileProcessor(a.src, osmium.osm.WAY).with_filter(osmium.filter.KeyFilter("highway")):
            if any(r.ref in inside for r in way.nodes):
                w.add_way(way)
                ways += 1
    print(f"way jalan: {ways:,}; selesai {time.time() - t:.0f} dtk -> {a.dst}")


if __name__ == "__main__":
    main()
