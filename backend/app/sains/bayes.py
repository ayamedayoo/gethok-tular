"""Jaringan Bayes kecil untuk bahaya berantai erupsi (abu, hujan, lahar, jalan, pengungsian).

Inferensi eksak dengan enumerasi penuh (pure Python, tanpa dependensi tambahan): 8 simpul,
paling banyak 3*2*3*3*2*2*2*2 = 864 kombinasi, cukup cepat untuk satu permintaan.

ATURAN (Teknis 8.3): simpul ``aktivitas_gunung`` HANYA bukti dari status resmi MAGMA.
Modul ini tidak pernah menghitung atau mengeluarkan posterior/prediksi tingkat aktivitas
gunung api. Pertanyaan yang meminta posterior simpul itu ditolak (``QueryDitolak``).

Semua angka CPT di bawah adalah ASUMSI tim untuk demo dan wajib dikalibrasi BPBD; tiap baris
diberi status "asumsi, kalibrasi BPBD" dan alasan singkat. Operator bisa menimpa CPT lewat
body permintaan (``cpt_override``).
"""
from __future__ import annotations

import copy
import itertools
from typing import Any

ASUMSI = "asumsi, kalibrasi BPBD"
NODE_AKTIVITAS = "aktivitas_gunung"
LABEL = "ESTIMASI risiko berantai — bukan informasi resmi PVMBG/BPBD; CPT adalah asumsi yang perlu kalibrasi BPBD"


class QueryDitolak(ValueError):
    """Permintaan melanggar aturan (mis. meminta prediksi tingkat aktivitas gunung)."""


class CPTTidakSah(ValueError):
    """CPT (bawaan atau override) tidak konsisten."""


def _row(p: list[float], alasan: str) -> dict:
    return {"p": p, "status": ASUMSI, "alasan": alasan}


