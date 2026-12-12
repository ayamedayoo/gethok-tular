#!/usr/bin/env python3
"""Cocokkan ID kecamatan demo (backend/seed/regions_demo.json) dengan API wilayah MAGMA.

Jalankan di server staging (MAGMA_MODE=live) dari folder backend:
    python ../scripts/sync_regions.py
Memanggil hanya 3 provinsi -> 3 kab/kota demo (6 panggilan, cache 7 hari). Mencetak selisih nama/ID;
tidak menulis file kecuali diberi --tulis.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.magma.client import get_client  # noqa: E402
from app.magma.service import MagmaService, norm_name  # noqa: E402

SEED = Path(__file__).resolve().parents[1] / "backend" / "seed" / "regions_demo.json"


def main() -> int:
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    s = MagmaService(get_client())
    changed = 0
    for city in seed["cities"]:
        live = {norm_name(c["name"]): c["id"] for c in s.cities(city["parent_id"]).data["data"]}
        cid = live.get(norm_name(city["name"]))
        if cid and cid != city["id"]:
            print(f"kab/kota {city['name']}: {city['id']} -> {cid}")
            for d in seed["districts"]:
                if d["parent_id"] == city["id"]:
                    d["parent_id"] = cid
            city["id"] = cid
            changed += 1
        dl = {norm_name(d["name"]): d["id"] for d in s.districts(city["id"]).data["data"]}
        for d in seed["districts"]:
            if d["parent_id"] != city["id"]:
                continue
            did = dl.get(norm_name(d["name"]))
            if did is None:
                print(f"  ! {d['name']} tidak ada di API wilayah")
            elif did != d["id"]:
                print(f"  kecamatan {d['name']}: {d['id']} -> {did}")
                d["id"] = did
                changed += 1
    print(f"{changed} perubahan")
    if changed and "--tulis" in sys.argv:
        SEED.write_text(json.dumps(seed, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"ditulis ke {SEED}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
