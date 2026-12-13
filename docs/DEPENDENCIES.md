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
| Mesa (Gladi Digital F22) | 3.5.4 | https://github.com/projectmesa/mesa | Apache-2.0 |
| NetworkX (graf jalan F22) | 3.7 | https://github.com/networkx/networkx | BSD-3-Clause |
| pyosmium (baca ekstrak OSM F22) | 4.4.0 | https://github.com/osmcode/pyosmium | BSD-2-Clause |
| SciPy (indeks spasial F22) | 1.18.1 | https://github.com/scipy/scipy | BSD-3-Clause |
| ↳ pandas, tqdm (ikut Mesa) | – | – | BSD-3 · MPL-2.0/MIT |
| python-multipart (unggah foto F24) | 0.0.34 | https://github.com/Kludex/python-multipart | Apache-2.0 |
| open_clip_torch (opsional, extra `clip`, F24) | 3.x | https://github.com/mlfoundations/open_clip | MIT |
| ↳ bobot `ViT-B-32` / `laion2b_s34b_b79k` | – | https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K | MIT |
| ↳ PyTorch CPU (opsional) | 2.x | https://github.com/pytorch/pytorch | BSD-3-Clause |
| eSpeak NG (pengumuman suara, paket Debian `espeak-ng`, dipanggil sebagai program) | 1.52.0 | https://github.com/espeak-ng/espeak-ng | GPL-3.0-or-later |
| Piper (opsional, `TTS_ENGINE=piper`, tidak dipasang bawaan) | 1.x | https://github.com/OHF-Voice/piper1-gpl | GPL-3.0-or-later |

