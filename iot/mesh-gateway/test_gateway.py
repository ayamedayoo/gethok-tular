"""Uji parser pesan naik gateway (tanpa radio, tanpa broker): python -m pytest iot/mesh-gateway"""
from gateway import parse_up


def test_report_with_location():
    kind, p = parse_up("GTR|!a1b2c3|2|5|-7.601,110.452", None)
    assert kind == "report" and p["code"] == 2 and p["people"] == 5 and p["lat"] == -7.601 and p["lng"] == 110.452


def test_report_radio_id_wins_and_no_location():
    kind, p = parse_up("GTR|palsu|1|", "!deadbeef")
    assert kind == "report" and p["node_id"] == "!deadbeef" and p["people"] is None and p["lat"] is None


def test_ack_and_rejects():
    from datetime import datetime

    kind, payload = parse_up("GTA|!a1b2c3|a1f3", None)
    assert kind == "ack"
    assert payload["node_id"] == "!a1b2c3"
    assert payload["short_code"] == "A1F3"
    assert datetime.fromisoformat(payload["rx_at"].replace("Z", "+00:00")).tzinfo is not None
    for bad in ("GTR|x|9|1", "halo", "GTR|x|3|1|abc", "GT|A1F3|MERAPI L3|..."):
        assert parse_up(bad, None) is None
