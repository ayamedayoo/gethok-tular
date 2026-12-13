# SPDX-License-Identifier: GPL-3.0-or-later
# Gateway ini memakai pustaka `meshtastic` (GPL-3.0), sehingga program gateway berlisensi GPL-3.0-or-later.
"""Kentongan Mesh: gateway MQTT <-> Meshtastic (PRD F13, F14, Bagian 12).

Dipasang di komputer kantor kecamatan/BPBD yang masih punya internet, terhubung USB ke papan LoRa gateway.

Turun  gt/v1/{kec}/down/alert  -> teks mesh dikirim ke channel desa (node menampilkan di OLED + bunyi pendek)
       gt/v1/{kec}/down/sound  -> pesan berawalan BEL (\\a) -> modul External Notification node menyalakan
                                  relay pengeras suara. Hanya terkirim setelah operator mengonfirmasi di dashboard.
Naik   "GTR|node|kode|n|lat,lng" dari node -> gt/v1/{kec}/up/report
       "GTA|node|A1F3"          dari node -> gt/v1/{kec}/up/ack
       telemetri baterai               -> gt/v1/{kec}/up/node

Mode --fake: tanpa papan LoRa. Pesan turun dicetak seperti layar OLED node; baris yang diketik di terminal
(mis. `GTR|!node-a|2|5`) diperlakukan seperti pesan dari node. Dipakai untuk demo dan uji integrasi.

    pip install -r requirements.txt
    MQTT_GATEWAY_PASSWORD=... python gateway.py --host mqtt.example.id --ca ca.crt --serial COM5 --region 3404170
    python gateway.py --host localhost --port 1883 --no-tls --fake --region 3404170
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import ssl
import sys
import threading
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

log = logging.getLogger("gateway")
MAX_BYTES = 200
BEL = "\a"
REPORT = re.compile(r"^GTR\|([!A-Za-z0-9_\-]{1,20})\|([123])\|(\d{0,3})(?:\|(-?\d{1,2}\.\d+),(-?\d{1,3}\.\d+))?\s*$")
RADIO_NODE_ID = re.compile(r"![0-9a-fA-F]{8}")
SHORT_CODE = re.compile(r"[0-9A-F]{4}")
ACK = re.compile(r"^GTA\|([!A-Za-z0-9_\-]{1,20})\|([0-9A-Fa-f]{4})\s*$")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_up(text: str, from_id: str | None) -> tuple[str, dict] | None:
    """Teks dari node -> (jenis, payload MQTT). Node id dari paket radio diutamakan bila ada."""
    m = REPORT.match(text.strip())
    if m:
        node, code, n, lat, lng = m.groups()
        p = {"node_id": from_id or node, "code": int(code), "people": int(n) if n else None,
             "lat": float(lat) if lat else None, "lng": float(lng) if lng else None, "raw": text.strip()[:240],
             "rx_at": now_iso()}
        return "report", p
    m = ACK.match(text.strip())
    if m:
        return "ack", {"node_id": from_id or m.group(1), "short_code": m.group(2).upper(), "rx_at": now_iso()}
    return None


class Radio:
    """Antarmuka ke papan LoRa (Meshtastic) atau tiruan konsol (--fake)."""

    def __init__(self, serial_port: str | None, channel: int, fake: bool, on_text, on_battery):
        self.channel, self.fake = channel, fake
        self.on_text, self.on_battery = on_text, on_battery
        self.iface = None
        if not fake:
            import meshtastic.serial_interface
            from pubsub import pub

            pub.subscribe(self._rx, "meshtastic.receive")
            self.iface = meshtastic.serial_interface.SerialInterface(devPath=serial_port)

    def _rx(self, packet, interface):  # callback pustaka meshtastic
        dec = packet.get("decoded") or {}
        frm = packet.get("fromId")
        if dec.get("portnum") == "TEXT_MESSAGE_APP" and dec.get("text"):
            self.on_text(dec["text"], frm)
        elif dec.get("portnum") == "TELEMETRY_APP":
            bat = ((dec.get("telemetry") or {}).get("deviceMetrics") or {}).get("batteryLevel")
            if frm and bat is not None:
                self.on_battery(frm, bat)

    def send(self, text: str, destination: str | None = None) -> None:
        data = text.encode("utf-8")
        if len(data) > MAX_BYTES:
            raise ValueError(f"pesan mesh {len(data)} byte > {MAX_BYTES}")
        if self.fake:
            shown = text.replace(BEL, "[BEL] ")
            print(f"\n+-- layar node (tiruan), tujuan: {destination or 'semua'} " + "-" * 12)
            for i in range(0, len(shown), 42):
                print("| " + shown[i:i + 42])
            print("+" + "-" * 52, flush=True)
            return
        self.iface.sendText(text, destinationId=destination or "^all", channelIndex=self.channel)

    def stdin_loop(self) -> None:
        print("Mode tiruan. Ketik pesan node, mis.  GTR|!node-a|2|5|-7.601,110.452   atau   GTA|!node-a|A1F3")
        for line in sys.stdin:
            line = line.strip()
            if line:
                self.on_text(line, None)


class Gateway:
    def __init__(self, a: argparse.Namespace):
        self.regions = set(a.region)
        self.default_region = a.region[0]
        self.node_region: dict[str, str] = json.loads(open(a.nodes, encoding="utf-8").read()) if a.nodes else {}
        self.short_to_alert: dict[str, str] = {}
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"gt-gateway-{self.default_region}")
        self.c.username_pw_set(a.user, os.environ.get("MQTT_GATEWAY_PASSWORD", ""))
        if not a.no_tls:
            self.c.tls_set_context(ssl.create_default_context(cafile=a.ca))
        self.c.on_connect = self._on_connect
        self.c.on_message = self._on_message
        self.c.reconnect_delay_set(1, 60)
        self.host, self.port = a.host, a.port
        self.radio = Radio(a.serial, a.channel, a.fake, self._from_mesh, self._battery)

    # ---------- MQTT ----------
    def _on_connect(self, client, userdata, flags, rc, properties=None):
        log.info("MQTT tersambung (%s)", rc)
        for r in self.regions:
            client.subscribe(f"gt/v1/{r}/down/#", qos=1)

    def _on_message(self, client, userdata, msg):
        try:
            p = json.loads(msg.payload.decode("utf-8"))
            kind = msg.topic.rsplit("/", 1)[-1]
            if kind == "alert":
                text = str(p["mesh_text"])
                if "MAGMA-PVMBG" not in text or "bukan kanal resmi" not in text:
                    log.error("pesan tanpa atribusi ditolak")
                    return
                self.short_to_alert[str(p.get("short_code", ""))[:4].upper()] = str(p["alert_id"])
                self.radio.send(text)
            elif kind == "sound":
                if (p.get("simulated") is not False or msg.retain
                        or p.get("pattern") != "umumkan" or "node_id" not in p):
                    return
                node = p.get("node_id")
                # Node WiFi membaca MQTT sendiri. Tujuan yang tidak valid tidak boleh menjadi siaran.
                if node is not None and (not isinstance(node, str) or not RADIO_NODE_ID.fullmatch(node)):
                    return
                short = str(p.get("short_code") or "").upper()
                if not SHORT_CODE.fullmatch(short):
                    return
                text = f"{BEL}GT|{short}|UMUMKAN|Sesuai rekomendasi PVMBG|MAGMA-PVMBG bukan kanal resmi"
                self.radio.send(text, destination=node)
        except Exception as exc:  # noqa: BLE001
            log.error("pesan turun %s gagal: %s", msg.topic, exc)

    def _publish(self, region: str, kind: str, payload: dict) -> None:
        self.c.publish(f"gt/v1/{region}/up/{kind}", json.dumps(payload), qos=1)
        log.info("naik %s/%s %s", region, kind, payload)

    # ---------- radio ----------
    def _region_of(self, node_id: str) -> str:
        return self.node_region.get(node_id, self.default_region)

    def _from_mesh(self, text: str, from_id: str | None) -> None:
        up = parse_up(text, from_id)
        if not up:
            return
        kind, p = up
        if kind == "ack":
            aid = self.short_to_alert.get(p.pop("short_code"))
            if not aid:
                return
            p["alert_id"] = aid
        self._publish(self._region_of(p["node_id"]), kind, p)

    def _battery(self, node_id: str, level: int) -> None:
        self._publish(self._region_of(node_id), "node", {"node_id": node_id, "battery": int(level),
                                                         "last_seen": now_iso()})

    def run(self) -> None:
        self.c.connect_async(self.host, self.port, keepalive=60)
        self.c.loop_start()
        if self.radio.fake:
            threading.Thread(target=self.radio.stdin_loop, daemon=True).start()
        try:
            while True:
                time.sleep(60)
        except KeyboardInterrupt:
            pass
        finally:
            self.c.loop_stop()


def main() -> None:
    ap = argparse.ArgumentParser(description="Gateway Kentongan Mesh (MQTT <-> Meshtastic)")
    ap.add_argument("--host", required=True)
    ap.add_argument("--port", type=int, default=8883)
    ap.add_argument("--user", default="gateway")
    ap.add_argument("--ca", help="sertifikat CA broker (TLS)")
    ap.add_argument("--no-tls", action="store_true", help="hanya untuk broker lokal pengembangan")
    ap.add_argument("--serial", help="port USB papan gateway, mis. COM5 atau /dev/ttyUSB0")
    ap.add_argument("--channel", type=int, default=1, help="indeks channel Meshtastic desa (bukan channel publik 0)")
    ap.add_argument("--region", action="append", required=True, help="id kecamatan yang dilayani (boleh berulang)")
    ap.add_argument("--nodes", help="JSON {node_id: region_id} bila gateway melayani lebih dari satu kecamatan")
    ap.add_argument("--fake", action="store_true", help="tanpa papan LoRa: tiruan konsol")
    a = ap.parse_args()
    if not all(r.isdigit() for r in a.region):
        ap.error("--region harus id kecamatan (angka)")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    Gateway(a).run()


if __name__ == "__main__":
    main()