Alat pengembangan & uji (tidak ikut runtime): pytest 9.2.0 (MIT), fakeredis 2.41.0 (BSD-3), respx 0.23.1 (BSD-3),
ruff 0.17.7 (MIT), pip-audit 2.7.3 (Apache-2.0). Skema `CAP-v1.2.xsd` (OASIS) disimpan di `backend/tests/data` hanya
untuk validasi feed CAP. pyosmium (BSD-2-Clause, https://github.com/osmcode/pyosmium) dipakai `scripts/clip_osm.py`
untuk memotong ekstrak OSM sebelum membangun tile Valhalla.

Catatan suara Piper: suara Indonesia resmi Piper (`id_ID-news_tts-medium`) dilatih dari dataset berlisensi
CC BY-NC-SA 4.0, sehingga tidak dipasang bawaan. Bawaan memakai eSpeak NG.

## Frontend (npm)

Versi berikut dibaca dari paket terpasang. [Lockfile frontend](../frontend/package-lock.json) juga mencatat versi, sumber, dan lisensi dependensi transitif. Build menyertakan `dist/third-party-licenses.md` untuk paket yang masuk bundle.

| Nama | Versi | Sumber | Lisensi |
|---|---|---|---|
| @fontsource-variable/figtree | 5.3.1 | https://www.npmjs.com/package/@fontsource-variable/figtree | OFL-1.1 |
| @fontsource-variable/jetbrains-mono | 5.3.1 | https://www.npmjs.com/package/@fontsource-variable/jetbrains-mono | OFL-1.1 |
| @tanstack/react-query | 5.108.7 | https://www.npmjs.com/package/@tanstack/react-query | MIT |
| @zxing/browser | 0.2.1 | https://www.npmjs.com/package/@zxing/browser | MIT |
| @zxing/library | 0.23.0 | https://www.npmjs.com/package/@zxing/library | Apache-2.0 |
| lucide-react | 0.577.0 | https://www.npmjs.com/package/lucide-react | ISC |
| maplibre-gl | 5.24.1 | https://www.npmjs.com/package/maplibre-gl | BSD-3-Clause |
| qrcode | 1.5.4 | https://www.npmjs.com/package/qrcode | MIT |
| react | 19.3.1 | https://www.npmjs.com/package/react | MIT |
| react-dom | 19.3.1 | https://www.npmjs.com/package/react-dom | MIT |
| react-router | 7.18.7 | https://www.npmjs.com/package/react-router | MIT |
| @eslint/js | 10.0.1 | https://www.npmjs.com/package/@eslint/js | MIT |
| @tailwindcss/vite | 4.3.5 | https://www.npmjs.com/package/@tailwindcss/vite | MIT |
| @testing-library/jest-dom | 6.10.0 | https://www.npmjs.com/package/@testing-library/jest-dom | MIT |
| @testing-library/react | 16.3.3 | https://www.npmjs.com/package/@testing-library/react | MIT |
| @testing-library/user-event | 14.6.15 | https://www.npmjs.com/package/@testing-library/user-event | MIT |
| @types/geojson | 7946.0.16 | https://www.npmjs.com/package/@types/geojson | MIT |
| @types/qrcode | 1.5.6 | https://www.npmjs.com/package/@types/qrcode | MIT |
| @types/react | 19.3.3 | https://www.npmjs.com/package/@types/react | MIT |
| @types/react-dom | 19.3.0 | https://www.npmjs.com/package/@types/react-dom | MIT |
| @vitejs/plugin-react | 5.2.0 | https://www.npmjs.com/package/@vitejs/plugin-react | MIT |
| eslint | 10.17.0 | https://www.npmjs.com/package/eslint | MIT |
| eslint-plugin-react-hooks | 7.1.1 | https://www.npmjs.com/package/eslint-plugin-react-hooks | MIT |
| eslint-plugin-react-refresh | 0.5.8 | https://www.npmjs.com/package/eslint-plugin-react-refresh | MIT |
| globals | 17.15.0 | https://www.npmjs.com/package/globals | MIT |
| jsdom | 26.1.0 | https://www.npmjs.com/package/jsdom | MIT |
| tailwindcss | 4.3.5 | https://www.npmjs.com/package/tailwindcss | MIT |
| typescript | 5.9.3 | https://www.npmjs.com/package/typescript | Apache-2.0 |
| typescript-eslint | 8.75.0 | https://www.npmjs.com/package/typescript-eslint | MIT |
| vite | 7.3.8 | https://www.npmjs.com/package/vite | MIT |
| vitest | 4.1.12 | https://www.npmjs.com/package/vitest | MIT |

Alat audit antarmuka terpisah: axe-core 4.14.1 (MPL-2.0), https://registry.npmjs.org/axe-core/4.14.1. Paket diverifikasi dengan SHA-512 dari metadata npm dan dijalankan pada browser uji. Tidak ditambahkan ke dependensi aplikasi atau build produksi.

### Sumber peta dan fixture frontend

| Sumber | Pemakaian | Lisensi dan atribusi |
|---|---|---|
| OpenFreeMap / OpenMapTiles | Gaya Positron untuk peta vektor dan label jalan | Proyek OpenFreeMap MIT, data OpenStreetMap ODbL. Atribusi pada kontrol peta. Instance publik dapat diganti dengan layanan yang dikelola sendiri melalui `VITE_BASEMAP_STYLE`. https://openfreemap.org/ |
| EOxCloudless / Sentinel-2 2016 | Citra satelit historis, tile sampai zoom 14 | CC BY 4.0. Atribusi EOxCloudless by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016) pada peta. Layanan publik mengikuti ketentuan penggunaan EOX. https://cloudless.eox.at/documentation/faq |
| NASA Blue Marble / GIBS | Cadangan citra historis jika sumber utama gagal | Data NASA terbuka, ucapan terima kasih NASA Blue Marble / GIBS pada peta. https://nasa-gibs.github.io/gibs-api-docs/access-basics/ |
| AWS Terrain Tiles | Relief terrarium | Data terbuka dengan atribusi Terrain Tiles / AWS Open Data dan sumber asal. https://registry.opendata.aws/terrain-tiles/ |
| OpenStreetMap / Overpass | Titik referensi dusun dalam contoh Merapi | ODbL 1.0. Kalitengah Lor node 10980585803, Kalitengah Kidul 10980585802, Srunen 10980585796, Petung 10980601905. Nama Kinahrejo/Pangukrejo mengikuti brief, dengan titik referensi Kanarejo 10979143110/Pangunrejo 10980601910. Titik referensi bukan koordinat rumah warga. |
| OpenStreetMap / OSRM demo | Fixture geometri rute dari Kalitengah Lor ke Wukirsari dan Argomulyo | Data OSM ODbL, perangkat OSRM BSD-2-Clause. Permintaan satu kali per tujuan/moda pada 13 Desember 2026, tidak dipanggil selama demo. https://routing.openstreetmap.de/ |
| Figtree, JetBrains Mono | Font yang disajikan lokal melalui Fontsource | SIL OFL 1.1. Salinan lisensi distribusi disertakan di `licenses/` dalam build. [Figtree](../frontend/public/licenses/figtree.txt) · [JetBrains Mono](../frontend/public/licenses/jetbrains-mono.txt) |

