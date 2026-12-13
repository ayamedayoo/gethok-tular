"""Pengiriman: topik ntfy per kecamatan (F05) dan SSE ke PWA.

Mode simulasi hanya boleh ke topik `gt-sim-*`; data resmi hanya ke `gt-kec-*`.
"""
from __future__ import annotations

import asyncio
import json
import logging
import threading
from collections import defaultdict
from typing import Any

import httpx

from app.core.config import get_settings

log = logging.getLogger("alerts.push")


def topic_for(region_id: str, simulated: bool) -> str:
    st = get_settings()
    prefix = st.ntfy_sim_topic_prefix if simulated else st.ntfy_topic_prefix
    if simulated and prefix == st.ntfy_topic_prefix:
        raise RuntimeError("prefix topik simulasi tidak boleh sama dengan topik resmi")
    return f"{prefix}{region_id}"


def topic_volcano(code: str, simulated: bool) -> str:
    """Topik per gunung untuk wisatawan dan pendaki (tidak terikat kecamatan tempat tinggal)."""
    st = get_settings()
    prefix = st.ntfy_sim_topic_prefix if simulated else st.ntfy_topic_prefix
    return f"{prefix}g-{code.lower()}"


def ntfy_publish(topic: str, title: str, message: str, click: str | None, simulated: bool,
                 http: httpx.Client | None = None) -> bool:
    st = get_settings()
    if simulated != topic.startswith(st.ntfy_sim_topic_prefix):
        raise RuntimeError(f"topik {topic} tidak cocok dengan mode simulated={simulated}")
    body: dict[str, Any] = {"topic": topic, "title": title, "message": message,
                            "tags": ["warning"] if not simulated else ["construction", "warning"]}
    if click:
        body["click"] = click
    try:
        cl = http or httpx.Client(timeout=10)
        r = cl.post(st.ntfy_base_url.rstrip("/") + "/", content=json.dumps(body, ensure_ascii=False).encode(),
                    headers={"Content-Type": "application/json"})
        ok = r.status_code < 300
        if not ok:
            log.error("ntfy %s gagal: %s", topic, r.status_code)
        return ok
    except httpx.HTTPError as exc:
        log.error("ntfy %s gagal: %s", topic, exc)
        return False


class SseBroker:
    """Siaran SSE dalam satu proses. Aman dipanggil dari thread penjadwal."""

    def __init__(self) -> None:
        self._subs: dict[str, set[asyncio.Queue]] = defaultdict(set)
        self._loop: asyncio.AbstractEventLoop | None = None
        self._lock = threading.Lock()

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def subscribe(self, channel: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        with self._lock:
            self._subs[channel].add(q)
        return q

    def unsubscribe(self, channel: str, q: asyncio.Queue) -> None:
        with self._lock:
            self._subs[channel].discard(q)

    def count(self, channel: str) -> int:
        return len(self._subs.get(channel, ()))

    def publish(self, channel: str, event: str, data: dict) -> int:
        with self._lock:
            subs = list(self._subs.get(channel, ()))
        msg = {"event": event, "data": data}
        for q in subs:
            if self._loop and self._loop.is_running():
                self._loop.call_soon_threadsafe(_put_nowait, q, msg)
            else:
                _put_nowait(q, msg)
        return len(subs)


def _put_nowait(q: asyncio.Queue, msg: dict) -> None:
    try:
        q.put_nowait(msg)
    except asyncio.QueueFull:
        pass


broker = SseBroker()
