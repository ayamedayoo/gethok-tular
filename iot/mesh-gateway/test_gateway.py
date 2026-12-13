"""Uji parser pesan naik gateway (tanpa radio, tanpa broker): python -m pytest iot/mesh-gateway"""
import json
from types import SimpleNamespace
from unittest.mock import Mock

from gateway import BEL, Gateway, Radio, parse_up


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


def test_sound_routes_to_the_addressed_mesh_node():
    gateway = Gateway.__new__(Gateway)
    gateway.radio = Radio(None, 1, True, None, None)
    gateway.radio.fake = False
    gateway.radio.iface = Mock()
    packet = {"node_id": "!abcd1234", "short_code": "a1f3", "pattern": "umumkan", "simulated": False}
    topic = "gt/v1/3404170/down/sound"

    def send(payload, retain=False):
        gateway._on_message(None, None, SimpleNamespace(topic=topic, payload=json.dumps(payload).encode(), retain=retain))

    send(packet)
    (message,), kwargs = gateway.radio.iface.sendText.call_args
    assert message.startswith(BEL + "GT|A1F3|")
    assert kwargs == {"destinationId": "!abcd1234", "channelIndex": 1}
    gateway.radio.iface.reset_mock()

    send(dict(packet, simulated=True))
    send(packet, retain=True)
    send(dict(packet, node_id="wifi-node"))
    send(dict(packet, node_id=""))
    send(dict(packet, short_code=""))
    send({key: value for key, value in packet.items() if key != "node_id"})
    gateway.radio.iface.sendText.assert_not_called()

    send(dict(packet, node_id=None))
    assert gateway.radio.iface.sendText.call_args.kwargs["destinationId"] == "^all"
