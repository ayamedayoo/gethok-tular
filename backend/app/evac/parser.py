"""Parser teks rekomendasi VAR menjadi saran zona kerja (PRD F06).

Hanya dua pola yang dibaca mesin:
- "radius X km" -> lingkaran dari puncak.
- "sektor <arah>[-<arah>] ... X km" -> irisan lingkaran.

Pola "sepanjang aliran sungai" dan "jarak X m dari tepi sungai" sengaja TIDAK diubah menjadi geometri:
nama sungainya dicatat supaya operator menggambar manual. Hasil parser selalu berstatus draf dan
wajib disetujui operator; zona resmi `ga_rek` tidak pernah diganti diam-diam.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

BEARING = {
    "utara": 0.0, "timur laut": 45.0, "timur": 90.0, "tenggara": 135.0,
    "selatan": 180.0, "barat daya": 225.0, "barat": 270.0, "barat laut": 315.0,
}
_DIR = r"(?:barat\s+laut|barat\s+daya|timur\s+laut|tenggara|utara|selatan|timur|barat)"
_NUM = r"(\d+(?:\.\d+)?)"
_RADIUS = re.compile(rf"radius\s+(?:sejauh\s+|hingga\s+|maksimal\s+)?{_NUM}\s*(km|kilometer|meter|m)\b")
_SECTOR = re.compile(rf"sektor(?:al)?\s+(?:ke\s+)?(?:arah\s+)?({_DIR}(?:\s*[-–/]\s*{_DIR})?)")
_SECTOR_KM_FIRST = re.compile(
    rf"sektor(?:al)?\s+(?:sejauh\s+|hingga\s+)?{_NUM}\s*(km|kilometer)\s+(?:ke\s+)?arah\s+({_DIR}(?:\s*[-–/]\s*{_DIR})?)")
_KM = re.compile(rf"{_NUM}\s*(km|kilometer)\b")
_RIVER = re.compile(r"\b(?:sungai|kali|besuk|kali\s+besuk)\s+([a-z][a-z\-]+(?:\s+[a-z][a-z\-]+)?)")
_STOP_RIVER = {"dan", "yang", "sejauh", "di", "ke", "pada", "serta", "maksimal", "hingga"}
HALF_SECTOR = 22.5


@dataclass
class ParsedZone:
    kind: str                       # 'radius' | 'sector'
    radius_km: float
    sentence: str                   # kalimat sumber, verbatim dari teks asli
    from_deg: float | None = None
    to_deg: float | None = None
    directions: str | None = None
    rivers: list[str] = field(default_factory=list)


@dataclass
class ParseResult:
    zones: list[ParsedZone]
    max_radius_km: float | None      # radius terbesar yang disebut dengan kata "radius"
    rivers: list[str]                # sungai yang disebut; perlu digambar manual oleh operator
    needs_manual: bool               # ada pola sungai/sempadan yang tidak bisa dibuat otomatis


def _norm(text: str) -> str:
    t = text.lower().replace(" ", " ")
    t = re.sub(r"(\d),(\d)", r"\1.\2", t)          # 2,5 km -> 2.5 km
    t = re.sub(r"(\d)\s*(km|kilometer)\b", r"\1 \2", t)
    return re.sub(r"\s+", " ", t)


def _sentences(original: str) -> list[tuple[str, str]]:
    """Pecah per kalimat. Kembalikan (normal, asli) supaya kutipan tetap verbatim."""
    parts = re.split(r"(?<=[.;])\s+(?=(?:\d+\.\s|[A-Z\[]))", original.strip())
    return [(_norm(p), p.strip()) for p in parts if p.strip()]


def _to_km(value: str, unit: str) -> float:
    v = float(value)
    return v / 1000.0 if unit in ("m", "meter") else v


def _dir_range(spec: str) -> list[tuple[float, float]]:
    names = [re.sub(r"\s+", " ", x.strip()) for x in re.split(r"[-–/]", spec)]
    degs = [BEARING[n] for n in names if n in BEARING]
    if not degs:
        return []
    if len(degs) == 1:
        d = degs[0]
        return [((d - HALF_SECTOR) % 360, (d + HALF_SECTOR) % 360)]
    a, b = degs[0], degs[1]
    diff = (b - a) % 360
    if diff > 180:
        a, b, diff = b, a, 360 - diff
    if diff >= 135:   # dua arah berseberangan (mis. barat daya-timur laut): sumbu, dua irisan
        return [((a - HALF_SECTOR) % 360, (a + HALF_SECTOR) % 360),
                ((b - HALF_SECTOR) % 360, (b + HALF_SECTOR) % 360)]
    return [((a - HALF_SECTOR) % 360, (b + HALF_SECTOR) % 360)]   # rentang arah bersebelahan


def _rivers(text: str) -> list[str]:
    out = []
    for m in _RIVER.finditer(text):
        words = [w for w in m.group(1).split() if w not in _STOP_RIVER]
        if words:
            out.append(" ".join(words[:1]).title())
    return out


def parse(text: str | None) -> ParseResult:
    if not text:
        return ParseResult([], None, [], False)
    zones: list[ParsedZone] = []
    radii: list[float] = []
    rivers_all: list[str] = []
    manual = False
    for norm, orig in _sentences(text):
        for m in _RADIUS.finditer(norm):
            km = _to_km(m.group(1), m.group(2))
            if 0 < km <= 30:
                radii.append(km)
                zones.append(ParsedZone("radius", km, orig))
        for m in _SECTOR_KM_FIRST.finditer(norm):     # "sektoral 6 km arah barat daya-timur laut"
            km = float(m.group(1))
            if 0 < km <= 30:
                for frm, to in _dir_range(m.group(3)):
                    zones.append(ParsedZone("sector", km, orig, frm, to, m.group(3)))
        sectors = list(_SECTOR.finditer(norm))
        for i, m in enumerate(sectors):
            end = sectors[i + 1].start() if i + 1 < len(sectors) else len(norm)
            clause = norm[m.end():end]
            # jarak di klausa sektor, kecuali yang terikat kata "radius"
            radius_spans = [r.span() for r in _RADIUS.finditer(clause)]
            kms = [float(k.group(1)) for k in _KM.finditer(clause)
                   if not any(s <= k.start() < e for s, e in radius_spans)]
            if not kms:
                before = norm[max(0, m.start() - 60):m.start()]
                kms = [float(k.group(1)) for k in _KM.finditer(before)]
            if not kms or max(kms) > 30:
                continue
            rv = _rivers(clause)
            for frm, to in _dir_range(m.group(1)):
                zones.append(ParsedZone("sector", max(kms), orig, frm, to, m.group(1), rv))
        r = _rivers(norm)
        rivers_all.extend(r)
        if r or re.search(r"(sempadan|tepi sungai|aliran sungai|sepanjang (?:sungai|kali|besuk|aliran))", norm):
            manual = True
    seen: set[str] = set()
    rivers = [x for x in rivers_all if not (x in seen or seen.add(x))]
    return ParseResult(zones, max(radii) if radii else None, rivers, manual)


def describe(z: ParsedZone) -> str:
    if z.kind == "radius":
        return f"radius {z.radius_km:g} km dari puncak"
    return f"sektor {z.directions} sejauh {z.radius_km:g} km"