# Urutan simpul = urutan topologis.
DEFAULT_CPT: dict[str, dict[str, Any]] = {
    NODE_AKTIVITAS: {
        "label": "Tingkat aktivitas gunung api (status resmi MAGMA)",
        "states": ["normal_waspada", "siaga", "awas"],
        "parents": [],
        "hanya_bukti": True,
        # Tidak ada tabel prior: simpul ini selalu diisi bukti resmi, tidak pernah ditebak.
        "table": None,
    },
    "hujan_lebat": {
        "label": "Hujan lebat di lereng (prakiraan)",
        "states": ["tidak", "ya"],
        "parents": [],
        "table": {"": _row([0.65, 0.35], "Desember puncak musim hujan Jawa bagian tengah; prior kasar bila "
                                         "prakiraan tidak diisi.")},
    },
    "okupansi_pengungsian": {
        "label": "Okupansi pengungsian saat ini (rendah <70%, sedang 70-90%, tinggi >90%)",
        "states": ["rendah", "sedang", "tinggi"],
        "parents": [],
        "table": {"": _row([0.6, 0.3, 0.1], "Prior bila data okupansi aplikasi tidak tersedia.")},
    },
    "hujan_abu": {
        "label": "Hujan abu di permukiman",
        "states": ["tidak", "tipis", "tebal"],
        "parents": [NODE_AKTIVITAS],
        "table": {
            "normal_waspada": _row([0.90, 0.09, 0.01], "Level I-II jarang disertai abu berarti di permukiman."),
            "siaga": _row([0.55, 0.35, 0.10], "Level III: guguran/erupsi kecil sering memberi abu tipis."),
            "awas": _row([0.25, 0.45, 0.30], "Level IV: erupsi eksplosif lebih mungkin, abu tebal naik."),
        },
    },
    "lahar": {
        "label": "Lahar di alur sungai berhulu di gunung",
        "states": ["tidak", "ya"],
        "parents": [NODE_AKTIVITAS, "hujan_lebat"],
        "table": {
            "normal_waspada|tidak": _row([0.99, 0.01], "Tanpa hujan dan material baru, lahar sangat jarang."),
            "normal_waspada|ya": _row([0.95, 0.05], "Hujan lebat bisa memobilisasi endapan lama."),
            "siaga|tidak": _row([0.97, 0.03], "Endapan baru ada, tetapi tanpa hujan lahar jarang."),
            "siaga|ya": _row([0.70, 0.30], "Endapan guguran baru + hujan lebat: lahar cukup mungkin."),
            "awas|tidak": _row([0.92, 0.08], "Endapan piroklastik melimpah; hujan lokal tak terprakira."),
            "awas|ya": _row([0.45, 0.55], "Endapan melimpah + hujan lebat: pemicu utama lahar."),
        },
    },
    "jalan_putus": {
        "label": "Jalan/jembatan jalur evakuasi terputus",
        "states": ["tidak", "ya"],
        "parents": ["lahar", "hujan_lebat"],
        "table": {
            "tidak|tidak": _row([0.98, 0.02], "Gangguan jalan rutin (kecelakaan, pohon tumbang)."),
            "tidak|ya": _row([0.92, 0.08], "Hujan lebat: longsor tebing dan genangan."),
            "ya|tidak": _row([0.60, 0.40], "Lahar dapat menghanyutkan jembatan dan menimbun jalan."),
            "ya|ya": _row([0.40, 0.60], "Lahar disertai longsor akibat hujan."),
        },
    },
    "pengungsian_penuh": {
        "label": "Tempat pengungsian kelebihan kapasitas",
        "states": ["tidak", "ya"],
        "parents": [NODE_AKTIVITAS, "okupansi_pengungsian"],
        "table": {
            "normal_waspada|rendah": _row([0.99, 0.01], "Arus pengungsi kecil."),
            "normal_waspada|sedang": _row([0.95, 0.05], "Ruang sisa masih cukup."),
            "normal_waspada|tinggi": _row([0.60, 0.40], "Sudah hampir penuh walau arus kecil."),
            "siaga|rendah": _row([0.95, 0.05], "Pengungsian kelompok rentan, ruang masih lega."),
            "siaga|sedang": _row([0.75, 0.25], "Tambahan pengungsi bisa melampaui kapasitas."),
            "siaga|tinggi": _row([0.25, 0.75], "Hampir penuh dan arus bertambah."),
            "awas|rendah": _row([0.85, 0.15], "Evakuasi massal; kapasitas awal lega."),
            "awas|sedang": _row([0.50, 0.50], "Evakuasi massal menambah beban besar."),
            "awas|tinggi": _row([0.08, 0.92], "Evakuasi massal ke tempat yang sudah hampir penuh."),
        },
    },
    "evakuasi_terlambat": {
        "label": "Evakuasi terlambat (melebihi waktu target)",
        "states": ["tidak", "ya"],
        "parents": ["jalan_putus", "hujan_abu", "pengungsian_penuh"],
        "table": {
            "tidak|tidak|tidak": _row([0.95, 0.05], "Kondisi normal; keterlambatan karena faktor sosial."),
            "tidak|tidak|ya": _row([0.85, 0.15], "Pengungsi dialihkan ke tempat lain."),
            "tidak|tipis|tidak": _row([0.90, 0.10], "Abu tipis memperlambat kendaraan."),
            "tidak|tipis|ya": _row([0.78, 0.22], "Abu tipis + pengalihan tempat."),
            "tidak|tebal|tidak": _row([0.75, 0.25], "Abu tebal: jarak pandang dan jalan licin."),
            "tidak|tebal|ya": _row([0.60, 0.40], "Abu tebal + pengalihan tempat."),
            "ya|tidak|tidak": _row([0.65, 0.35], "Jalur putus memaksa memutar."),
            "ya|tidak|ya": _row([0.50, 0.50], "Jalur putus + pengalihan tempat."),
            "ya|tipis|tidak": _row([0.55, 0.45], "Jalur putus + abu tipis."),
            "ya|tipis|ya": _row([0.40, 0.60], "Tiga gangguan sekaligus (abu tipis)."),
            "ya|tebal|tidak": _row([0.40, 0.60], "Jalur putus + abu tebal."),
            "ya|tebal|ya": _row([0.25, 0.75], "Semua gangguan terjadi bersamaan."),
        },
    },
}

