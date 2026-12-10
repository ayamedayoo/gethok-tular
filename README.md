# Gethok Tular

Platform siklus penuh bencana geologi berbasis **API MAGMA Indonesia (PVMBG)**: gladi, peringatan, evakuasi, sampai pemulihan.

> **Penting.** Gethok Tular **bukan kanal peringatan resmi PVMBG**. Seluruh data bencana bersumber dari **MAGMA Indonesia, PVMBG** dan ditampilkan apa adanya, lengkap dengan waktu pembaruan.

Dibuat untuk **MAGMA API Hackathon 2026** oleh William, Samuel (ketua), dan Faris.

## Masalah
Informasi resmi MAGMA sudah lengkap, tetapi tidak sampai ke warga yang tepat pada waktu yang tepat, hilang saat sinyal mati, kalah cepat dari hoaks, dan tidak tersambung ke proses evakuasi dan pemulihan.

## Fitur utama
| Fase | Fitur |
|---|---|
| Pra-bencana | Cek zona bahaya lokasi, Gladi Digital (simulasi evakuasi) |
| Saat status naik | Penerus kabar per kecamatan (push), Kentongan Mesh (LoRa, tetap jalan tanpa internet), Cek Keaslian (tanda tangan digital + log transparansi), feed RSS/GeoJSON/CAP |
| Tanggap darurat | Rute evakuasi dinamis menghindari zona, jemput prioritas kelompok rentan (VRP), check-in & okupansi pengungsian, cari keluarga |
| Pasca-bencana | Kebutuhan logistik per pengungsian, laporan evaluasi otomatis |

Detail lengkap: [docs/PRD.md](docs/PRD.md).

## Pemanfaatan API MAGMA
Lihat [docs/API_USAGE.md](docs/API_USAGE.md) dan PRD Bagian 9.

## Teknologi
Python/FastAPI, PostgreSQL + PostGIS, Valkey, Valhalla, OR-Tools, ntfy, Mosquitto, Meshtastic, React + MapLibre, Caddy. Semua open source; daftar lengkap di [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md).

## Menjalankan (pengembangan)
```bash
cp .env.example .env        # isi nilai; MAGMA_MODE=fixture untuk lokal
docker compose -f infra/docker-compose.yml -f infra/docker-compose.dev.yml up
```
Petunjuk lengkap akan dilengkapi setelah skeleton selesai.

## Kontribusi
Baca [CONTRIBUTING.md](CONTRIBUTING.md) sebelum commit pertama.

## Hak cipta
Hak ekonomi atas karya ini dialihkan kepada PVMBG – Badan Geologi – Kementerian ESDM sesuai Peraturan MAGMA API Hackathon 2026. Hak moral tetap pada pencipta. Komponen pihak ketiga tunduk pada lisensinya masing-masing.
