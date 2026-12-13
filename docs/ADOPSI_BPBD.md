# Paket Adopsi untuk BPBD

Panduan memasang dan mengelola Gethok Tular untuk satu kabupaten atau kota. Semua komponen open source
(lihat [DEPENDENCIES.md](DEPENDENCIES.md)), sehingga BPBD atau PVMBG bisa memelihara sendiri tanpa biaya lisensi.

## 1. Kebutuhan server

Satu server cukup untuk satu kabupaten.

| Komponen | Minimum | Disarankan | Catatan |
|---|---|---|---|
| CPU | 2 vCPU | 4 vCPU | Rencana jemput (OR-Tools) dan Gladi Digital memakai CPU beberapa detik per permintaan |
| RAM | 4 GB | 8 GB | Valhalla untuk satu wilayah gunung ±1 GB; graf Gladi ±1 GB saat dibangun |
| Disk | 40 GB SSD | 80 GB SSD | Basis data, tile rute, foto laporan kerusakan, cache audio |
| Jaringan | IP publik, port 80/443/8883 | + domain `.go.id` | HTTPS otomatis lewat Caddy (Let's Encrypt) |

Sebelum memasukkan kredensial MAGMA, pastikan IP server tidak masuk daftar hitam (https://mxtoolbox.com/blacklists.aspx).
IP yang masuk daftar hitam ditolak server ESDM dengan halaman "Request Rejected".

## 2. Perkiraan biaya bulanan

Kisaran indikatif; cek penawaran terbaru penyedia setempat.

| Pos | Perkiraan | Keterangan |
|---|---|---|
| VPS 4 vCPU / 8 GB | Rp300.000–700.000 / bulan | Bisa memakai server Diskominfo daerah, biayanya nol |
| Domain | Rp0 (`.go.id` lewat Diskominfo) | Atau `sslip.io` gratis untuk uji coba |
| Notifikasi warga (ntfy) | Rp0 | Server ntfy ikut dipasang; aplikasi ntfy di HP gratis tanpa akun |
| Peta dasar (OpenFreeMap) | Rp0 | Bisa diganti tile server sendiri |
| Node Kentongan Mesh (sekali beli) | Per desa: 1 papan ESP32 LoRa + antena + pengeras suara | Lihat daftar bahan di `iot/` |
| Listrik dan pemeliharaan | Sesuai daerah | Pembaruan rutin ±1 jam per bulan |

## 3. Pembagian peran

| Akun | Dipegang oleh | Tugas |
|---|---|---|
| `admin` | Pusdalops BPBD (1–2 orang) | Kuota API, akun, Mode Simulasi, pemeliharaan server |
| `bpbd` | Operator Pusdalops | Menyetujui zona kerja dan jalan putus, memantau pengungsian, logistik, laporan evaluasi |
| `desa` | Perangkat desa / Destana | Data warga rentan, rencana jemput, mengumumkan ke kentongan, pengumuman suara |
| `posko` | Relawan pengungsian | Check-in dan check-out warga |
| `pengamat` | Relawan pemantau | Time-lapse CCTV (Mata Kedua) |
| Warga | Tanpa akun | Cek lokasi, kabar, rute, langganan ntfy, edukasi |

Gethok Tular tidak pernah membuat status gunung api. Status dan rekomendasi selalu dari PVMBG lewat MAGMA.

## 4. Memasang untuk wilayah lain

1. **Pasang server** sesuai [infra/README.md](../infra/README.md).
2. **Data wilayah sendiri.** Buat folder berisi tiga berkas dengan format yang sama seperti `backend/seed/`:
   - `regions_demo.json`: provinsi, kabupaten/kota, dan kecamatan (kode BPS, sama dengan API wilayah MAGMA) dengan
     titik referensi `ref: [lat, lng]` per kecamatan.
   - `shelters_demo.json`: tempat pengungsian (nama, kecamatan, koordinat, kapasitas, fasilitas).
   - `users_demo.json`: akun awal per peran. Ganti kata sandi setelah login pertama.

   Isi `SEED_DIR=/path/ke/folder` di `.env`, lalu jalankan `python -m app.seed --hazards`.
   `python ../scripts/sync_regions.py` mencocokkan nama dan ID kecamatan dengan API wilayah MAGMA.
3. **Peta jalan untuk rute dan Gladi.** Potong ekstrak OSM dengan kotak wilayah gunung:
   `python scripts/clip_osm.py java.osm.pbf infra/valhalla/<wilayah>.osm.pbf --bbox <barat>,<selatan>,<timur>,<utara>`,
   jalankan Valhalla, lalu isi `GLADI_OSM_PATH` dengan berkas yang sama.
4. **Data warga rentan** dimasukkan perangkat desa lewat halaman petugas. Data ini terenkripsi di basis data dan
   hanya bisa dilihat akun desa dan BPBD di wilayahnya.
5. **Latihan dulu.** Nyalakan Mode Simulasi (akun `admin`) untuk gladi bersama desa. Semua layar diberi watermark dan
   push hanya ke topik latihan.

## 5. Pelindungan data (UU 27/2022)

- Koordinat warga di fitur publik dibulatkan dan tidak disimpan.
- Nama kepala keluarga dan warga rentan dienkripsi (Fernet); akses dibatasi peran dan wilayah.
- Foto laporan kerusakan dibuang EXIF-nya (termasuk lokasi GPS kamera) dan hanya bisa dibuka petugas.
- Log transparansi hanya berisi kabar resmi dan tanda tangannya, tanpa data warga.

## 6. Pemeliharaan

| Rutin | Perintah / tindakan |
|---|---|
| Cadangan harian | `docker compose exec db pg_dump -U gethok gethok > cadangan-$(date +%F).sql` |
| Pembaruan | `git pull && docker compose up -d --build` (migrasi berjalan otomatis) |
| Pemantauan | `GET /api/public/health` (kesegaran data) dan `GET /api/public/impact` (jeda kabar sampai ke warga) |
| Kuota MAGMA | Halaman kuota akun `admin`; batas lokal 50 panggilan/menit dan 4.500/hari |
| Kunci | `secrets/` dan `.env` dicadangkan terpisah, tidak pernah masuk repo |

## 7. Daftar periksa sebelum dipakai warga

- [ ] HTTPS aktif dan `GET /api/public/health` berstatus `ok`.
- [ ] Login MAGMA tercatat sekali di log; token tersimpan terenkripsi.
- [ ] Data kecamatan dan pengungsian sudah dicek BPBD dan desa.
- [ ] Tiap desa sudah mencoba langganan ntfy, pengumuman suara, dan latihan rute.
- [ ] Node kentongan diuji: pesan sampai, konfirmasi petugas, dan ACK kembali ke dasbor.
- [ ] Gladi bersama dengan Mode Simulasi sudah dilakukan minimal sekali.