# Keadaan yang dianggap "gagal" untuk peringkat titik paling mungkin gagal lebih dulu
FAILURE_STATE = {"hujan_abu": "tebal", "lahar": "ya", "jalan_putus": "ya",
                 "pengungsian_penuh": "ya", "evakuasi_terlambat": "ya", "hujan_lebat": "ya"}

TOL = 1e-6


def level_to_state(level: int | None) -> str:
    """Level resmi MAGMA (1-4) -> keadaan simpul bukti."""
    if level in (1, 2):
        return "normal_waspada"
    if level == 3:
        return "siaga"
    if level == 4:
        return "awas"
    raise QueryDitolak("tingkat aktivitas resmi tidak tersedia; inferensi tidak dijalankan")


def rain_to_state(kelas: str) -> str:
    kelas = kelas.lower().strip()
    mapping = {"tidak_hujan": "tidak", "ringan": "tidak", "sedang": "tidak", "lebat": "ya", "sangat_lebat": "ya"}
    if kelas not in mapping:
        raise QueryDitolak(f"kelas prakiraan hujan tidak dikenal: {kelas!r}")
    return mapping[kelas]


def occupancy_to_state(pct: float) -> str:
    return "tinggi" if pct > 90 else "sedang" if pct >= 70 else "rendah"


def _row_keys(cpt: dict, node: str) -> list[str]:
    parents = cpt[node]["parents"]
    if not parents:
        return [""]
    return ["|".join(c) for c in itertools.product(*(cpt[p]["states"] for p in parents))]


def validate_cpt(cpt: dict) -> None:
    for node, spec in cpt.items():
        if spec.get("hanya_bukti"):
            continue
        n = len(spec["states"])
        table = spec.get("table") or {}
        for key in _row_keys(cpt, node):
            row = table.get(key)
            if row is None:
                raise CPTTidakSah(f"CPT {node} tidak punya baris {key!r}")
            p = row["p"]
            if len(p) != n or any((not isinstance(x, (int, float))) or x < 0 or x > 1 for x in p):
                raise CPTTidakSah(f"CPT {node}[{key!r}] harus {n} peluang 0-1")
            if abs(sum(p) - 1.0) > TOL:
                raise CPTTidakSah(f"CPT {node}[{key!r}] tidak berjumlah 1")


def apply_override(override: dict[str, dict[str, list[float]]] | None) -> dict:
    """override: {simpul: {kunci_baris: [peluang...]}}; baris yang ditimpa ditandai 'override operator'."""
    cpt = copy.deepcopy(DEFAULT_CPT)
    for node, rows in (override or {}).items():
        if node == NODE_AKTIVITAS:
            raise QueryDitolak("simpul aktivitas_gunung hanya bukti resmi MAGMA; CPT-nya tidak bisa diisi")
        if node not in cpt:
            raise CPTTidakSah(f"simpul tidak dikenal: {node}")
        valid = set(_row_keys(cpt, node))
        for key, p in rows.items():
            if key not in valid:
                raise CPTTidakSah(f"baris {key!r} tidak ada di CPT {node}; pilihan: {sorted(valid)}")
            cpt[node]["table"][key] = {"p": list(p), "status": "override operator", "alasan": "diisi operator"}
    validate_cpt(cpt)
    return cpt


