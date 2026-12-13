# Gethok Tular

> **Gethok Tular bukan kanal peringatan resmi PVMBG.** Status resmi pada mode live diteruskan dari **MAGMA Indonesia, PVMBG**. GitHub Pages memakai data contoh untuk latihan.

Dibuat untuk **MAGMA API Hackathon 2026** oleh William, Samuel (ketua), dan Faris.

**Tautan deployment**

- [Frontend Vercel](https://gethok-tular.vercel.app/)
- [Backend Railway](https://backend-production-c56cfe5a.up.railway.app/docs)

**Coba langsung:** [demo HTTPS dengan data contoh](https://ayamedayoo.github.io/gethok-tular/). Untuk mencoba halaman petugas di demo lokal browser, pilih profil `admin`, `bpbd.sleman`, `desa.glagaharjo`, atau `posko.kepuharjo` dan isi sembarang teks pada kolom kata sandi. Backend memakai autentikasi akun sendiri.

Dokumentasi ini disusun mengikuti poin wajib Peraturan Bagian 6.3. Detail teknis lengkap ada di [docs/PRD.md](docs/PRD.md). Dokumentasi bergaya karya tulis (latar belakang, model, cara kerja seluruh fitur, efektivitas, kepatuhan) ada di [docs/DOKUMENTASI.md](docs/DOKUMENTASI.md) dan versi PDF-nya di [docs/DOKUMENTASI.pdf](docs/DOKUMENTASI.pdf).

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
| Semua fase | **Panduan & tur interaktif** | Kunjungan pertama membuka tur 1 menit yang menyorot bagian layar satu per satu (warga dan petugas, sesuai peran). Beranda memuat 6 langkah cara memakai dan video demo 71 detik dengan teks Indonesia; petugas mendapat kartu alur kerja bernomor dari persiapan sampai pemulihan |
| Pra-bencana | Cek lokasi saya | Zona bahaya di titik warga dari `my-location` + layer peta resmi |
| | Layer peta resmi | KRB gunung api, zona rekomendasi, kerentanan gerakan tanah, KRB gempa & tsunami, prakiraan gerakan tanah bulanan |
| | Gladi Digital *(bonus)* | Simulasi evakuasi berbasis agen untuk menemukan titik macet, dikalibrasi dari waktu reaksi warga saat check-in |
| | Edukasi warga | Arti tiap level status, daftar tas siaga, kuis singkat, dan **latihan rute pribadi** keluar dari zona fiktif di sekitar gunung pilihan |
| Saat status naik | Penerus kabar per kecamatan | Laporan MAGMA baru dicocokkan ke kecamatan terdampak, lalu dikirim sebagai push (ntfy) dengan teks verbatim |
| | Kentongan Mesh | Pesan diteruskan ke node LoRa di desa (Meshtastic); pengeras suara aktif setelah dikonfirmasi perangkat desa |
| | Pengumuman suara | Naskah pengumuman dibacakan mesin suara open source (eSpeak NG) menjadi WAV untuk pengeras suara masjid atau HT; teks rekomendasi tidak diubah |
| | **SMS & WhatsApp** | Warga tanpa internet cukup SMS `DAFTAR CANGKRINGAN` atau `DAFTAR GUNUNG MERAPI` ke HP gerbang desa (SMS Gateway for Android). Kabar sampai ke HP biasa; WhatsApp Business API opsional. Perangkat desa bisa mendaftarkan lansia. Nomor disimpan terenkripsi. Lihat [docs/KANAL_SMS_WA.md](docs/KANAL_SMS_WA.md) |
| | **Papan videotron desa** | Halaman layar penuh `/papan/<kecamatan>` untuk TV/videotron desa: kabar terakhir, level gunung dari MAGMA, pengungsian, teks berjalan; diperbarui otomatis |
| | **Kentongan Suara Digital** | Setelah pengumuman suara, pengeras suara memutar sinyal nada ±10 detik (16-FSK). HP warga di halaman `/dengar` menangkapnya lewat mikrofon tanpa internet dan menampilkan kode cek |
| | Wisatawan & pendaki | Topik per gunung (`/wisata/MER`) dengan QR untuk basecamp, loket, dan jip wisata; SMS `DAFTAR GUNUNG` untuk yang tanpa internet |
| | Aksesibilitas | Pola getar berbeda untuk kabar penting/rutin, kedip layar untuk warga tuli, kabar dibacakan untuk warga netra, kontras tinggi dan huruf besar (`/akses`) |
| | Cek Keaslian | Setiap pesan ditandatangani Ed25519 dan dicatat di log transparansi; warga bisa memeriksa pesan yang diteruskan |
| | **Estimasi ilmiah** *(label ESTIMASI, bukan informasi resmi)* | Sebaran hujan abu per kecamatan dari VONA + angin Open-Meteo; pantauan lahar per sungai dari prakiraan hujan dan ambang literatur Merapi; guncangan MMI per kecamatan dari laporan gempa (IPE Allen dkk. 2012); pembaca gambar helicorder (CV + STA/LTA); jaringan Bayes bahaya berantai dengan level resmi sebagai bukti saja |
| | Feed terbuka | RSS, GeoJSON, dan CAP 1.2 per kecamatan untuk BPBD dan aplikasi lain |
| Tanggap darurat | Rute evakuasi dinamis | Rute menghindari poligon zona rekomendasi resmi dan jalan putus |
| | Jemput prioritas | Urutan jemput kelompok rentan per kendaraan (OR-Tools VRP) |
| | Pengungsian | Check-in QR, okupansi waktu nyata, pengarahan ke pengungsian yang masih longgar |
| | **Absen Evakuasi** | Saat zona rekomendasi berubah, sistem menghitung dusun, KK, warga rentan, dan pengungsian yang kini di dalam zona, lalu memantau persen yang sudah aman per dusun |
| Pasca-bencana | Laporan Pelaksanaan Rekomendasi | Rekomendasi dijalankan berapa persen dan berapa lama, dengan linimasa dari kabar terbit sampai warga terakhir aman |
| | Pulih | Perkiraan kebutuhan logistik per pengungsian |
| | Perubahan permukaan dari radar | Deteksi perubahan Sentinel-1 (log-ratio, filter Lee) per kecamatan: radar menembus abu dan awan |
| | Laporan kerusakan | Foto rumah (EXIF dibuang) dengan saran kategori OpenCLIP opsional, wajib diverifikasi petugas |

Arsitektur: [docs/PRD.md § 8](docs/PRD.md#8-arsitektur-sistem).

## 4. Pemanfaatan API MAGMA

- Status dan tingkat aktivitas gunung api, VAR, VEN, VONA, gempa & tsunami, gerakan tanah, laporan khusus, dashboard geohazard, wilayah administratif.
- `my-location` untuk zona bahaya di suatu titik.
- Layer WMS resmi (`pmbgi:*`) untuk peta, dan `GetFeatureInfo` pada `pmbgi:ga_rek` untuk poligon zona rekomendasi yang dipakai rute.
- Feed CAP untuk mendeteksi VONA/VEN baru.
- Backend menangani permintaan API MAGMA, termasuk lapisan WMS pada mode live. Token dipakai ulang, respons di-cache, dan anggaran polling diperkirakan 3.260 panggilan/hari dari batas 5.000.

Rincian: [docs/API_USAGE.md](docs/API_USAGE.md).

### Ukuran keberhasilan

Siapa pun bisa memeriksa kinerja sistem di `GET /api/public/impact` (agregat, tanpa data pribadi, jendela 30 hari):

| Ukuran | Arti |
|---|---|
| `detect_lag` | Laporan terbit di MAGMA sampai terdeteksi backend (median, p90, maks) |
| `end_to_end` | Laporan terbit di MAGMA sampai pesan pertama terkirim ke warga lewat ntfy atau kentongan |
| `send_lag_by_channel` | Jeda kirim per kanal: ntfy, kentongan (mesh), SSE, feed |
| `kentongan_ack` | Bagian pesan kentongan yang dikonfirmasi node desa, beserta jedanya |
| `magma_endpoints` | Endpoint MAGMA yang terdaftar dan yang benar-benar dipanggil, dari pencatat kuota |

Batas atas `detect_lag` ditentukan interval polling: 2 menit untuk VEN, VONA, dan gempa; 5–10 menit untuk status dan VAR.

## 5. Teknologi yang digunakan

Python 3.12 + FastAPI, PostgreSQL + PostGIS, Valkey, Valhalla, OR-Tools, ntfy, Eclipse Mosquitto, Meshtastic (ESP32 + LoRa), React + Vite + MapLibre GL JS, Caddy, Docker Compose. Daftar nama, versi, sumber, dan lisensi mencakup layanan opsional beserta alternatifnya. [Dependensi](docs/DEPENDENCIES.md) · [Penggunaan AI](docs/AI_USAGE.md) · [Hasil pemindaian keamanan](docs/SECURITY_SCAN.md)

## 6. Petunjuk instalasi dan penggunaan

### Menjalankan lokal (tanpa kredensial MAGMA)
Prasyarat: Docker Engine/Podman, Python 3.12, Node.js 22.

```bash
git clone https://github.com/ayamedayoo/gethok-tular && cd gethok-tular
docker compose -f infra/docker-compose.dev.yml up -d db valkey ntfy
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp ../.env.example .env                                # MAGMA_MODE=fixture
python ../scripts/gen_keys.py secrets/                 # isi JWT_SECRET, FERNET_KEY, SEED_DEMO_PASSWORD di .env
python -m alembic upgrade head
python -m app.seed --hazards
python -m uvicorn app.main:app --reload                # API: http://localhost:8000/docs
```
Di Windows PowerShell, aktifkan lingkungan dengan `.\.venv\Scripts\Activate.ps1`. Jalankan frontend mode contoh atau
hubungkan ke backend lokal dengan `VITE_API_MODE=live` dan `VITE_API_BASE_URL=http://localhost:8000`. [Panduan frontend](frontend/README.md)

Untuk deploy HTTPS, ikuti [panduan frontend Vercel dan backend VPS](infra/README.md#deploy-frontend-vercel-dan-backend-vps)
atau [panduan satu origin lewat Caddy](infra/README.md#deploy-staging-satu-origin-lewat-caddy).
[Paket adopsi untuk BPBD](docs/ADOPSI_BPBD.md).

### Akun demo
Kata sandi akun backend demo mengikuti `SEED_DEMO_PASSWORD` di `backend/.env`. Akun `juri_id` untuk dewan juri memakai `SEED_JURI_PASSWORD` (bila kosong, ikut `SEED_DEMO_PASSWORD`).

| Akun | Peran | Bisa apa |
|---|---|---|
| `juri_id` | admin | Akun dewan juri: semua fitur dan semua wilayah |
| `admin` | admin | Kuota API, Mode Simulasi, semua fitur |
| `bpbd.sleman`, `bpbd.magelang` | bpbd | Dashboard, setujui zona & jalan putus, pengungsian, logistik, laporan evaluasi |
| `desa.cangkringan` | desa | Warga rentan & jemput, umumkan ke kentongan, naskah pengumuman |
| `posko.pakem` | posko | Check-in / check-out pengungsian |
| `pengamat` | pengamat | Time-lapse CCTV (Mata Kedua) |

### Penggunaan singkat
1. **Warga** (tanpa akun): buka beranda → *Cek lokasi saya* → lihat zona bahaya dan kabar resmi terbaru → *Langganan
   kabar kecamatan ini* (aplikasi ntfy versi F-Droid, tanpa akun). Pesan yang diterima bisa dicek di halaman **/cek**.
2. **Perangkat desa**: terima kabar → *Naskah pengumuman* untuk dibacakan → *Umumkan ke kentongan* (konfirmasi dulu).
3. **Operator BPBD**: dashboard ringkas, setujui zona kerja, pantau okupansi pengungsian, ekspor kebutuhan logistik
   (CSV) dan laporan evaluasi (Markdown).
4. **Latihan**: admin menyalakan *Mode Simulasi* (skenario fiktif Merapi Level IV). Semua layar diberi watermark
   "SIMULASI — BUKAN DATA RESMI" dan push hanya ke topik latihan.

### Feed terbuka per kecamatan
`/api/public/feeds/{id_kecamatan}.rss`, `.geojson`, `.cap.xml` (CAP 1.2, lolos validasi skema OASIS).
Log transparansi bisa diverifikasi siapa pun: `python scripts/verify_log.py https://<server>`.

## 7. Tautan repository dan video

- Repository: https://github.com/ayamedayoo/gethok-tular
- Demo daring (mode contoh, tanpa backend): https://ayamedayoo.github.io/gethok-tular/
- [Video demonstrasi](https://ayamedayoo.github.io/gethok-tular/demo/tutorial-gethok-tular.mp4) · 71 detik, data contoh; juga diputar dari tombol **Tonton video demo** di beranda demo publik. [Teks video](frontend/public/demo/tutorial-gethok-tular.vtt)
- [Video demonstrasi lengkap](https://ayamedayoo.github.io/gethok-tular/demo/demo-gethok-tular-5menit.mp4) · 5 menit 29 detik, data contoh, tanpa narasi: web HP dan komputer dari sisi warga dan petugas, SMS dan WhatsApp, kentongan LoRa mesh, pengeras suara masjid, dan videotron desa. [Sumber video](docs/video-demo/README.md)

---

## Kontribusi
Baca [CONTRIBUTING.md](CONTRIBUTING.md) sebelum commit pertama.

## Hak cipta
Pengalihan hak ekonomi kepada PVMBG, Badan Geologi, Kementerian ESDM mengikuti Peraturan MAGMA API Hackathon 2026 dan dituangkan dalam dokumen yang ditandatangani seluruh anggota tim. Hak moral tetap pada pencipta. Komponen pihak ketiga tunduk pada lisensinya masing-masing.
