# infra

Docker Compose untuk server pusat: PostgreSQL/PostGIS, Valkey, backend, ntfy, Mosquitto (TLS), Caddy (HTTPS),
dan Valhalla (profil `routing`, milik Faris). Pemilik: **Samuel**.

| File | Isi |
|---|---|
| `docker-compose.yml` | Staging/produksi. Runtime: Docker Engine atau Podman |
| `docker-compose.dev.yml` | Lokal: DB, Valkey, ntfy di `127.0.0.1`; backend opsional (`--profile backend`) |
| `Caddyfile` | HTTPS otomatis, HSTS, CSP frontend, `/api/*` ke backend (SSE tanpa buffer), `ntfy.<domain>` |
| `mosquitto/` | MQTT TLS 8883, akun backend dan akun perangkat dengan akses per kecamatan |

## Deploy frontend Vercel dan backend VPS

Contoh ini memakai `app.domainkamu.id` untuk Vercel serta `api.domainkamu.id` dan
`ntfy.api.domainkamu.id` untuk VPS. Ganti semua nama contoh dengan domain tim. Frontend dan API
memakai subdomain HTTPS dari domain yang sama agar cookie sesi petugas dapat digunakan.

### 1. Siapkan VPS dan DNS

Gunakan VPS Linux x86-64 dengan [Docker Engine dan plugin Compose](https://docs.docker.com/engine/install/ubuntu/).
Buat record DNS `A` untuk `api.domainkamu.id` dan `ntfy.api.domainkamu.id` yang menunjuk ke IP publik VPS.
Buka port TCP 80 dan 443 agar Caddy dapat memasang sertifikat HTTPS.

### 2. Siapkan konfigurasi backend

Jalankan perintah ini sekali pada VPS Ubuntu baru lewat SSH. Simpan nilai yang dicetak oleh pembuat kunci.

```bash
sudo apt update
sudo apt install -y git python3-venv
git clone https://github.com/ayamedayoo/gethok-tular.git
cd gethok-tular
cp .env.example .env
chmod 600 .env
python3 -m venv .venv
.venv/bin/python -m pip install pynacl cryptography
.venv/bin/python scripts/gen_keys.py secrets/
sudo chown 10001:10001 secrets/ed25519.key
nano .env
```

UID `10001` adalah pengguna backend di kontainer Docker. Hak akses kunci tetap `600`.
Di `.env`, ubah nilai berikut dan isi `JWT_SECRET`, `FERNET_KEY`, `POSTGRES_PASSWORD`,
dan `SEED_DEMO_PASSWORD` dengan nilai yang dicetak skrip.

```dotenv
APP_ENV=staging
DOMAIN=api.domainkamu.id
ACME_EMAIL=email-anda@example.com
APP_BASE_URL=https://app.domainkamu.id
FRONTEND_ORIGIN=https://app.domainkamu.id
NTFY_PUBLIC_URL=https://ntfy.api.domainkamu.id
SENDER_DOMAIN=api.domainkamu.id
MAGMA_MODE=fixture
SCHEDULER_ENABLED=true
MQTT_ENABLED=false
```

Salin origin frontend persis, tanpa garis miring di akhir. `APP_BASE_URL` dipakai untuk tautan
publik dan `FRONTEND_ORIGIN` untuk mengizinkan permintaan dari frontend.

### 3. Jalankan backend

```bash
sudo docker compose -f infra/docker-compose.yml --env-file .env up -d --build --wait backend caddy
curl -fsS https://api.domainkamu.id/api/public/health
```

Perintah ini juga menyalakan PostgreSQL/PostGIS, Valkey, dan ntfy. Periksa respons JSON `magma_mode: fixture`
dan tunggu sampai `status: ok` setelah polling pertama. Jika API gagal, lihat log dengan
`sudo docker compose -f infra/docker-compose.yml --env-file .env logs --tail=80 backend caddy`.
Untuk perangkat Kentongan Mesh dan rute jalan, lihat panduan [MQTT](#akun-perangkat-mqtt-per-kecamatan)
dan [Valhalla](#valhalla-rute-evakuasi-profil-routing).

### 4. Deploy frontend di Vercel

Buka Vercel, pilih **Add New → Project**, lalu impor repo `ayamedayoo/gethok-tular`. Isi pengaturan berikut.

| Pengaturan | Nilai |
|---|---|
| Production Branch | `main` |
| Root Directory | `frontend` |
| Framework Preset | Vite |
| Node.js Version | `24.x` |
| Build Command | `npm run build` |
| Output Directory | `dist` |
| Environment Variable → Production | `VITE_API_MODE=live` |
| Environment Variable → Production | `VITE_API_BASE_URL=https://api.domainkamu.id` |

Klik **Deploy**, lalu tambahkan `app.domainkamu.id` lewat **Settings → Domains** dan ikuti DNS yang
ditampilkan Vercel. Jika variabel diubah setelah build, jalankan **Redeploy**.
[Panduan root proyek](https://vercel.com/docs/monorepos) · [Panduan domain Vercel](https://vercel.com/docs/domains/working-with-domains/add-a-domain)

Uji dari domain frontend tim. Buka `/cek` secara langsung, masuk di `/masuk` dengan akun
`admin` dan kata sandi dari `SEED_DEMO_PASSWORD`, lalu muat ulang `/ops` untuk memeriksa sesi.
Untuk demo frontend mandiri pada alamat `*.vercel.app`, gunakan `VITE_API_MODE=mock` dan kosongkan `VITE_API_BASE_URL`.

### 5. Hubungkan backend ke MAGMA

Setelah uji dengan data contoh berhasil, atur `MAGMA_MODE=live`, `MAGMA_APP_ID`,
dan `MAGMA_SECRET_KEY` di `.env` VPS. Simpan kredensial hanya di VPS.
Jalankan ulang perintah Compose pada langkah 3, lalu periksa `magma_mode: live` dan
`status: ok` di endpoint health. Lanjutkan dengan [pengecekan setelah deploy](#pengecekan-setelah-deploy).

## Deploy staging satu origin lewat Caddy

Prasyarat: VPS Linux dengan Docker Engine, DNS `A` untuk `<domain>` dan `ntfy.<domain>` mengarah ke VPS,
port 80/443/8883 terbuka.

Belum punya domain? Pakai `DOMAIN=<ip-vps-dengan-strip>.sslip.io` (contoh `203-0-113-7.sslip.io`). DNS sslip.io
mengarah otomatis ke IP itu, dan Caddy tetap bisa mengambil sertifikat HTTPS Let's Encrypt.

Sebelum mengisi kredensial MAGMA, cek IP VPS di https://mxtoolbox.com/blacklists.aspx. Menurut panitia, IP yang masuk
daftar hitam ditolak MAGMA dengan halaman "Request Rejected". Tempel `MAGMA_SECRET_KEY` tanpa spasi atau baris baru.

```bash
git clone https://github.com/ayamedayoo/gethok-tular && cd gethok-tular
python3 -m venv .venv
.venv/bin/python -m pip install pynacl cryptography
.venv/bin/python scripts/gen_keys.py secrets/   # salin nilai yang dicetak
sudo chown 10001:10001 secrets/ed25519.key
cp .env.example .env && nano .env
#   APP_ENV=staging, MAGMA_MODE=live, MAGMA_APP_ID/MAGMA_SECRET_KEY (hanya di sini),
#   DOMAIN, ACME_EMAIL, APP_BASE_URL=https://<domain>, FRONTEND_ORIGIN=https://<domain>,
#   NTFY_PUBLIC_URL=https://ntfy.<domain>, SENDER_DOMAIN=<domain>, SCHEDULER_ENABLED=true,
#   JWT_SECRET, FERNET_KEY, POSTGRES_PASSWORD, SEED_DEMO_PASSWORD, MQTT_PASSWORD
chmod 600 .env
set -a && . ./.env && set +a && sudo --preserve-env=DOMAIN,MQTT_PASSWORD sh infra/mosquitto/gen-secrets.sh
(cd frontend && npm ci && VITE_API_MODE=live npm run build)   # wajib live; bawaan mock. Hasil di frontend/dist
docker compose -f infra/docker-compose.yml --env-file .env up -d --build
docker compose -f infra/docker-compose.yml exec backend python -m app.seed --hazards
curl https://<domain>/api/public/health
```

Setelah itu anggota tim memakai **backend staging**, bukan API MAGMA langsung (PRD 9.3).

## Akun perangkat MQTT per kecamatan

Jalankan dari root repo di server broker. Gunakan password acak yang berbeda untuk setiap akun dan simpan di
penyimpanan rahasia perangkat. Untuk input skrip, sediakan berkas lokal berizin `600` dengan satu baris password.

```sh
sudo sh infra/mosquitto/provision-user.sh gateway 3404170 < /path/password-gateway
sudo sh infra/mosquitto/provision-user.sh node 3404170 wifi-kalitengah < /path/password-node
```

Contoh ini membuat akun `gateway-3404170` dan `node-3404170-wifi-kalitengah`. Keduanya hanya dapat menerima
kabar dan perintah bunyi untuk kecamatan `3404170`. Gateway mengirim atas nama node LoRa di kecamatannya.
Node WiFi hanya dapat menerbitkan ACK, laporan, dan telemetri pada topik dengan ID perangkatnya sendiri.
Backend pusat tetap memakai akun `backend`. Salin sertifikat publik CA ke gateway dan perangkat.

Saat upgrade dari akun `gateway` lama, siapkan akun pengganti, jalankan kembali `gen-secrets.sh`, lalu
perbarui konfigurasi perangkat, backend, dan broker bersama. Skrip mempertahankan CA, menghapus akun
bersama lama, dan menerbitkan sertifikat server dengan nama internal `mosquitto` bila diperlukan. Gunakan
`docker compose -f infra/docker-compose.yml --env-file .env up -d --build backend mosquitto` saat upgrade
pertama agar broker membaca lokasi ACL baru.

Untuk menambah perangkat setelah upgrade, muat ulang broker dengan
`docker compose -f infra/docker-compose.yml --env-file .env kill -s HUP mosquitto`. Untuk rotasi password
akun yang sedang terhubung, restart broker agar semua perangkat login kembali dengan password terbaru.

## Pengecekan setelah deploy

- `https://<domain>/api/public/health` → `status: ok` setelah ± 10 menit (semua job polling sudah jalan sekali).
- `GET /api/ops/quota` (akun admin) → pemakaian harian jauh di bawah 5.000, `token_days_remaining` terisi.
- Login MAGMA tercatat sekali di log backend (`Login MAGMA (token belum ada)`); restart kontainer tidak login ulang
  karena token disimpan terenkripsi di DB.
- `python scripts/verify_log.py https://<domain>` → rantai log utuh dan tanda tangan sah.

## Valhalla (rute evakuasi, profil `routing`)

Valhalla membangun graf jalan dari ekstrak OpenStreetMap (© OpenStreetMap contributors, ODbL 1.0). Tile untuk seluruh
Jawa butuh RAM lebih dari 8 GB. Untuk demo cukup kotak wilayah gunung: hasilnya ±10 MB (Merapi), pemotongan ±20 menit dan pembangunan tile beberapa menit.

```bash
mkdir -p infra/valhalla
curl -L -o /tmp/java.osm.pbf https://download.geofabrik.de/asia/indonesia/java-latest.osm.pbf
pip install osmium
python scripts/clip_osm.py /tmp/java.osm.pbf infra/valhalla/merapi.osm.pbf --bbox 110.20,-7.85,110.65,-7.40
docker compose -f infra/docker-compose.yml --env-file .env --profile routing up -d valhalla
docker compose -f infra/docker-compose.yml logs -f valhalla      # tunggu "Starting the server"
```

Setelah start pertama, naikkan batas panjang poligon pengecualian. Nilai bawaannya ±10 km, sedangkan zona bahaya bisa
lebih panjang. Ubah `infra/valhalla/valhalla.json` → `service_limits.max_exclude_polygons_length` menjadi `100000`,
lalu `docker compose ... restart valhalla`. Backend memakai `VALHALLA_URL=http://valhalla:8002`. Bila Valhalla mati,
`/api/public/route` membalas 503 dengan pesan "ikuti arahan petugas". Rencana jemput memakai estimasi garis lurus
dan menandai `matrix_source: estimasi_garis_lurus`.

Gladi Digital (F22) memakai ekstrak OSM yang sama. Isi `GLADI_OSM_PATH=/srv/valhalla/merapi.osm.pbf` di `.env`
(folder `infra/valhalla` sudah terpasang ke backend). Permintaan gladi pertama membangun graf jalan (±30 detik untuk
Merapi) dan menyimpannya sebagai `merapi.gladi.pkl`. Permintaan berikutnya selesai dalam beberapa detik.

Paket adopsi untuk BPBD (biaya, peran, wilayah lain, pemeliharaan): [docs/ADOPSI_BPBD.md](../docs/ADOPSI_BPBD.md).

## Catatan

- `secrets/` dan `.env` di-gitignore. Kunci Ed25519, Fernet, kredensial MAGMA hanya ada di server.
- Backend berjalan dengan **1 worker**: penjadwal dan siaran SSE berada di proses yang sama.
- Jangan menjalankan skrip yang menarik tile WMS massal dari IP server (risiko blokir CSIRT ESDM, PRD 9.4).
