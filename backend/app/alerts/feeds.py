"""Feed per kecamatan (PRD F16): RSS 2.0, GeoJSON, CAP 1.2.

CAP: sender = domain Gethok Tular (bukan PVMBG); urgency/severity/certainty = Unknown karena kita
tidak menafsir ulang tingkat bahaya; status = Exercise untuk data simulasi.
"""
from __future__ import annotations

from datetime import datetime, timezone
from email.utils import format_datetime

from lxml import etree

from app.alerts import formats
from app.core.envelope import DISCLAIMER, SOURCE

CAP_NS = "urn:oasis:names:tc:emergency:cap:1.2"
CAP_NOTE = "Diteruskan dari MAGMA Indonesia, PVMBG. Bukan kanal peringatan resmi PVMBG."


def _cap_time(dt: datetime | None) -> str:
    dt = (dt or datetime.now(timezone.utc)).astimezone(timezone.utc).replace(microsecond=0)
    return dt.strftime("%Y-%m-%dT%H:%M:%S+00:00")


def rss(region_id: str, region_name: str, alerts: list, base_url: str) -> bytes:
    root = etree.Element("rss", version="2.0")
    ch = etree.SubElement(root, "channel")
    etree.SubElement(ch, "title").text = f"Gethok Tular · Kabar Kecamatan {region_name.title()}"
    etree.SubElement(ch, "link").text = f"{base_url.rstrip('/')}/kecamatan/{region_id}"
    etree.SubElement(ch, "description").text = f"Kabar dari {SOURCE} untuk kecamatan ini. {DISCLAIMER}"
    etree.SubElement(ch, "language").text = "id"
    etree.SubElement(ch, "lastBuildDate").text = format_datetime(datetime.now(timezone.utc))
    for a in alerts:
        it = etree.SubElement(ch, "item")
        etree.SubElement(it, "title").text = ("[SIMULASI] " if a.simulated else "") + formats.headline(a)
        etree.SubElement(it, "link").text = formats.detail_url(base_url, a)
        etree.SubElement(it, "description").text = (
            f"{a.text_verbatim}\n\nSumber: {SOURCE}" + (f" ({a.source_url})" if a.source_url else "")
            + f". {DISCLAIMER}")
        etree.SubElement(it, "guid", isPermaLink="false").text = str(a.id)
        etree.SubElement(it, "pubDate").text = format_datetime(
            (a.source_issued_at or a.detected_at).astimezone(timezone.utc))
        etree.SubElement(it, "category").text = a.source_type
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def cap(alert, region_name: str, sender_domain: str, base_url: str) -> bytes:
    E = lambda tag: f"{{{CAP_NS}}}{tag}"  # noqa: E731
    root = etree.Element(E("alert"), nsmap={None: CAP_NS})

    def add(parent, tag, text):
        el = etree.SubElement(parent, E(tag))
        el.text = text
        return el

    add(root, "identifier", f"gethok-tular-{alert.id}")
    add(root, "sender", sender_domain)
    add(root, "sent", _cap_time(alert.detected_at))
    add(root, "status", "Exercise" if alert.simulated else "Actual")
    add(root, "msgType", "Alert")
    add(root, "source", SOURCE)
    add(root, "scope", "Public")
    add(root, "note", CAP_NOTE)
    info = etree.SubElement(root, E("info"))
    add(info, "language", "id-ID")
    add(info, "category", "Geo")
    add(info, "event", formats.KIND_LABEL.get(alert.source_type, alert.source_type))
    add(info, "urgency", "Unknown")
    add(info, "severity", "Unknown")
    add(info, "certainty", "Unknown")
    add(info, "senderName", "Gethok Tular (penerus kabar MAGMA Indonesia)")
    add(info, "headline", formats.headline(alert)[:160])
    add(info, "description", alert.text_verbatim)
    add(info, "instruction", "Ikuti rekomendasi resmi PVMBG dan arahan BPBD/petugas setempat.")
    add(info, "web", alert.source_url or formats.detail_url(base_url, alert))
    area = etree.SubElement(info, E("area"))
    add(area, "areaDesc", f"Kecamatan {region_name.title()}")
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def empty_cap(region_name: str, sender_domain: str) -> bytes:
    """Belum ada kabar: kirim CAP msgType=Alert status=System supaya tetap valid skema."""
    E = lambda tag: f"{{{CAP_NS}}}{tag}"  # noqa: E731
    root = etree.Element(E("alert"), nsmap={None: CAP_NS})
    for tag, val in (("identifier", f"gethok-tular-kosong-{datetime.now(timezone.utc):%Y%m%d%H}"),
                     ("sender", sender_domain), ("sent", _cap_time(None)), ("status", "System"),
                     ("msgType", "Alert"), ("scope", "Public"),
                     ("note", f"Belum ada kabar untuk Kecamatan {region_name.title()}. {CAP_NOTE}")):
        etree.SubElement(root, E(tag)).text = val
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def geojson(alerts: list, shelters: list[dict], zones: list[dict]) -> dict:
    feats = []
    for z in zones:
        feats.append({"type": "Feature", "geometry": z["geometry"], "properties": {"kind": "zona", **z["props"]}})
    for s in shelters:
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [s["lng"], s["lat"]]},
                      "properties": {"kind": "pengungsian", "name": s["name"], "capacity": s["capacity"],
                                     "occupied": s.get("occupied", 0)}})
    return {
        "type": "FeatureCollection", "features": feats,
        "properties": {
            "latest_alerts": [{"id": str(a.id), "headline": formats.headline(a), "text_verbatim": a.text_verbatim,
                               "source_url": a.source_url, "simulated": a.simulated} for a in alerts],
            "attribution": {"source": SOURCE, "disclaimer": DISCLAIMER},
        },
    }
