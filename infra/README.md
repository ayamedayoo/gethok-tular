# infra

Docker Compose untuk server pusat: PostgreSQL/PostGIS, Valkey, backend, ntfy, Mosquitto (TLS), Caddy (HTTPS),
dan Valhalla (profil `routing`, milik Faris). Pemilik: **Samuel**.

| File | Isi |
|---|---|
| `docker-compose.yml` | Staging/produksi. Runtime: Docker Engine atau Podman |
| `docker-compose.dev.yml` | Lokal: DB, Valkey, ntfy di `127.0.0.1`; backend opsional (`--profile backend`) |
| `Caddyfile` | HTTPS otomatis, HSTS, CSP frontend, `/api/*` ke backend (SSE tanpa buffer), `ntfy.<domain>` |
| `mosquitto/` | MQTT hanya TLS 8883, tanpa anonim, ACL `backend`/`gateway` (PRD Bagian 12) |

## Deploy staging (sekali, di VPS)

Prasyarat: VPS Linux dengan Docker Engine, DNS `A` untuk `<domain>` dan `ntfy.<domain>` mengarah ke VPS,
port 80/443/8883 terbuka.

```bash
git clone https://github.com/ayamedayoo/gethok-tular && cd gethok-tular
python3 -m pip install pynacl cryptography && python3 scripts/gen_keys.py secrets/   # salin nilai yang dicetak
cp .env.example .env && nano .env
#   APP_ENV=staging, MAGMA_MODE=live, MAGMA_APP_ID/MAGMA_SECRET_KEY (hanya di sini),
#   DOMAIN, ACME_EMAIL, APP_BASE_URL=https://<domain>, FRONTEND_ORIGIN=https://<domain>,
#   NTFY_PUBLIC_URL=https://ntfy.<domain>, SENDER_DOMAIN=<domain>, SCHEDULER_ENABLED=true,
#   JWT_SECRET, FERNET_KEY, POSTGRES_PASSWORD, SEED_DEMO_PASSWORD, MQTT_PASSWORD, MQTT_GATEWAY_PASSWORD
chmod 600 .env
set -a && . ./.env && set +a && sh infra/mosquitto/gen-secrets.sh
(cd frontend && npm ci && npm run build)            # hasil di frontend/dist, dilayani Caddy
docker compose -f infra/docker-compose.yml --env-file .env up -d --build
docker compose -f infra/docker-compose.yml exec backend python -m app.seed --hazards
curl https://<domain>/api/public/health
```

Setelah itu anggota tim memakai **backend staging**, bukan API MAGMA langsung (PRD 9.3).

## Pengecekan setelah deploy

- `https://<domain>/api/public/health` → `status: ok` setelah ± 10 menit (semua job polling sudah jalan sekali).
- `GET /api/ops/quota` (akun admin) → pemakaian harian jauh di bawah 5.000, `token_days_remaining` terisi.
- Login MAGMA tercatat sekali di log backend (`Login MAGMA (token belum ada)`); restart kontainer tidak login ulang
  karena token disimpan terenkripsi di DB.
- `python scripts/verify_log.py https://<domain>` → rantai log utuh dan tanda tangan sah.

## Catatan

- `secrets/` dan `.env` di-gitignore. Kunci Ed25519, Fernet, kredensial MAGMA hanya ada di server.
- Backend berjalan dengan **1 worker**: penjadwal dan siaran SSE berada di proses yang sama.
- Jangan menjalankan skrip yang menarik tile WMS massal dari IP server (risiko blokir CSIRT ESDM, PRD 9.4).
