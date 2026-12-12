# Gethok Tular

> **Gethok Tular bukan kanal peringatan resmi PVMBG.** Seluruh data bencana bersumber dari **MAGMA Indonesia, PVMBG** dan ditampilkan apa adanya, lengkap dengan waktu pembaruan.

Dibuat untuk **MAGMA API Hackathon 2026** oleh William, Samuel (ketua), dan Faris.

Dokumentasi ini disusun mengikuti poin wajib Peraturan Bagian 6.3. Detail teknis lengkap ada di [docs/PRD.md](docs/PRD.md).

---

## 1. Nama dan deskripsi aplikasi

**Gethok Tular** (bahasa Jawa: kabar yang diteruskan dari mulut ke mulut) adalah platform siklus penuh bencana geologi berbasis API MAGMA. Gethok Tular meneruskan informasi resmi PVMBG ke warga sesuai lokasinya (termasuk lewat jaringan LoRa saat sinyal mati), lalu membantu BPBD dan perangkat desa mengatur evakuasi dan pemulihan. Gethok Tular tidak pernah membuat, mengubah, atau memprediksi status resmi.

## 2. Permasalahan yang ingin diselesaikan

- Informasi resmi MAGMA tidak sampai ke warga yang tepat pada waktu yang tepat.
- Saat bencana, BTS bisa mati sehingga notifikasi HP tidak sampai.
- Hoaks status gunung dan gempa susulan menyebar lebih cepat dari klarifikasi.
- Rute evakuasi biasa bisa melewati zona bahaya atau jalan putus.
- Kelompok rentan (lansia, ibu hamil, penyandang disabilitas) tertinggal saat evakuasi.
- Pengungsian tidak merata: satu penuh, yang lain kosong.
- Kebutuhan logistik pengungsian ditebak, dan pelajaran dari satu kejadian tidak masuk ke perencanaan berikutnya.
- Saat rekomendasi PVMBG memperluas zona, tidak ada yang tahu siapa saja yang sekarang harus pergi dan berapa yang sudah aman.

## 3. Fitur utama dan cara kerja aplikasi

| Fase | Fitur | Cara kerja singkat |
|---|---|---|
| Pra-bencana | Cek lokasi saya | Zona bahaya di titik warga dari `my-location` + layer peta resmi |
| | Layer peta resmi | KRB gunung api, zona rekomendasi, kerentanan gerakan tanah, KRB gempa & tsunami, prakiraan gerakan tanah bulanan |
| | Gladi Digital *(bonus)* | Simulasi evakuasi berbasis agen untuk menemukan titik macet |
| Saat status naik | Penerus kabar per kecamatan | Laporan MAGMA baru dicocokkan ke kecamatan terdampak, lalu dikirim sebagai push (ntfy) dengan teks verbatim |
| | Kentongan Mesh | Pesan diteruskan ke node LoRa di desa (Meshtastic); pengeras suara aktif setelah dikonfirmasi perangkat desa |
| | Cek Keaslian | Setiap pesan ditandatangani Ed25519 dan dicatat di log transparansi; warga bisa memeriksa pesan yang diteruskan |
| | Feed terbuka | RSS, GeoJSON, dan CAP 1.2 per kecamatan untuk BPBD dan aplikasi lain |
| Tanggap darurat | Rute evakuasi dinamis | Rute menghindari poligon zona rekomendasi resmi dan jalan putus |
| | Jemput prioritas | Urutan jemput kelompok rentan per kendaraan (OR-Tools VRP) |
| | Pengungsian | Check-in QR, okupansi waktu nyata, pengarahan ke pengungsian yang masih longgar |
| | **Absen Evakuasi** | Saat zona rekomendasi berubah, sistem menghitung dusun, KK, warga rentan, dan pengungsian yang kini di dalam zona, lalu memantau persen yang sudah aman per dusun |
| Pasca-bencana | Laporan Pelaksanaan Rekomendasi | Rekomendasi dijalankan berapa persen dan berapa lama, dengan linimasa dari kabar terbit sampai warga terakhir aman |
| | Pulih | Perkiraan kebutuhan logistik per pengungsian |

Arsitektur: [docs/PRD.md § 8](docs/PRD.md#8-arsitektur-sistem).

## 4. Pemanfaatan API MAGMA

- Status dan tingkat aktivitas gunung api, VAR, VEN, VONA, gempa & tsunami, gerakan tanah, laporan khusus, dashboard geohazard, wilayah administratif.
- `my-location` untuk zona bahaya di suatu titik.
- Layer WMS resmi (`pmbgi:*`) untuk peta, dan `GetFeatureInfo` pada `pmbgi:ga_rek` untuk poligon zona rekomendasi yang dipakai rute.
- Feed CAP untuk mendeteksi VONA/VEN baru.
- Hanya backend yang memanggil endpoint berkredensial; token dipakai ulang, semua respons di-cache, anggaran ≈ 3.260 panggilan/hari (65% dari batas).

Rincian: [docs/API_USAGE.md](docs/API_USAGE.md).

## 5. Teknologi yang digunakan

Python 3.12 + FastAPI, PostgreSQL + PostGIS, Valkey, Valhalla, OR-Tools, ntfy, Eclipse Mosquitto, Meshtastic (ESP32 + LoRa), React + Vite + MapLibre GL JS, Caddy, Docker Compose. Semua komponen open source; nama, versi, sumber, dan lisensi di [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md). Penggunaan asisten AI di [docs/AI_USAGE.md](docs/AI_USAGE.md). Hasil pemindaian kerentanan dependensi di [docs/SECURITY_SCAN.md](docs/SECURITY_SCAN.md).

## 6. Petunjuk instalasi dan penggunaan

> Akan dilengkapi saat skeleton selesai (Jumat 11 Des). Ringkasnya:

```bash
cp .env.example .env          # isi nilai; MAGMA_MODE=fixture untuk lokal
docker compose -f infra/docker-compose.yml -f infra/docker-compose.dev.yml up
# backend: http://localhost:8000/docs   frontend: http://localhost:5173
```

Akun demo dan langkah penggunaan per peran (warga, perangkat desa, operator BPBD, petugas posko) akan ditulis di bagian ini.

## 7. Tautan repository dan video

- Repository: https://github.com/ayamedayoo/gethok-tular
- Video demonstrasi: *(menyusul, Minggu 13 Des)*

---

## Kontribusi
Baca [CONTRIBUTING.md](CONTRIBUTING.md) sebelum commit pertama.

## Hak cipta
Hak ekonomi atas karya ini dialihkan kepada PVMBG – Badan Geologi – Kementerian ESDM sesuai Peraturan MAGMA API Hackathon 2026. Hak moral tetap pada pencipta. Komponen pihak ketiga tunduk pada lisensinya masing-masing.
