# backend

FastAPI. Pemilik: **Samuel** (`core`, `magma`, `alerts`, `auth`, `recovery`, `simulation`, `visual`) dan **Faris** (`evac`, `mesh`).
Kontrak: PRD Bagian 8.1, 10, 11. Default lokal `MAGMA_MODE=fixture` (tanpa memanggil API MAGMA).

## Menjalankan lokal

```bash
docker compose -f ../infra/docker-compose.dev.yml up -d db valkey ntfy
python -m venv .venv && .venv/Scripts/pip install -e ".[dev]"      # Linux/macOS: .venv/bin/...
cp ../.env.example .env        # isi FERNET_KEY & SEED_DEMO_PASSWORD (python ../scripts/gen_keys.py ../secrets)
alembic upgrade head
python -m app.seed --hazards   # wilayah demo, pengungsian sintetis, akun demo, zona di titik referensi
uvicorn app.main:app --reload  # http://localhost:8000/docs
```

Akun demo (password = `SEED_DEMO_PASSWORD`): `admin`, `bpbd.sleman`, `bpbd.magelang`, `desa.cangkringan`,
`posko.pakem`, `pengamat`.

## Test

```bash
docker run -d --name gt-test-db -e POSTGRES_USER=gethok -e POSTGRES_PASSWORD=gethok -e POSTGRES_DB=gethok_test \
  -p 55432:5432 postgis/postgis:16-3.4
pytest            # 68 test: klien MAGMA, pencocok, tanda tangan, feed CAP (validasi XSD), auth, simulasi, API
ruff check app tests ../scripts
pip-audit --skip-editable
```

## Struktur

| Modul | Isi | Fitur PRD |
|---|---|---|
| `app/magma/whitelist.py` | Daftar endpoint MAGMA yang boleh dipanggil + layer WMS resmi | F01 |
| `app/magma/client.py` | Satu-satunya pemanggil MAGMA: mode fixture/live, cache + hash payload, 401/403/429 | F01 |
| `app/magma/token.py` | Token disimpan terenkripsi; login maks 1×/jam; kunci `SET NX` | F01 |
| `app/magma/quota.py` | 50/menit, hitungan harian (reset 07.00 WIB), `Retry-After` | F01 |
| `app/magma/service.py` | Gabungan daftar gunung + status (verbatim), wilayah, `my-location` dibulatkan 3 desimal | F02, F03 |
| `app/magma/poller.py` | Jadwal polling PRD 9.2 (APScheduler) | F01, F04 |
| `app/alerts/normalize.py` | VAR/VEN/VONA/gempa/gerakan tanah/laporan khusus → kandidat, teks byte-per-byte | F04 |
| `app/alerts/matcher.py` | Pencocok kabar ke kecamatan (fungsi murni) | F04 |
| `app/alerts/service.py` | Idempoten, target, tanda tangan, log, kirim | F04, F05, F15 |
| `app/alerts/push.py` | ntfy per kecamatan (`gt-kec-*` / `gt-sim-*`) + SSE | F05 |
| `app/alerts/formats.py` | Format push, teks mesh ≤ 200 byte, naskah pengumuman | F05, F13, F17 |
| `app/alerts/signer.py`, `verify.py` | Ed25519 + log transparansi, halaman /cek | F15 |
| `app/alerts/feeds.py` | RSS 2.0, GeoJSON, CAP 1.2 | F16 |
| `app/auth/` | Argon2id, JWT 30 menit + refresh 7 hari (rotasi), RBAC + `region_scope`, lockout | F11 |
| `app/simulation/` | Mode Simulasi, skenario `fixtures/simulation/*.json` | F12 |
| `app/recovery/` | Kebutuhan logistik (`config/logistik.yaml`), laporan evaluasi | F20, F21 |
| `app/visual/` | Mata Kedua (mati bawaan) | F23 |
| `app/evac/`, `app/mesh/` | Zona, rute, pengungsian, jemput, absen dan kentongan | F06–F09, F13–F14, F19, F27 |

## Absen Evakuasi dan latihan

Migrasi `0003` menambah snapshot episode zona, laporan mengungsi mandiri, pencatatan jemput, serta
`checkins.simulation_run`. Jalankan `alembic upgrade head` sebelum memakai versi ini.
Episode berubah hanya ketika zona aktif berubah; draf tidak mengubah progres. Titik pada batas zona
terhitung melalui PostGIS `ST_Covers`. Status aman berasal dari check-in aktif di pengungsian di luar zona,
atau laporan mandiri petugas. Pengungsian yang ikut masuk zona harus dicatat kepindahannya melalui posko.

- `GET /api/ops/evac-progress?volcano_code=MER`: ringkasan, dusun, geometri, dan tonggak pelaksanaan.
- `GET /api/ops/evac-progress/{id}/households?dusun=&status=`: daftar sesuai cakupan akun.
- `POST /api/ops/households/{id}/self-evacuated`: wajib `confirm: true`.
- `GET /api/ops/evac-progress/{id}/report.md`: laporan agregat tanpa nama/kode keluarga, khusus BPBD/admin.
- `GET /api/ops/zones/{id}/impact`: pratinjau dampak sebelum persetujuan.

Setiap latihan memakai identitas sesi berbeda. Zona, check-in, laporan mandiri, jemput, dan daftar kabar
dari sesi sebelumnya tidak dipakai pada sesi baru maupun operasi biasa. Detail latihan tersedia melalui
`/api/public/sim/volcanoes/{code}` dan `/api/public/sim/alerts/{id}`.

Migrasi `0005` memisahkan jalan putus dan laporan Mesh per sesi. Laporan latihan dari gateway wajib
membawa ID sesi aktif. Pesan operasi tanpa penanda latihan disimpan di catatan operasi. Baris lama
dipertahankan di catatan operasi karena versi terdahulu tidak menyimpan ID sesi; tinjau catatan lama
bila broker atau database yang sama pernah dipakai untuk gladi.

Server `python -m tests.ui_server` hanya untuk pengujian UI: menerima database bernama
`gethok_ui_test`, mengisi data sintetis, memakai sumber fixture dan antrean dalam memori,
serta memblokir resolusi domain ESDM. Server ini tidak mengaktifkan perangkat radio atau mesin rute.

## Kontrak untuk modul lain

- Panggil MAGMA **hanya** lewat `from app.magma.client import get_client` (atau `MagmaService`).
  Contoh `GetFeatureInfo` zona resmi (F06):
  `get_client().get("/api/public/geohazard/map-layer/wms", {"service": "WMS", "version": "1.1.1",
  "request": "GetFeatureInfo", "layers": "pmbgi:ga_rek", "query_layers": "pmbgi:ga_rek", "info_format":
  "application/json", ...}, ttl_s=86400)`. Layer di luar daftar resmi ditolak sebelum dikirim.
- Kirim kabar ke mesh (F13): `formats.mesh_text(alert, "L3")` sudah menjamin ≤ 200 byte dan memuat
  `MAGMA-PVMBG bukan kanal resmi`; data simulasi diawali `SIM|`.
- Siaran SSE: `from app.alerts.push import broker; broker.publish(region_id, "route_update", {...})`.
- Respons data bencana memakai `app.core.envelope.envelope(data, attribution(...), simulated)`.
- Peran: `Depends(require_roles("bpbd", "admin"))` dan `ensure_region(user, region_id)`.
