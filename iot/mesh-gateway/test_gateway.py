"""Uji parser pesan naik gateway (tanpa radio, tanpa broker): python -m pytest iot/mesh-gateway"""
import json
from types import SimpleNamespace
from unittest.mock import Mock

from gateway import BEL, RADIO_RETRY_WINDOW, Gateway, Radio, parse_up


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
    gateway.regions = {"3404170"}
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


def test_setup_presets_send_intact_report_labels():
    from pathlib import Path

    setup = Path(__file__).resolve().parents[1] / "node-firmware" / "meshtastic" / "setup_node.sh"
    line = next(line for line in setup.read_text(encoding="utf-8").splitlines() if "--set-canned-message" in line)
    labels = line.split('"')[1].split("|")

    assert len(labels) == 6
    for number, label in enumerate(labels):
        kind, payload = parse_up(label, "!abcd1234")
        assert kind == "report"
        assert payload["code"] == number % 3 + 1
        assert payload["node_id"] == "!abcd1234"
        assert payload["simulated"] is (number >= 3)
    assert parse_up(labels[0], None) is None


def test_radio_ignores_reports_on_another_channel():
    on_text = Mock()
    radio = Radio(None, 1, True, on_text, Mock())
    radio.iface = Mock()
    packet = {"fromId": "!abcd1234", "decoded": {"portnum": "TEXT_MESSAGE_APP", "text": "GT3 Jalan putus"}}

    radio._rx(packet, radio.iface)
    radio._rx(dict(packet, channel=1), Mock())
    on_text.assert_not_called()

    radio._rx(dict(packet, channel=1, id=112), radio.iface)
    on_text.assert_called_once_with("GT3 Jalan putus", "!abcd1234", 112)


def test_training_reports_use_last_announced_session_instead_of_live():
    gateway = Gateway.__new__(Gateway)
    gateway.radio = Mock()
    gateway.fake = True
    gateway.regions = {"3404170"}
    gateway.default_region = "3404170"
    gateway.node_region = {}
    gateway.short_to_alert = {}
    gateway.simulation_runs = {}
    gateway.c = Mock()
    report = "GTR|!abcd1234|3|0|-7.640,110.450"

    gateway._from_mesh(report, None)
    gateway.c.publish.assert_not_called()

    alert = {"alert_id": "id-contoh", "short_code": "a1f3", "simulated": True, "simulation_run": "latihan-1",
             "mesh_text": "[SIMULASI] GT|A1F3|MAGMA-PVMBG bukan kanal resmi"}
    gateway._on_message(None, None, SimpleNamespace(topic="gt/v1/3404170/down/alert",
                                                   payload=json.dumps(alert).encode(), retain=False))
    gateway._from_mesh(report, None)
    topic, payload = gateway.c.publish.call_args.args
    assert topic == "gt/v1/3404170/up/report"
    assert json.loads(payload)["simulation_run"] == "latihan-1"
    assert json.loads(payload)["simulated"] is True

    # Laporan node sungguhan tanpa label latihan tetap berasal dari operasi.
    gateway.fake = False
    gateway._from_mesh(report, "!abcd1234")
    assert "simulation_run" not in json.loads(gateway.c.publish.call_args.args[1])


def test_report_id_stays_stable_for_radio_retries_and_allows_id_reuse(monkeypatch):
    gateway = Gateway.__new__(Gateway)
    gateway.fake = False
    gateway.regions = {"3404170"}
    gateway.default_region = "3404170"
    gateway.node_region = {}
    gateway.c = Mock()
    gateway.report_ids = {}
    now = 1000.0
    monkeypatch.setattr("gateway.time.monotonic", lambda: now)

    for packet_id in (112, 112, 113):
        gateway._from_mesh("GT3 Jalan putus", "!abcd1234", packet_id)
    now += RADIO_RETRY_WINDOW + 1
    gateway._from_mesh("GT3 Jalan putus", "!abcd1234", 112)

    ids = [json.loads(call.args[1])["message_id"] for call in gateway.c.publish.call_args_list]
    assert ids[0] == ids[1]
    assert len(set(ids)) == 3
