"""F04 pencocok, F05 push, F15 tanda tangan/log, F16 feed, F17 naskah."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from lxml import etree
from sqlalchemy import select

from app.alerts import formats, normalize, signer
from app.alerts.matcher import District, match
from app.alerts.service import ingest
from app.core.config import get_settings
from app.core.models import Alert, AlertDelivery, AlertTarget, TransparencyLog

FX = get_settings().fixtures_dir


def fx(name):
    return json.loads((FX / f"{name}.json").read_text(encoding="utf-8"))


def merapi_var():
    return next(i for i in fx("var_latest") if i["gunung_api"]["code"] == "MER")


SLEMAN_MAGELANG = {"3404170", "3404160", "3404150", "3308060", "3308050"}


# ---------- normalisasi ----------
def test_var_text_is_byte_identical():
    item = merapi_var()
    c = normalize.from_var(item)
    assert c.text_verbatim == item["laporan_terakhir"]["rekomendasi"]
    assert c.text_verbatim.encode("utf-8") == item["laporan_terakhir"]["rekomendasi"].encode("utf-8")
    assert c.source_issued_at == datetime(2026, 12, 4, 23, 0, tzinfo=timezone.utc)  # 05/12 06:00 WIB


def test_gm_city_extraction():
    c = normalize.from_gm(fx("gm_latest"))
    assert "KABUPATEN MANDAILING NATAL" in c.meta["cities"]


# ---------- pencocok murni ----------
def _d(id_, city, prov, volc=None, tsunami=None):
    return District(id_, id_, city[:4], city, prov, (0, 0),
                    {"volcano": {"namobj": volc} if volc else None, "tsunami": tsunami})


def test_match_eq_and_tsunami():
    ds = [_d("8101010", "KABUPATEN KEPULAUAN TANIMBAR", "81"), _d("8101020", "KOTA AMBON", "81", tsunami={"x": 1}),
          _d("3404170", "KABUPATEN SLEMAN", "34", tsunami={"x": 1})]
    c = normalize.from_eq(fx("eq_latest"))
    assert [r for r, _ in match(c, ds, [], {})] == ["8101010"]
    c.meta["tsunami_potential"] = True
    assert [r for r, _ in match(c, ds, [], {})] == ["8101010", "8101020"]


def test_match_zone_intersection():
    from shapely.geometry import Point

    from app.alerts.matcher import Zone
    d = District("x", "x", "c", "c", "p", (-8.53, 122.77), None)
    zone = Zone("LWK", Point(122.767, -8.538).buffer(0.05))
    c = normalize.Candidate("VAR", "LWK:1", "t", "r", None, None, "LWK", {"volcano_name": "Lewotobi Laki-laki"})
    assert match(c, [d], [zone], {})[0][0] == "x"


# ---------- alur DB ----------
def test_var_merapi_targets_sleman_magelang_not_jatim(hazards, ntfy):
    db = hazards
    res = ingest(db, [normalize.from_var(merapi_var())], volcano_names={"MER": "Merapi"})
    assert res.created == 1
    a = db.scalar(select(Alert))
    targets = {t.region_id for t in db.scalars(select(AlertTarget).where(AlertTarget.alert_id == a.id))}
    assert targets == SLEMAN_MAGELANG
    assert "3508020" not in targets and "3404070" not in targets
    assert a.text_verbatim == merapi_var()["laporan_terakhir"]["rekomendasi"]


def test_ingest_idempotent_and_baseline(hazards, ntfy):
    db = hazards
    all_var = [normalize.from_var(i) for i in fx("var_latest")]
    first = ingest(db, all_var, volcano_names={"MER": "Merapi"})
    assert first.created == len(all_var) and first.pushed == 0  # start pertama = baseline, tanpa push
    again = ingest(db, all_var)
    assert again.created == 0 and again.duplicates == len(all_var)
    assert ntfy.call_count == 0
    # VAR baru Merapi setelah baseline -> push ke 5 kecamatan
    item = merapi_var()
    item = {**item, "laporan_terakhir": {**item["laporan_terakhir"], "noticenumber": "202612051200"}}
    new = ingest(db, [normalize.from_var(item)], volcano_names={"MER": "Merapi"})
    assert new.created == 1 and new.pushed == 5
    topics = sorted(json.loads(c.request.content)["topic"] for c in ntfy.calls)
    assert topics == sorted([f"gt-kec-{r}" for r in SLEMAN_MAGELANG] + ["gt-kec-g-mer"])
    body = json.loads(ntfy.calls[0].request.content)
    assert "Sumber: MAGMA Indonesia, PVMBG" in body["message"]
    assert "Bukan kanal peringatan resmi PVMBG" in body["message"]
    assert "WIB" in body["title"] and "Selengkapnya: https://gethok.test/kabar/" in body["message"]


def test_transparency_chain_and_signature(hazards, ntfy):
    db = hazards
    ingest(db, [normalize.from_var(i) for i in fx("var_latest")[:5]])
    rows = db.scalars(select(TransparencyLog).order_by(TransparencyLog.seq)).all()
    entries = [{"seq": r.seq, "canonical_json": r.canonical_json, "prev_hash": r.prev_hash, "hash": r.hash}
               for r in rows]
    assert signer.verify_chain(entries) == (True, None)
    for a in db.scalars(select(Alert)).all():
        assert signer.verify_signature(signer.canonical(_dict(a)), a.signature)
    entries[2]["canonical_json"] = entries[2]["canonical_json"].replace("a", "4", 1)
    assert signer.verify_chain(entries) == (False, entries[2]["seq"])


def _dict(a):
    from app.alerts.service import alert_dict
    return alert_dict(a)


# ---------- format ----------
class _A:
    def __init__(self, text, simulated=False):
        self.id = uuid.UUID("a1f3b2c4-0000-4000-8000-000000000000")
        self.short_code = "A1F3B2C4"
        self.source_type = "VAR"
        self.text_verbatim = text
        self.source_issued_at = datetime(2026, 12, 10, 5, 0, tzinfo=timezone.utc)
        self.meta = {"volcano_name": "Merapi", "tz": "WIB"}
        self.simulated = simulated
        self.source_url = "https://magma.esdm.go.id/x"
        self.detected_at = self.source_issued_at


def test_push_truncates_at_sentence_and_keeps_link():
    long = "Kalimat pertama yang cukup panjang. " * 20
    title, msg = formats.push_text(_A(long), "https://gethok.test")
    first = msg.split("\nSelengkapnya")[0]
    assert len(first) <= 402 and first.endswith("panjang. …")
    assert title == "[Gunung Merapi] Laporan Aktivitas 10/12 12:00 WIB"
    assert "Kode cek: A1F3B2C4" in msg


def test_mesh_text_limit_and_labels():
    t = formats.mesh_text(_A("Radius 3 km dari puncak. " * 30), "L3")
    assert len(t.encode("utf-8")) <= 200
    assert t.startswith("GT|A1F3|MERAPI L3|") and t.endswith("|10/12 12:00|MAGMA-PVMBG bukan kanal resmi")
    assert formats.mesh_text(_A("x", simulated=True)).startswith("SIM|GT|")


def test_announcement_template():
    txt = formats.announcement(_A("1. Jangan beraktivitas dalam radius 3 km."), "CANGKRINGAN", "Level III (Siaga)")
    assert txt.startswith("Perhatian, warga Kecamatan Cangkringan.")
    assert "Gunung Merapi berstatus Level III (Siaga)" in txt
    assert "Rekomendasi resmi: 1. Jangan beraktivitas dalam radius 3 km." in txt
    assert "bukan peringatan resmi PVMBG" in txt


# ---------- feed ----------
def test_cap_valid_against_schema():
    from app.alerts import feeds
    xsd = etree.XMLSchema(etree.parse(str(Path(__file__).parent / "data" / "CAP-v1.2.xsd")))
    doc = etree.fromstring(feeds.cap(_A("Rekomendasi <b>verbatim</b> & tanda"), "CANGKRINGAN", "gethok.test",
                                     "https://gethok.test"))
    assert xsd.validate(doc), xsd.error_log
    ns = {"c": feeds.CAP_NS}
    assert doc.findtext("c:sender", namespaces=ns) == "gethok.test"
    assert doc.findtext("c:info/c:description", namespaces=ns) == "Rekomendasi <b>verbatim</b> & tanda"
    assert "Bukan kanal peringatan resmi PVMBG" in doc.findtext("c:note", namespaces=ns)
    sim = etree.fromstring(feeds.cap(_A("x", True), "X", "gethok.test", "https://gethok.test"))
    assert sim.findtext("c:status", namespaces=ns) == "Exercise"
    assert xsd.validate(etree.fromstring(feeds.empty_cap("X", "gethok.test")))


def test_rss_parses():
    from app.alerts import feeds
    doc = etree.fromstring(feeds.rss("3404170", "CANGKRINGAN", [_A("teks")], "https://gethok.test"))
    assert doc.tag == "rss" and doc.find("channel/item/guid").text == str(_A("t").id)


# ---------- jalur kirim terpisah resmi/simulasi ----------
def test_topic_separation():
    import pytest

    from app.alerts.push import ntfy_publish, topic_for
    assert topic_for("3404170", False) == "gt-kec-3404170"
    assert topic_for("3404170", True) == "gt-sim-3404170"
    with pytest.raises(RuntimeError):
        ntfy_publish("gt-kec-3404170", "t", "m", None, simulated=True)


def test_deliveries_recorded(hazards, ntfy):
    db = hazards
    ingest(db, [normalize.from_var(fx("var_latest")[0])])  # baseline
    item = merapi_var()
    item = {**item, "laporan_terakhir": {**item["laporan_terakhir"], "noticenumber": "202612051800"}}
    ingest(db, [normalize.from_var(item)], volcano_names={"MER": "Merapi"})
    chans = {d.channel for d in db.scalars(select(AlertDelivery)).all()}
    assert chans == {"ntfy", "sse"}
