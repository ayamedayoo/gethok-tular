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

## Aturan yang dijaga di frontend

- Browser **tidak pernah** memanggil API MAGMA. Semua data lewat backend Gethok Tular (`VITE_API_BASE_URL`). Pengecualian: tile layer WMS resmi untuk render peta, sesuai izin panitia, dengan batas zoom 8–15.
- Setiap tampilan data bencana memakai `SourceBadge`.
- Saat mode simulasi aktif, `SimulationWatermark` tampil di seluruh layar.
- Tidak ada logo PVMBG, Badan Geologi, atau Kementerian ESDM.

Desain dan alasannya: [DESIGN.md](DESIGN.md). Kontrak API: PRD Bagian 11.


## Preview Peta Terang

Beranda, detail gunung, cek lokasi, rute dan langganan tersedia di mode contoh. Halaman petugas dapat dicoba dengan akun admin, bpbd.sleman, desa.glagaharjo atau posko.kepuharjo, dengan kata sandi bebas yang tidak kosong.

Urutan latihan:
1. Masuk sebagai admin, buka /ops/simulasi dan konfirmasi skenario Merapi 5 ke 7 km.
2. Di /ops/zona, setujui draf 7 km.
3. Di /ops/absen, lihat 420 KK/1.388 jiwa dan klik dusun untuk memeriksa keluarga yang belum aman.
4. Di /ops/posko, lakukan check-in kartu GT-2-081 ke Wukirsari. Progres Absen naik. Kiriman ulang dengan request_id yang sama tidak menggandakan okupansi.
5. Laporan Pelaksanaan dicetak dari Absen melalui dialog cetak browser. Daftar nama keluarga disembunyikan di versi cetak.
6. Hentikan latihan agar watermark dan data episode hilang.

Skenario mengirim satu kedatangan contoh tiap 45 detik setelah zona disetujui. Data contoh disimpan dalam localStorage dan dapat direset melalui banner. Antrean posko yang dibuat offline disimpan lokal, lalu dikirim manual setelah koneksi pulih. Kamera QR memerlukan izin dan localhost/HTTPS.

### Integrasi yang masih menunggu backend

Mode live menghubungi VITE_API_BASE_URL. Perubahan VITE_API_MODE tidak menyediakan endpoint yang belum diimplementasikan backend. Kontrak F27 mengikuti PRD v1.2. Respons detail gunung perlu official_zone_geometry. Endpoint zona, check-in, rute dan jemput perlu disepakati dengan pemilik backend.

Topik ntfy dapat dilihat dan QR dibuat dari data. Tombol membuka ntfy aktif bila backend memberikan ntfy_url. Mock tidak mengirim notifikasi eksternal. ACK kentongan dan rencana jemput adalah data contoh, belum hasil perangkat fisik maupun OR-Tools. Kondisi jalan putus menampilkan peringatan bila rute alternatif belum diverifikasi.

Nama Kinahrejo/Pangukrejo dalam skenario memakai titik referensi OSM Kanarejo/Pangunrejo. Lokasi pengungsian contoh memakai titik referensi desa, bukan lokasi fasilitas yang telah diverifikasi. Seluruh daftar keluarga, kapasitas dan zona 5/7 km merupakan contoh latihan. Lihat dokumentasi dependensi untuk sumber geometri.

Peta dasar dan citra memerlukan jaringan. Fixture geometri rute tersedia lokal, tetapi shell aplikasi belum mendukung pembukaan pertama tanpa koneksi.
