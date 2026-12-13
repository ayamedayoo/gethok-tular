# Daftar Komponen dan Dependensi

Wajib: nama, versi, sumber, lisensi (Peraturan Bagian 6.5, Ketentuan Teknis Bagian 10). Versi diisi dari lockfile sebelum submit. Rencana awal ada di PRD Bagian 14.

## Backend (Python)
Dikunci di `backend/pyproject.toml`. Lisensi dibaca dari metadata paket (12 Des 2026).

| Nama | Versi | Sumber | Lisensi |
|---|---|---|---|
| FastAPI | 0.168.0 | https://github.com/fastapi/fastapi | MIT |
| Starlette (dependensi FastAPI) | 1.10.0 | https://github.com/encode/starlette | BSD-3-Clause |
| Uvicorn | 0.56.0 | https://github.com/encode/uvicorn | BSD-3-Clause |
| Pydantic | 2.14.4 | https://github.com/pydantic/pydantic | MIT |
| pydantic-settings | 2.16.4 | https://github.com/pydantic/pydantic-settings | MIT |
| SQLAlchemy | 2.1.10 | https://github.com/sqlalchemy/sqlalchemy | MIT |
| GeoAlchemy2 | 0.21.0 | https://github.com/geoalchemy/geoalchemy2 | MIT |
| Alembic | 1.20.1 | https://github.com/sqlalchemy/alembic | MIT |
| psycopg 3 | 3.3.10 | https://github.com/psycopg/psycopg | LGPL-3.0-only |
| HTTPX | 0.29.0 | https://github.com/encode/httpx | BSD-3-Clause |
| APScheduler | 3.11.3 | https://github.com/agronholm/apscheduler | MIT |
| redis-py (klien ke Valkey) | 8.2.0 | https://github.com/redis/redis-py | MIT |
| PyNaCl | 1.6.2 | https://github.com/pyca/pynacl | Apache-2.0 |
| cryptography | 51.0.1 | https://github.com/pyca/cryptography | Apache-2.0 OR BSD-3-Clause |
| argon2-cffi | 25.1.0 | https://github.com/hynek/argon2-cffi | MIT |
| PyJWT | 2.15.1 | https://github.com/jpadilla/pyjwt | MIT |
| slowapi | 0.1.10 | https://github.com/laurentS/slowapi | MIT |
| Shapely | 2.2.0 | https://github.com/shapely/shapely | BSD-3-Clause |
| lxml | 6.2.1 | https://github.com/lxml/lxml | BSD-3-Clause |
| segno (QR) | 1.6.6 | https://github.com/heuer/segno | BSD-3-Clause |
| PyYAML | 6.0.4 | https://github.com/yaml/pyyaml | MIT |
| NumPy | 2.5.5 | https://github.com/numpy/numpy | BSD-3-Clause (dengan komponen 0BSD/MIT/Zlib) |
| Pillow | 13.0.0 | https://github.com/python-pillow/Pillow | MIT-CMU |
| OR-Tools (jemput prioritas F09) | 9.15 | https://github.com/google/or-tools | Apache-2.0 |
| ↳ protobuf, absl-py, immutabledict, pandas (ikut OR-Tools) | – | – | BSD-3 · Apache-2.0 · MIT · BSD-3 |
| paho-mqtt (Kentongan Mesh F13) | 2.2.0 | https://github.com/eclipse-paho/paho.mqtt.python | EPL-2.0 / EDL-1.0 (BSD-3) |

Alat pengembangan & uji (tidak ikut runtime): pytest 9.2.0 (MIT), fakeredis 2.41.0 (BSD-3), respx 0.23.1 (BSD-3),
ruff 0.17.7 (MIT), pip-audit 2.7.3 (Apache-2.0). Skema `CAP-v1.2.xsd` (OASIS) disimpan di `backend/tests/data` hanya
untuk validasi feed CAP. pyosmium (BSD-2-Clause, https://github.com/osmcode/pyosmium) dipakai `scripts/clip_osm.py`
untuk memotong ekstrak OSM sebelum membangun tile Valhalla.

## Frontend (npm)
| Nama | Versi | Sumber | Lisensi |
|---|---|---|---|
| `@fontsource-variable/geist` | 5.3.1 | https://www.npmjs.com/package/@fontsource-variable/geist | OFL-1.1 |
| `@tabler/icons-react` | 3.58.0 | https://github.com/tabler/tabler-icons | MIT |
| `@tabler/icons` (dependensi `@tabler/icons-react`) | 3.58.0 | https://github.com/tabler/tabler-icons | MIT |

## Infrastruktur / runtime
| Nama | Versi | Sumber | Lisensi |
|---|---|---|---|
| Python (image `python:3.12-slim`) | 3.12 | https://www.python.org | PSF-2.0 (image dasar Debian, lisensi paket Debian) |
| PostgreSQL + PostGIS (image `postgis/postgis`) | 16 + 3.4 | https://postgis.net | PostgreSQL License + GPL-2.0 |
| Valkey | 8 | https://github.com/valkey-io/valkey | BSD-3-Clause |
| ntfy | 2.11.0 | https://github.com/binwiederhier/ntfy | Apache-2.0 / GPL-2.0 (dual) |
| Eclipse Mosquitto | 2.0.20 | https://github.com/eclipse/mosquitto | EPL-2.0 / EDL-1.0 |
| Caddy | 2.8 | https://github.com/caddyserver/caddy | Apache-2.0 |
| Valhalla (image `ghcr.io/valhalla/valhalla-scripted`) | 3.x | https://github.com/valhalla/valhalla | MIT |
| Docker Engine / Podman (runtime kontainer) | – | https://github.com/moby/moby · https://github.com/containers/podman | Apache-2.0 |

## IoT (firmware & perangkat lunak)
| Nama | Versi | Sumber | Lisensi |
|---|---|---|---|
| Firmware Meshtastic (node LoRa, tanpa modifikasi) | 2.x | https://github.com/meshtastic/firmware | GPL-3.0 |
| meshtastic (Python, dipakai `iot/mesh-gateway`) | 2.7 | https://github.com/meshtastic/python | GPL-3.0 → `gateway.py` GPL-3.0-or-later |
| pypubsub (ikut meshtastic) | 4.x | https://github.com/schollii/pypubsub | BSD-2-Clause |
| paho-mqtt (gateway) | 2.2.0 | https://github.com/eclipse-paho/paho.mqtt.python | EPL-2.0 / EDL-1.0 |
| Arduino-ESP32 core (firmware cadangan) | 3.x | https://github.com/espressif/arduino-esp32 | LGPL-2.1 |
| PubSubClient | 2.8 | https://github.com/knolleary/pubsubclient | MIT |
| ArduinoJson | 7.x | https://github.com/bblanchon/ArduinoJson | MIT |
| Adafruit SSD1306 + Adafruit GFX | – | https://github.com/adafruit/Adafruit_SSD1306 | BSD |

## Data & API eksternal
| Nama | Sumber | Lisensi / ketentuan |
|---|---|---|
| API MAGMA Indonesia | PVMBG, https://magma.esdm.go.id | Sesuai ketentuan MAGMA API Hackathon 2026 & NDA |
| OpenStreetMap | https://www.openstreetmap.org | ODbL 1.0, atribusi "© OpenStreetMap contributors" |
