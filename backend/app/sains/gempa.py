"""Estimasi intensitas guncangan (MMI) per kecamatan setelah gempa.

Persamaan prediksi intensitas (IPE) yang dipakai
------------------------------------------------
Allen, T. I., Wald, D. J., & Worden, C. B. (2012). Intensity attenuation for active crustal
regions. Journal of Seismology, 16(3), 409-433. DOI: 10.1007/s10950-012-9278-7

Versi jarak hiposenter (dipakai karena laporan MAGMA hanya memuat episenter + kedalaman,
tanpa geometri bidang patahan):

    MMI = c0 + c1*M + c2*ln( sqrt(Rhyp^2 + RM^2) ) + S
    RM  = m1 + m2*exp(M - 5)
    S   = 0                    bila Rhyp <= 50 km
    S   = c4*ln(Rhyp / 50)     bila Rhyp  > 50 km
    sigma = s1 + s2 / (1 + (Rhyp/s3)^2)

Koefisien (ln = logaritma natural):
    c0 = 2.085, c1 = 1.428, c2 = -1.402, c4 = 0.078, m1 = -0.209, m2 = 2.042,
    s1 = 0.82,  s2 = 0.37,  s3 = 22.9

Verifikasi koefisien: diambil dan dicek silang dari implementasi OpenQuake hazardlib
(GEM Foundation, AGPL-3.0) kelas ``AllenEtAl2012Rhypo`` di
https://github.com/gem/oq-engine/blob/master/openquake/hazardlib/gsim/allen_2012_ipe.py
beserta tabel verifikasi ``tests/gsim/data/a12ipe/AWW_IPE_RHYPO_MEAN.csv`` yang menurut
OpenQuake dibangkitkan dari implementasi Matlab independen. Contoh nilai dari tabel itu
(mis. M5,0 Rhyp 10 km -> MMI 5,9736; M6,0 Rhyp 20 km -> 6,4047) diuji di
tests/test_sains_gempa.py. Metadata sitasi dicek lewat Crossref. Hanya angka koefisien yang
diambil; tidak ada kode OpenQuake yang disalin.

Batas berlaku: dikalibrasi untuk kerak aktif dangkal, M ~5,0-7,9, Rhyp <= 300 km. Di luar
rentang itu hasil diberi tanda ``di_luar_rentang_valid``. Gempa intraslab dalam (kedalaman
> 70 km) juga ditandai karena IPE ini bukan untuk zona subduksi dalam.

Efek tapak (opsional): ``amplifikasi_mmi`` adalah tambahan MMI yang dipilih operator untuk
tanah lunak/endapan lahar lepas (0 sampai 1,0 MMI). Ini ASUMSI kasar, bukan bagian dari
Allen dkk. (2012), dan bawaannya 0.

Semua keluaran adalah ESTIMASI guncangan, bukan informasi resmi PVMBG/BMKG.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

LABEL = "ESTIMASI guncangan — bukan informasi resmi PVMBG/BMKG"

IPE_CITATION = {
    "model": "Allen, Wald & Worden (2012), versi jarak hiposenter",
    "judul": "Intensity attenuation for active crustal regions",
    "jurnal": "Journal of Seismology 16(3): 409-433",
    "doi": "10.1007/s10950-012-9278-7",
}

# Allen, Wald & Worden (2012), versi Rhyp (lihat docstring modul)
AWW12_RHYP = {"c0": 2.085, "c1": 1.428, "c2": -1.402, "c4": 0.078,
              "m1": -0.209, "m2": 2.042, "s1": 0.82, "s2": 0.37, "s3": 22.9}

VALID_MAG = (5.0, 7.9)
VALID_RHYP_KM = 300.0
DEEP_KM = 70.0
MAX_AMPLIFIKASI = 1.0
EARTH_R_KM = 6371.0

ROMAWI = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]

# Ringkasan efek khas skala Modified Mercalli (MMI), ditulis ulang singkat dalam bahasa Indonesia
DESKRIPSI_MMI = {
    1: "Tidak terasa, kecuali oleh sangat sedikit orang dalam keadaan sangat tenang.",
    2: "Terasa oleh sedikit orang yang diam, terutama di lantai atas; benda tergantung bergoyang.",
    3: "Terasa di dalam rumah seperti ada truk lewat; banyak orang tidak menyadarinya sebagai gempa.",
    4: "Terasa oleh banyak orang di dalam rumah; jendela, pintu, dan piring berderik.",
    5: "Terasa hampir semua orang, banyak yang terbangun; barang kecil jatuh, beberapa gelas pecah.",
    6: "Terasa semua orang, banyak yang ketakutan dan keluar; perabot bergeser, plester retak.",
    7: "Sulit berdiri; kerusakan ringan pada bangunan baik, sedang hingga berat pada bangunan buruk.",
    8: "Kerusakan berarti pada bangunan biasa, sebagian runtuh; dinding dan cerobong roboh.",
    9: "Kerusakan berat bahkan pada bangunan yang dirancang baik; bangunan bergeser dari fondasi.",
    10: "Banyak bangunan bata dan kayu hancur bersama fondasinya; rel kereta melengkung.",
    11: "Hampir semua bangunan pasangan bata runtuh; jembatan putus; retakan lebar di tanah.",
    12: "Kerusakan total; permukaan tanah bergelombang, benda terlempar ke udara.",
}


class EventInvalid(ValueError):
    """Data gempa tidak lengkap atau tidak masuk akal."""


@dataclass(frozen=True)
class Event:
    magnitude: float
    depth_km: float
    lat: float
    lng: float
    id: str | None = None
    waktu: str | None = None
    zona_waktu: str | None = None
    lokasi: str | None = None


def _num(v: Any, name: str) -> float:
    if v is None or v == "":
        raise EventInvalid(f"{name} kosong")
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        raise EventInvalid(f"{name} bukan angka: {v!r}") from None


def parse_event(item: dict) -> Event:
    """Baca laporan gempa MAGMA (angka bisa string, desimal koma juga diterima)."""
    if not isinstance(item, dict):
        raise EventInvalid("laporan gempa tidak berbentuk objek")
    ev = Event(
        magnitude=_num(item.get("magnitude"), "magnitude"),
        depth_km=_num(item.get("kedalaman"), "kedalaman"),
        lat=_num(item.get("latitude"), "latitude"),
        lng=_num(item.get("longitude"), "longitude"),
        id=item.get("id"), waktu=item.get("local_datetime") or item.get("date"),
        zona_waktu=item.get("time_zone") or item.get("zone"), lokasi=item.get("kota_terdekat") or item.get("lokasi"),
    )
    validate(ev)
    return ev


def validate(ev: Event) -> None:
    if not (0.0 < ev.magnitude <= 10.0):
        raise EventInvalid("magnitudo di luar 0-10")
    if not (0.0 <= ev.depth_km <= 800.0):
        raise EventInvalid("kedalaman di luar 0-800 km")
    if not (-90.0 <= ev.lat <= 90.0 and -180.0 <= ev.lng <= 180.0):
        raise EventInvalid("koordinat tidak sah")


def epicentral_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Jarak lingkaran besar (haversine)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R_KM * math.asin(min(1.0, math.sqrt(a)))


def hypocentral_km(ev: Event, lat: float, lng: float) -> float:
    return math.hypot(epicentral_km(ev.lat, ev.lng, lat, lng), ev.depth_km)


def mmi_aww12(mag: float, rhyp_km: float) -> tuple[float, float]:
    """(MMI rata-rata, sigma) menurut Allen, Wald & Worden (2012) versi Rhyp, tanpa efek tapak."""
    c = AWW12_RHYP
    rm = c["m1"] + c["m2"] * math.exp(mag - 5.0)
    r = max(rhyp_km, 0.0)
    mean = c["c0"] + c["c1"] * mag + c["c2"] * math.log(math.sqrt(r * r + rm * rm))
    if r > 50.0:
        mean += c["c4"] * math.log(r / 50.0)
    sigma = c["s1"] + c["s2"] / (1.0 + (r / c["s3"]) ** 2)
    return mean, sigma


def mmi_class(value: float) -> int:
    return int(min(12, max(1, round(value))))


def estimate_point(ev: Event, lat: float, lng: float, amplifikasi_mmi: float = 0.0) -> dict:
    if not (0.0 <= amplifikasi_mmi <= MAX_AMPLIFIKASI):
        raise EventInvalid(f"amplifikasi_mmi harus 0-{MAX_AMPLIFIKASI}")
    rhyp = hypocentral_km(ev, lat, lng)
    mean, sigma = mmi_aww12(ev.magnitude, rhyp)
    value = mean + amplifikasi_mmi
    k = mmi_class(value)
    out_of_range = not (VALID_MAG[0] <= ev.magnitude <= VALID_MAG[1]) or rhyp > VALID_RHYP_KM
    return {
        "mmi": k, "mmi_romawi": ROMAWI[k - 1], "mmi_nilai": round(max(value, 1.0), 2),
        "mmi_sigma": round(sigma, 2), "deskripsi": DESKRIPSI_MMI[k],
        "jarak_episenter_km": round(epicentral_km(ev.lat, ev.lng, lat, lng), 1),
        "jarak_hiposenter_km": round(rhyp, 1), "di_luar_rentang_valid": out_of_range,
    }


def estimate_regions(ev: Event, regions: list[dict], amplifikasi_mmi: float = 0.0) -> dict:
    """regions: [{id, name, parent_id, lat, lng}] -> daftar terurut + GeoJSON."""
    rows = []
    for r in regions:
        est = estimate_point(ev, r["lat"], r["lng"], amplifikasi_mmi)
        rows.append({"region_id": r["id"], "nama": r["name"], "parent_id": r.get("parent_id"),
                     "lat": r["lat"], "lng": r["lng"], **est})
    rows.sort(key=lambda x: (-x["mmi_nilai"], x["jarak_hiposenter_km"], x["region_id"]))
    features = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [ev.lng, ev.lat]},
                 "properties": {"jenis": "episenter", "magnitudo": ev.magnitude, "kedalaman_km": ev.depth_km}}]
    for x in rows:
        props = {k: v for k, v in x.items() if k not in ("lat", "lng")}
        features.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [x["lng"], x["lat"]]},
                         "properties": {"jenis": "kecamatan", **props, "label": LABEL}})
    catatan = []
    if not (VALID_MAG[0] <= ev.magnitude <= VALID_MAG[1]):
        catatan.append(f"Magnitudo di luar rentang kalibrasi IPE ({VALID_MAG[0]}-{VALID_MAG[1]}); hasil ekstrapolasi.")
    if any(x["jarak_hiposenter_km"] > VALID_RHYP_KM for x in rows):
        catatan.append(f"Sebagian kecamatan berjarak > {VALID_RHYP_KM:.0f} km; IPE di luar rentang, "
                       "nilai rendah hanya indikatif.")
    if ev.depth_km > DEEP_KM:
        catatan.append("Gempa menengah/dalam; IPE kerak aktif dangkal cenderung kurang tepat untuk gempa intraslab.")
    if amplifikasi_mmi:
        catatan.append(f"Amplifikasi tapak +{amplifikasi_mmi} MMI adalah asumsi operator, bukan bagian IPE.")
    return {
        "label": LABEL,
        "gempa": {"id": ev.id, "magnitudo": ev.magnitude, "kedalaman_km": ev.depth_km, "lat": ev.lat,
                  "lng": ev.lng, "waktu": ev.waktu, "zona_waktu": ev.zona_waktu, "lokasi": ev.lokasi},
        "metode": {**IPE_CITATION, "amplifikasi_mmi": amplifikasi_mmi,
                   "rentang_valid": {"magnitudo": list(VALID_MAG), "rhyp_maks_km": VALID_RHYP_KM}},
        "catatan": catatan,
        "kecamatan": rows,
        "geojson": {"type": "FeatureCollection", "features": features},
    }