def infer(evidence: dict[str, str], query: list[str] | None = None, cpt: dict | None = None) -> dict[str, dict]:
    """Posterior P(simpul | bukti) dengan enumerasi penuh. Bukti aktivitas_gunung wajib."""
    cpt = cpt or DEFAULT_CPT
    nodes = list(cpt)
    if NODE_AKTIVITAS not in evidence:
        raise QueryDitolak("bukti tingkat aktivitas resmi MAGMA wajib ada")
    for n, s in evidence.items():
        if n not in cpt:
            raise QueryDitolak(f"simpul bukti tidak dikenal: {n}")
        if s not in cpt[n]["states"]:
            raise QueryDitolak(f"keadaan {s!r} tidak sah untuk {n}")
    if query is None:
        query = [n for n in nodes if n not in evidence and not cpt[n].get("hanya_bukti")]
    for q in query:
        if q == NODE_AKTIVITAS or cpt.get(q, {}).get("hanya_bukti"):
            raise QueryDitolak("Aturan Teknis 8.3: Gethok Tular tidak memprediksi status/level gunung api; "
                               "aktivitas_gunung hanya dipakai sebagai bukti dari status resmi MAGMA")
        if q not in cpt:
            raise QueryDitolak(f"simpul tidak dikenal: {q}")
    free = [n for n in nodes if n not in evidence]
    acc = {q: [0.0] * len(cpt[q]["states"]) for q in query}
    total = 0.0
    for combo in itertools.product(*(cpt[n]["states"] for n in free)):
        assign = dict(evidence)
        assign.update(zip(free, combo, strict=True))
        w = 1.0
        for n in nodes:
            spec = cpt[n]
            if spec.get("hanya_bukti"):
                continue  # selalu diamati; faktor konstan, tidak perlu prior
            key = "|".join(assign[p] for p in spec["parents"])
            w *= spec["table"][key]["p"][spec["states"].index(assign[n])]
            if w == 0.0:
                break
        if w == 0.0:
            continue
        total += w
        for q in query:
            acc[q][cpt[q]["states"].index(assign[q])] += w
    if total <= 0.0:
        raise QueryDitolak("bukti mustahil menurut CPT (peluang gabungan nol)")
    return {q: {s: v / total for s, v in zip(cpt[q]["states"], acc[q], strict=True)} for q in query}


def rank_failures(post: dict[str, dict[str, float]]) -> list[dict]:
    out = []
    for node, dist in post.items():
        st = FAILURE_STATE.get(node)
        if st is None:
            continue
        out.append({"simpul": node, "keadaan_gagal": st, "peluang": dist[st]})
    out.sort(key=lambda x: -x["peluang"])
    for i, x in enumerate(out, 1):
        x["peringkat"] = i
    return out


def analyze(evidence: dict[str, str], query: list[str] | None = None,
            override: dict | None = None) -> dict:
    """Posterior + peringkat titik gagal + pengaruh bukti tambahan dibanding hanya bukti level resmi."""
    cpt = apply_override(override)
    post = infer(evidence, query, cpt)
    base = infer({NODE_AKTIVITAS: evidence[NODE_AKTIVITAS]}, [q for q in post], cpt) if len(evidence) > 1 else post
    posterior = {}
    for n, dist in post.items():
        posterior[n] = {"label": cpt[n]["label"],
                        "peluang": {s: round(v, 4) for s, v in dist.items()},
                        "hanya_level_resmi": {s: round(v, 4) for s, v in base[n].items()}}
    ranking = rank_failures(post)
    for r in ranking:
        r["peluang"] = round(r["peluang"], 4)
        r["label"] = cpt[r["simpul"]]["label"]
    return {
        "label": LABEL,
        "bukti": evidence,
        "posterior": posterior,
        "titik_paling_mungkin_gagal": ranking,
        "cpt": {n: {"parents": s["parents"], "states": s["states"], "table": s["table"],
                    **({"hanya_bukti": True} if s.get("hanya_bukti") else {})} for n, s in cpt.items()},
        "metode": "inferensi eksak enumerasi penuh; CPT asumsi, kalibrasi BPBD",
    }
