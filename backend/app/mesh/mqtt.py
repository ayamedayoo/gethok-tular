"""Klien MQTT backend (paho-mqtt, EPL-2.0/BSD-3). TLS + username/password; topik sesuai PRD Bagian 12.

Backend hanya menulis `gt/v1/+/down/#` dan membaca `gt/v1/+/up/#` (ACL Mosquitto).
Saat MQTT_ENABLED=false (dev/test), pesan dicatat di memori supaya alur tetap bisa diuji tanpa broker.
"""
from __future__ import annotations

import json
import logging
import ssl
import threading
from collections import deque
from typing import Callable

from app.core.config import get_settings

log = logging.getLogger("mesh.mqtt")
PREFIX = "gt/v1"


def topic(region_id: str, direction: str, kind: str) -> str:
    if not region_id.isdigit() or direction not in ("down", "up"):
        raise ValueError("topik tidak sah")
    return f"{PREFIX}/{region_id}/{direction}/{kind}"


class MemoryBus:
    """Pengganti broker untuk dev/test. Menyimpan 200 pesan terakhir."""

    def __init__(self) -> None:
        self.sent: deque[tuple[str, dict]] = deque(maxlen=200)

    def publish(self, t: str, payload: dict) -> bool:
        self.sent.append((t, payload))
        return True

    def start(self, on_message: Callable[[str, dict], None]) -> None:
        return None

    def stop(self) -> None:
        return None


class PahoBus:
    def __init__(self) -> None:
        import paho.mqtt.client as mqtt

        st = get_settings()
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gethok-backend", clean_session=True)
        self.c.username_pw_set(st.mqtt_username, st.mqtt_password)
        if st.mqtt_tls:
            ctx = ssl.create_default_context(cafile=str(st.mqtt_ca_path) if st.mqtt_ca_path else None)
            self.c.tls_set_context(ctx)
        self.host, self.port = st.mqtt_host, st.mqtt_port
        self._on: Callable[[str, dict], None] | None = None
        self._lock = threading.Lock()

    def start(self, on_message: Callable[[str, dict], None]) -> None:
        self._on = on_message

        def _connect(client, userdata, flags, reason_code, properties=None):
            log.info("MQTT tersambung (%s)", reason_code)
            client.subscribe(f"{PREFIX}/+/up/#", qos=1)

        def _msg(client, userdata, msg):
            try:
                data = json.loads(msg.payload.decode("utf-8"))
                if isinstance(data, dict) and self._on:
                    self._on(msg.topic, data)
            except Exception as exc:  # noqa: BLE001 - satu pesan rusak tidak boleh mematikan loop
                log.warning("pesan MQTT %s ditolak: %s", msg.topic, exc)

        self.c.on_connect = _connect
        self.c.on_message = _msg
        self.c.reconnect_delay_set(1, 60)
        self.c.connect_async(self.host, self.port, keepalive=60)
        self.c.loop_start()

    def publish(self, t: str, payload: dict) -> bool:
        with self._lock:
            info = self.c.publish(t, json.dumps(payload, ensure_ascii=False), qos=1)
        return info.rc == 0

    def stop(self) -> None:
        self.c.loop_stop()
        self.c.disconnect()


_bus: MemoryBus | PahoBus | None = None


def bus() -> MemoryBus | PahoBus:
    global _bus
    if _bus is None:
        _bus = PahoBus() if get_settings().mqtt_enabled else MemoryBus()
    return _bus


def set_bus(b) -> None:
    global _bus
    _bus = b
