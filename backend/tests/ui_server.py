"""Server uji UI lokal/CI dengan DB khusus, fixture sumber, dan antrean dalam memori.

Jalankan dari backend: TEST_DATABASE_URL=.../gethok_ui_test python -m tests.ui_server
Tidak dipakai untuk deployment. Layanan Valhalla/MQTT sengaja tidak diaktifkan.
"""
from __future__ import annotations

import os
import socket
from urllib.parse import urlsplit

url = os.environ.get("TEST_DATABASE_URL", "")
if not urlsplit(url).path.endswith("/gethok_ui_test"):
    raise RuntimeError("Server UI hanya boleh memakai database gethok_ui_test yang khusus uji.")
os.environ.setdefault("FRONTEND_ORIGIN", "http://127.0.0.1:5174")
os.environ["NTFY_PUBLIC_URL"] = "http://127.0.0.1:9"
os.environ["VALHALLA_URL"] = "http://127.0.0.1:9"

# Blokir resolusi domain terlarang sebelum aplikasi dibuat.
_resolve = socket.getaddrinfo


def _guard(host, *args, **kwargs):
    name = host.decode() if isinstance(host, bytes) else str(host)
    if name == "esdm.go.id" or name.endswith(".esdm.go.id"):
        raise RuntimeError("Jaringan ESDM diblokir pada server uji.")
    return _resolve(host, *args, **kwargs)


socket.getaddrinfo = _guard

from tests import conftest  # noqa: E402

conftest.migrated.__wrapped__()
_kv = conftest.fake_kv.__wrapped__()
next(_kv)
_db = conftest.db.__wrapped__(True)
db = next(_db)

from app.core.config import get_settings  # noqa: E402
from app.evac import zones  # noqa: E402
from app.magma.poller import refresh_region_hazards  # noqa: E402

get_settings().ntfy_base_url = "http://127.0.0.1:9"
get_settings().valhalla_url = "http://127.0.0.1:9"
refresh_region_hazards()
zones.refresh_all(db)

if __name__ == "__main__":
    import uvicorn

    from app.main import create_app

    uvicorn.run(create_app(), host="127.0.0.1", port=int(os.environ.get("UI_API_PORT", "8001")))