Angka pengungsian dan seluruh keluarga merupakan data sintetis latihan. Lingkaran 5/7 km merupakan geometri contoh skenario. Data zona resmi pada mode live harus berasal dari backend melalui official_zone_geometry. Citra satelit merupakan latar historis, bukan pengamatan bencana terkini. Label tahun citra terlihat pada peta; jalan dan nama wilayah ditumpangkan dari data vektor. Service worker dibuat melalui plugin Vite lokal tanpa dependensi runtime tambahan; hanya kerangka aplikasi dan aset statis yang disimpan, bukan API atau tile peta.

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
Alat pengujian CI: Playwright Python 1.66.0 (Apache-2.0,
https://github.com/microsoft/playwright-python) dan pip 26.3.1 (MIT,
https://github.com/pypa/pip). Keduanya tidak dimasukkan ke bundle frontend.

| Nama | Sumber | Lisensi / ketentuan |
|---|---|---|
| API MAGMA Indonesia | PVMBG, https://magma.esdm.go.id | Sesuai ketentuan MAGMA API Hackathon 2026 & NDA |
| OpenStreetMap | https://www.openstreetmap.org | ODbL 1.0, atribusi "© OpenStreetMap contributors" |

## Kanal dan modul sains (tambahan)
| Nama | Versi | Sumber | Lisensi / ketentuan |
|---|---|---|---|
| SMS Gateway for Android (aplikasi di HP gerbang desa, opsional) | 1.x | https://github.com/capcom6/android-sms-gateway | Apache-2.0 |
| WhatsApp Business Cloud API (opsional) | Graph API v21.0 | https://developers.facebook.com/docs/whatsapp/cloud-api | Layanan proprietary Meta. Kanal SMS Gateway for Android dan ntfy dapat dijalankan sendiri sebagai alternatif pengiriman kabar. WhatsApp hanya aktif bila kredensial diisi. |
| segno (QR wisatawan) | sudah terpasang | https://github.com/heuer/segno | BSD-3-Clause |
| Open-Meteo (angin dan hujan, layanan data) | API v1 | https://open-meteo.com | Kode AGPL-3.0; data CC BY 4.0, atribusi "Open-Meteo.com" |
| Copernicus Sentinel-1 RTC via Microsoft Planetary Computer | koleksi `sentinel-1-rtc` | https://planetarycomputer.microsoft.com | CC BY 4.0; "Contains modified Copernicus Sentinel data" |
| rasterio (hanya untuk skrip luring `scripts/sar_change.py`) | >=1.4,<2 | https://github.com/rasterio/rasterio | BSD-3-Clause |
| Koefisien IPE Allen, Wald & Worden (2012) | – | doi:10.1007/s10950-012-9278-7 (angka diverifikasi silang dengan tabel uji OpenQuake) | Publikasi ilmiah; hanya angka koefisien yang dipakai |
| Gambar helicorder uji `backend/tests/data/heli_avo_*.png` | diunduh 13 Des 2026 | Alaska Volcano Observatory / U.S. Geological Survey, https://avo.alaska.edu/webicorders/ | Karya pemerintah AS (USGS), domain publik; atribusi "AVO/USGS". Hanya untuk uji pembaca helicorder |
| Foto gunung api `frontend/public/gunung/*.webp` (66 gunung) | diunduh 13 Des 2026 | Wikimedia Commons, dicocokkan lewat ID Smithsonian GVP di Wikidata (P1886) | Domain publik, CC0, CC BY, dan CC BY-SA sesuai berkas; pembuat dan lisensi per foto di `frontend/public/gunung/KREDIT.md` dan ditampilkan di bawah foto |
| Lukisan *Merapi* (Raden Saleh, 1865) dan foto desa abu (AusAID/Jeong Park) `frontend/public/visual/` | diunduh 13 Des 2026 | Wikimedia Commons | Domain publik; CC BY 2.0. Lihat `frontend/public/visual/KREDIT.md` |
| Logo Gethok Tular `frontend/public/brand/` | 13 Des 2026 | Tim Gethok Tular | Milik tim |
| Contoh respons resmi MAGMA (`fixtures/magma/helicorder_*.json`, `volcano_status.json`, `ven_filter.json`, `vona_filter.json`) | – | Dokumentasi Postman MAGMA API, https://documenter.getpostman.com/view/8106830/2sBY4Mu1rW | Contoh dari dokumentasi resmi penyelenggara; hanya untuk mode fixture dan uji |
