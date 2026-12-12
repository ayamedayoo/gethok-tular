"""Data SINTETIS untuk demo evakuasi: KK per dusun, warga rentan, dan kendaraan desa.

Bukan data warga asli (PRD 13: selama lomba hanya data sintetis). Nama dibuat acak dari daftar nama umum,
kode QR acak (bukan NIK), koordinat rumah = pusat dusun + geser acak ±250 m. Benih acak tetap supaya
kode QR sama di setiap mesin (memudahkan demo), tetapi tetap tidak bermakna.
"""
from __future__ import annotations

import random

from geoalchemy2.shape import from_shape
from shapely.geometry import Point
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.crypto import encrypt
from app.core.models import Household, Vehicle, VulnerablePerson

# (region_id, desa, dusun, lat, lng, jumlah KK) — titik pusat dusun didekati, nama dusun nyata, warga fiktif
DUSUN = [
    ("3404170", "Glagaharjo", "Kalitengah Lor", -7.580, 110.470, 22),
    ("3404170", "Glagaharjo", "Kalitengah Kidul", -7.592, 110.472, 20),
    ("3404170", "Glagaharjo", "Srunen", -7.573, 110.480, 18),
    ("3404170", "Kepuharjo", "Kopeng", -7.596, 110.455, 16),
    ("3404170", "Kepuharjo", "Pagerjurang", -7.612, 110.458, 20),
    ("3404170", "Umbulharjo", "Pangukrejo", -7.596, 110.437, 18),
    ("3404170", "Umbulharjo", "Plosorejo", -7.606, 110.440, 16),
    ("3404160", "Hargobinangun", "Turgo", -7.585, 110.418, 14),
]
VEHICLES = [
    ("Pikap Desa Glagaharjo", "3404170", -7.618, 110.468, 6, False),
    ("Ambulans Desa Kepuharjo", "3404170", -7.622, 110.456, 4, True),
    ("Mobil Siaga Umbulharjo", "3404170", -7.624, 110.438, 7, False),
]
DEPAN = ["Sutrisno", "Suparmi", "Wagiyem", "Sukirno", "Paijo", "Tukiyem", "Ngatini", "Rahmat", "Sri", "Budi",
         "Wartini", "Sumarno", "Parjiyem", "Yanto", "Siti", "Joko", "Marsinah", "Ponirah", "Darmaji", "Lestari"]
BELAKANG = ["Wiyono", "Hartono", "Sudarmo", "Prawiro", "Utomo", "Rahayu", "Wibowo", "Saputra", "Lestari",
            "Wulandari", "Purnomo", "Susilo", "Handayani", "Sumarto", "Pratama"]
# (kategori, prioritas, peluang per KK) — prioritas sesuai PRD F09: 3 tertinggi
KATEGORI = [("lansia", 3, 0.18), ("disabilitas", 3, 0.07), ("ibu_hamil", 2, 0.06), ("balita", 2, 0.12),
            ("sakit", 2, 0.04)]
ALFABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _name(rng: random.Random) -> str:
    return f"{rng.choice(DEPAN)} {rng.choice(BELAKANG)}"


def seed_households(db: Session, seed: int = 20261213) -> int:
    if db.scalar(select(func.count()).select_from(Household)):
        return 0
    rng = random.Random(seed)
    n = 0
    for region_id, desa, dusun, lat, lng, count in DUSUN:
        for _ in range(count):
            code = "KK-" + "".join(rng.choice(ALFABET) for _ in range(6))
            hlat = lat + rng.uniform(-0.00225, 0.00225)
            hlng = lng + rng.uniform(-0.00225, 0.00225)
            members = rng.randint(2, 6)
            h = Household(qr_code=code, head_name_enc=encrypt(_name(rng) + " (sintetis)"), region_id=region_id,
                          desa=desa, dusun=dusun, geom=from_shape(Point(round(hlng, 6), round(hlat, 6)), srid=4326),
                          members=members, searchable=rng.random() < 0.6)
            db.add(h)
            db.flush()
            for cat, prio, p in KATEGORI:
                if rng.random() < p:
                    db.add(VulnerablePerson(household_id=h.id, name_enc=encrypt(_name(rng) + " (sintetis)"),
                                            category=cat, priority=prio,
                                            needs_wheelchair=(cat == "disabilitas" and rng.random() < 0.6)
                                            or (cat == "lansia" and rng.random() < 0.15)))
            n += 1
    for name, region_id, lat, lng, seats, wc in VEHICLES:
        if not db.scalar(select(Vehicle).where(Vehicle.name == name)):
            db.add(Vehicle(name=name, region_id=region_id, geom=from_shape(Point(lng, lat), srid=4326),
                           seats=seats, wheelchair=wc, status="siap"))
    db.flush()
    return n
