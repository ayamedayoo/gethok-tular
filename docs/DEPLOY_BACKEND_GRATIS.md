# Backend gratis dan koneksi Vercel

Frontend saat audit tersedia di `https://gethok-tular.vercel.app/` dalam mode contoh. Backend memerlukan proses Python yang terus berjalan, PostgreSQL/PostGIS, Valkey, dan ntfy; Valhalla serta broker MQTT ditambahkan untuk rute dan radio. Panduan dasar tetap ada di [infra/README.md](../infra/README.md).

## Pilihan hosting yang diverifikasi 13 Desember 2026

| Pilihan | Batas yang relevan | Kesesuaian dengan konfigurasi sekarang |
|---|---|---|
| Oracle Always Free A1 | Dokumentasi menyebut total 2 OCPU / 12 GB RAM untuk tenancy Always Free; ketersediaan bergantung kapasitas region, instance idle dapat direklamasi | Kandidat untuk seluruh layanan, tetapi ARM. Tag `postgis/postgis:16-3.4` saat audit hanya menyediakan `amd64`; perlu image/build ARM yang diuji sebelum menjalankan Compose. Panduan repo saat ini memakai Linux x86-64. |
| Render Free | Web service tidur setelah 15 menit tanpa trafik; filesystem sementara; PostgreSQL gratis kedaluwarsa setelah 30 hari | Cocok untuk percobaan API yang dibatasi; belum merupakan pengganti langsung seluruh Compose, penyimpanan foto, scheduler, Valhalla, dan MQTT. Jangan mengklaim semua fitur tersedia tanpa mengujinya. |
| Railway Free | Batas per layanan 0,5 GB RAM, 1 vCPU, volume 0,5 GB; kredit/pemakaian mengikuti halaman plan | Dapat dievaluasi untuk demo kecil; belum terukur cukup untuk semua layanan. Trial dan paket gratis bukan jaminan aplikasi lengkap terus aktif. |
| Server kampus/tim x86-64 | Bergantung akses yang sudah dimiliki tim | Jalur paling dekat dengan Compose saat ini; biaya tambahan nol jika kampus/tim memberikan akses. Tetap perlu HTTPS, penyimpanan persisten, dan port yang sesuai. |

Sumber: [Oracle](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm), [Render](https://render.com/docs/free), [Railway](https://docs.railway.com/pricing/plans), [arsitektur image PostGIS](https://hub.docker.com/v2/repositories/postgis/postgis/tags/16-3.4). Kapasitas/rincian paket bisa berubah. Belum ada VM yang dibuat atau tag image ARM yang divalidasi dalam audit ini.

## Memakai alamat Vercel tanpa membeli domain

Cookie refresh backend menggunakan `Secure`, `HttpOnly`, `SameSite=Strict`, dan path `/api/auth`. Jika frontend `*.vercel.app` memanggil API pada domain lain secara langsung, cookie tidak dikirim saat refresh. CORS saja tidak menyelesaikan masalah ini. Reproduksi browser pada dua situs HTTPS simulasi mengonfirmasi cookie tidak terkirim lintas situs dan terkirim pada origin yang sama.

Gunakan proxy `/api` pada origin frontend:

1. Pasang backend di alamat HTTPS yang benar-benar aktif, dengan database/Valkey dan kunci server terpasang. Mulai memakai `MAGMA_MODE=fixture` dan data sintetis.
2. Salin [contoh konfigurasi proxy](../frontend/vercel.backend.example.json) ke `frontend/vercel.json`; ganti **seluruh origin** `https://backend.example.invalid` dengan alamat backend. Domain `.invalid` sengaja tidak dapat dipakai. Rule `/api/:path*` harus berada sebelum rule SPA.
3. Set variabel Vercel Production: `VITE_API_MODE=live` dan `VITE_API_BASE_URL` kosong. Browser memakai `/api` pada alamat Vercel; Vercel meneruskan permintaan ke backend. Jangan memasukkan kredensial MAGMA ke variabel frontend.
4. Pada backend, set `FRONTEND_ORIGIN` dan `APP_BASE_URL` ke `https://gethok-tular.vercel.app`, tanpa slash akhir. Gunakan kata sandi akun dan secret server sendiri.
5. Redeploy frontend. Buka `/version.json` untuk memeriksa commit dan `api_mode`. Buka `/api/public/health`: hasil harus JSON backend, bukan HTML halaman SPA. Backend fixture harus mengaku `magma_mode: fixture`.
6. Masuk sebagai petugas, muat ulang `/ops`, lakukan check-in sintetis, dan periksa progres. Periksa juga gambar QR, CSV, peta, serta SSE/penyegaran berkala pada URL publik. Validasi reverse proxy Vercel sesungguhnya tetap diperlukan setelah backend tersedia.
7. Setelah rangkaian fixture lolos, pemegang kredensial tim mengisi MAGMA pada server dan mengaktifkan mode live sekali sesuai panduan. Verifikasi atribusi, waktu sumber, cache, serta batas login. Jangan menguji langsung infrastruktur ESDM dengan skrip audit.

Konfigurasi contoh tidak aktif otomatis: `frontend/vercel.json` bawaan tetap untuk demo mandiri. [Dokumentasi external rewrites Vercel](https://vercel.com/docs/routing/rewrites).

## Bukti yang perlu dikumpulkan setelah deploy

- Health JSON menyebut mode dan status yang benar; hanya status HTTP 200 belum membuktikan data MAGMA segar.
- Login bertahan setelah refresh dan logout mengakhiri sesi.
- Data status/teks rekomendasi cocok dengan sumber; cache lama diberi label.
- Valhalla memakai ekstrak OSM wilayah demo; jalan yang disetujui putus mengubah rute.
- Notifikasi ntfy sampai ke HP tim; radio dan SMS/WA hanya dinyatakan berfungsi setelah diuji pada perangkat/akun yang benar.
- Restart layanan mempertahankan catatan/secret yang diperlukan; backup DB tersedia dan pemulihannya diperiksa.

Audit unit dan integrasi fixture tidak menggantikan bukti tersebut.
