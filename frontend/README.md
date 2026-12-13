# frontend

React + Vite + TypeScript + Tailwind CSS + MapLibre GL JS. Pemilik: **William**.

## Menjalankan

```bash
cd frontend
cp .env.example .env      # default VITE_API_MODE=mock, tidak butuh backend
npm install
npm run dev               # http://localhost:5173
```

| Perintah | Fungsi |
|---|---|
| `npm run dev` | Server pengembangan |
| `npm run build` | Cek tipe + build produksi ke `dist/` |
| `npm test` | Unit test (Vitest) |
| `npm run lint` | ESLint |

## Deploy di Vercel

Impor repo GitHub dengan **Root Directory** `frontend` dan preset **Vite**. File [vercel.json](vercel.json)
memuat aplikasi saat URL seperti `/cek` atau `/ops` dibuka langsung. Ikuti
[panduan Vercel dan VPS](../infra/README.md#deploy-frontend-vercel-dan-backend-vps) untuk mengatur domain,
variabel produksi, dan koneksi ke backend.

## Aturan yang dijaga di frontend

- Browser **tidak pernah** memanggil API MAGMA. Semua data lewat backend Gethok Tular (`VITE_API_BASE_URL`). Pengecualian: tile layer WMS resmi untuk render peta, sesuai izin panitia, dengan batas zoom 8–15.
- Setiap tampilan data bencana memakai `SourceBadge`.
- Saat mode simulasi aktif, `SimulationWatermark` tampil di seluruh layar.
- Tidak ada logo PVMBG, Badan Geologi, atau Kementerian ESDM.

Desain dan alasannya: [DESIGN.md](DESIGN.md). Kontrak API: PRD Bagian 11.


## Preview Navy 900

Beranda, detail gunung, cek lokasi, rute, langganan dan Kabar kebencanaan tersedia di mode contoh. Kabar memiliki filter gunung api, gempa/tsunami, dan gerakan tanah. Skenario operasional utama tetap evakuasi Merapi; contoh gempa dan gerakan tanah memperlihatkan alur informasi. Halaman petugas dapat dicoba dengan akun admin, bpbd.sleman, desa.glagaharjo atau posko.kepuharjo, dengan kata sandi bebas yang tidak kosong.

Urutan latihan:
1. Masuk sebagai admin, buka /ops/simulasi dan konfirmasi skenario Merapi 5 ke 7 km.
2. Di /ops/zona, setujui draf 7 km.
3. Di /ops/absen, lihat 420 KK/1.388 jiwa dan klik dusun untuk memeriksa keluarga yang belum aman.
4. Di /ops/posko, lakukan check-in kartu GT-2-081 ke Wukirsari. Progres Absen naik. Kiriman ulang dengan request_id yang sama tidak menggandakan okupansi.
5. Laporan Pelaksanaan dicetak dari Absen melalui dialog cetak browser. Daftar nama keluarga disembunyikan di versi cetak.
6. Hentikan latihan agar watermark dan data episode hilang.

Skenario mengirim satu kedatangan contoh tiap 45 detik setelah zona disetujui. Data contoh disimpan dalam localStorage dan dapat direset melalui banner. Antrean posko yang dibuat offline disimpan lokal, lalu dikirim manual setelah koneksi pulih. Kamera QR memerlukan izin dan localhost/HTTPS.

### Integrasi backend evakuasi

Mode live menghubungi VITE_API_BASE_URL. Zona memakai ID dari server dan menyediakan pratinjau dampak.
Absen, check-in, laporan Markdown, hasil jemput per rumah, serta kebutuhan logistik mengikuti kontrak backend evakuasi.
Titik dari Cek Lokasi diteruskan ke Rute; mode live meminta titik awal terlebih dahulu dan tidak memakai asal contoh.
Daftar dan detail latihan memakai endpoint /api/public/sim/* dengan cache terpisah.

Topik ntfy dapat dilihat dan QR dibuat dari data. Tombol membuka ntfy aktif bila backend memberikan ntfy_url.
Mock tidak mengirim notifikasi eksternal. Pada mode mock, ACK dan rencana jemput tetap data contoh;
mode live menampilkan hasil server, termasuk estimasi perjalanan, warga yang belum mendapat kendaraan,
kegagalan gateway, dan ACK yang tersedia. Pesan serta wilayah tujuan kentongan dipratinjau sebelum konfirmasi.
Tanpa node terdaftar, pengiriman dinonaktifkan. Valhalla yang tidak tersedia menghasilkan pesan kesalahan,
tanpa menggambar rute pengganti yang dianggap terverifikasi. Perangkat fisik tetap memerlukan uji lapangan.

Nama Kinahrejo/Pangukrejo dalam skenario memakai titik referensi OSM Kanarejo/Pangunrejo. Lokasi pengungsian contoh memakai titik referensi desa, bukan lokasi fasilitas yang telah diverifikasi. Seluruh daftar keluarga, kapasitas dan zona 5/7 km merupakan contoh latihan. Lihat dokumentasi dependensi untuk sumber geometri.

### Peta dan akses tanpa koneksi

Peta memakai MapLibre, peta vektor OpenFreeMap, dan citra Sentinel-2 EOxCloudless 2016. Pilihan Peta/Satelit mempertahankan posisi dan lapisan. Tombol maksimalkan memperluas peta; tombol pulihkan atau Escape mengembalikan ukurannya. Atribusi tiap sumber ditampilkan pada peta. Lapisan MAGMA tersedia melalui backend pada mode live dan dinonaktifkan dalam mode contoh serta simulasi.

Build produksi menyimpan kerangka aplikasi, font, dan modul halaman melalui service worker setelah kunjungan pertama berhasil. Halaman yang belum dikunjungi dapat dibuka tanpa koneksi setelah pemasangan cache selesai. Data API, respons petugas, tile peta, dan domain eksternal tidak disimpan oleh service worker. Peta dasar dan citra tetap memerlukan jaringan; data server pada mode live dapat gagal saat offline. Antrean check-in terpisah dari cache ini.

### Penyesuaian kontrak API

Klien live menyesuaikan nama field backend yang sudah tersedia: status gunung, laporan VAR/VEN/VONA, profil login, hasil verifikasi, dashboard dan status simulasi. Teks sumber dipertahankan; level yang kosong ditandai “Status belum tersedia”, tanpa perkiraan. Pembaruan SSE backend memicu penyegaran data terkait. Pengecekan integrasi jaringan memakai respons uji; pengujian menyeluruh dengan backend dan perangkat fisik masih diperlukan.

### Pengecekan frontend — 13 Desember 2026

- 100 pengujian unit mencakup normalisasi respons backend, QR, arah VONA, check-in manual, dan logistik. Jalankan `npm test`, `npm run build`, dan `npm run lint` dari folder frontend.
- Audit npm: 0 kerentanan; pemindaian direktori frontend dengan gitleaks: tidak ada temuan.
- Alur latihan: aktivasi, persetujuan zona, 260/420 KK aman, check-in menjadi 261, mengungsi mandiri menjadi 262, cetak tanpa nama keluarga, penghentian simulasi.
- Peta: satelit sebagai pilihan awal, tile berhasil dimuat, maksimalkan dan Escape, pencarian/filter Kabar, serta tidak ada luapan horizontal pada lebar 360 dan 768 piksel.
- Build produksi: pembukaan halaman /rute dan /kabar tanpa koneksi berhasil setelah cache aset statis selesai; tidak ada data API dalam cache.
- Desain: Navy 900 + abu vulkanik, kartu hover 3–4 px, respons tekan, reduced motion, penggaris jarak, meter sumber, sorotan Kabar, dan kartu topik QR.
- Audit axe-core 4.14.1: 20 halaman × dua lebar layar, tidak ada temuan otomatis WCAG A/AA setelah perbaikan. Audit otomatis melengkapi pemeriksaan manual.
- Review UI/UX: ukuran target sentuh, hierarki, konsistensi, navigasi keyboard dan cetak diperiksa. Area tabel logistik dapat difokuskan; panel peta menahan fokus pada HP dan menutup sebelum peta dipulihkan.
- Keadaan kosong, gagal, kedaluwarsa, lokasi ditolak, status belum tersedia serta hasil verifikasi diperiksa dengan respons uji pada klien live.
- Skrip browser memblokir seluruh domain ESDM. Pengujian tidak memanggil API maupun WMS ESDM.

### Kelengkapan alur frontend

- **Posko (F08):** pilih kode/QR atau tanpa kode. Kedatangan manual memakai nama, jumlah anggota, komposisi, dan persetujuan pencarian; menambah okupansi tanpa mengklaim KK terdaftar sudah aman. Kamera dan gambar QR dibaca lokal. Antrean offline mempertahankan `request_id` dan menolak sesi latihan berbeda.
- **Cek keaslian (F15):** pindai kamera atau gambar QR berisi kode/tautan `/cek?code=…`; kode diperiksa melalui backend. URL dalam QR tidak dibuka. Teks pesan tetap bisa ditempel.
- **VONA (F18):** arah dari `vch_other` atau pernyataan eksplisit dalam laporan tampil di peta dan kartu kompas. Teks sumber dan waktu terbit tetap ada. Arah ambigu tidak diganti dengan perkiraan; panah tidak menunjukkan luas atau jangkauan terdampak.
- **Logistik (F20):** filter pengungsian dan 1–30 hari, seluruh item dari backend, komposisi penghuni, dasar hitung, syarat VONA, dan CSV. Frontend live tidak menghitung ulang rasio; kebutuhan sekali pemberian tetap mengikuti hasil server.
- **Dashboard (F10):** lapisan pengungsian, kendaraan, jalan putus, dan laporan mesh terbuka dapat dinyalakan/dimatikan. Penanda dapat difokuskan dan membuka rincian. Posisi kendaraan yang belum tersedia tetap kosong; posisi terdaftar tidak disebut GPS waktu nyata. Akun posko tidak memanggil endpoint khusus desa/BPBD.

Uji browser mode contoh: `python frontend/e2e/frontend_complete.py` dari root repo, dengan `UI_BASE_URL` menuju server mode mock. Uji integrasi backend fixture: `frontend/e2e/smoke.py` di CI, termasuk check-in manual, logistik tujuh hari, CSV, dan dekode gambar QR.
