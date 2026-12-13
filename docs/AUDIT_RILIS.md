# Audit kesiapan rilis dan rubrik MAGMA API Hackathon

Audit 13 Desember 2026. Basis kode: `main` pada `1521052` (PR #80). Pemeriksaan awal memakai `90e1e76`, lalu perubahan akun juri #79/#80 ikut diperiksa. Situs yang diuji: `https://gethok-tular.vercel.app/`.

## Kesimpulan

Implementasi mencakup siklus informasi, evakuasi, dan pemulihan. Situs publik yang diperiksa masih **mode contoh**. Backend live, perangkat radio, dan pengukuran penerimaan notifikasi HP belum dibuktikan oleh audit ini. Skor juri tidak dapat ditetapkan dari jumlah fitur atau hasil tes otomatis.

## Bukti pengujian

- CI `main` pada `90e1e76`: 102 tes frontend, 273 tes backend dan satu tes dilewati, 8 tes gateway; lint/build, audit dependensi, pemindaian riwayat secret, dan integrasi lulus. Run: https://github.com/ayamedayoo/gethok-tular/actions/runs/49130258816.
- Browser pada situs Vercel: check-in tanpa kode, logistik tujuh hari/CSV, pembacaan gambar QR, arah VONA, filter kendaraan dan popup berhasil. Lima halaman diperiksa pada 360 dan 1440 px: tidak ada luapan horizontal atau error JavaScript; audit otomatis WCAG A/AA yang dijalankan tidak menemukan pelanggaran pada sepuluh pemeriksaan itu.
- Pengujian tidak mengakses API/infrastruktur ESDM. Seluruh domain ESDM diblokir pada browser; uji backend memakai fixture, transport tiruan, dan database pengujian tersendiri.
- Bukti browser lokal ada di `tmp/audit-vercel/browser/` pada workspace pemeriksaan, bukan aset aplikasi dan tidak memuat data warga sungguhan.

## Aturan teknis

| Persyaratan | Bukti / status |
|---|---|
| API dari backend; kredensial tidak di frontend | Klien backend terpusat, whitelist endpoint, proksi WMS pada mode live. CI Gitleaks riwayat bersih pada run di atas. |
| Login maksimal sekali/jam | Token terenkripsi dan digunakan ulang. Audit menemukan skenario gagal-login + cache reset yang perlu diperkuat; perbaikannya menyimpan waktu percobaan ke DB sebelum panggilan login. |
| Cache dan polling minimal tiga detik | Cache DB/Valkey; polling data MAGMA paling cepat dua menit. Sumber kedaluwarsa ditandai. |
| Atribusi, waktu, dan bukan kanal resmi | SourceBadge, waktu laporan, status verbatim, pemisahan simulasi, serta label data contoh tersedia. Status real-time pada URL publik masih perlu dibuktikan setelah backend aktif. |
| HTTPS, autentikasi, validasi input/upload | Situs Vercel HTTPS. RBAC, validasi server dan unggahan, serta pembatasan akses diuji CI. Cookie produksi dan proxy perlu diuji lagi di hosting sebenarnya. |
| Lisensi/dependensi | Daftar dependensi, kredit foto, citra EOxCloudless 2016 CC BY 4.0, dan lisensi frontend hasil build tersedia. Jalur self-host Caddy disediakan sebagai alternatif hosting Vercel. Verifikasi kelengkapan atribusi tetap bagian handoff. |
| Dokumentasi dan video | README tujuh poin, PRD, panduan adopsi dan video contoh tersedia. Kelengkapan berkas submission, dokumen pengalihan hak dan akses juri/repo perlu dikonfirmasi tim. |

Dokumentasi asisten AI tetap menunggu proses dan konfirmasi pemilik proyek; audit ini tidak mengubah `docs/AI_USAGE.md`.

## Temuan dan tindak lanjut

1. **Batas login setelah cache hilang.** Reproduksi memakai fungsi login sintetis: dua percobaan dalam 60 detik setelah percobaan pertama gagal dan Valkey diganti kosong. Waktu percobaan harus disimpan secara persisten sebelum memanggil login; uji batas 3.599/3.600 detik dan penyimpanan DB ditambahkan.
2. **Angka dampak pengiriman.** Status `gagal` sebelumnya ikut dihitung sebagai jeda kirim, sedangkan ACK node terpisah ikut menjadi pengiriman baru. Perbaikan mengecualikan gagal/ACK dari jeda, menghitung kegagalan tersendiri, dan memasangkan ACK ke siaran wilayah tujuan yang sesuai. ACK ulang tidak menambah jumlah pesan terkonfirmasi. Label frontend diperjelas menjadi pengiriman, bukan penerimaan HP.
3. **Cookie lintas situs.** Backend memakai `SameSite=Strict`. Menghubungkan `*.vercel.app` langsung ke API pada domain berbeda membuat refresh sesi gagal. Reproduksi dua origin HTTPS sintetis mengonfirmasi perilaku ini. Jalur yang disiapkan: proxy `/api` di Vercel; konfigurasi contoh belum diaktifkan karena origin backend belum ada.
4. **Arsitektur server gratis.** Tag Docker `postgis/postgis:16-3.4` yang dipakai Compose hanya menyediakan `amd64` saat metadata registry diperiksa. Oracle A1 gratis memakai ARM, sehingga Compose belum dapat dinyatakan siap pada mesin tersebut tanpa penyesuaian image dan pengujian. Detail pilihan gratis ada di [DEPLOY_BACKEND_GRATIS.md](DEPLOY_BACKEND_GRATIS.md).
5. **Versi aplikasi tayang.** Situs belum menyatakan commit build. Metadata `/version.json` disiapkan untuk rilis berikutnya, dengan SHA dari Vercel/GitHub dan mode API. Pengujian fitur tidak membuktikan seluruh berkas situs identik dengan SHA repository; verifikasi sesudah redeploy menggunakan metadata tersebut.

## Penilaian berdasarkan rubrik resmi

Bobot berikut disalin dari Bagian 7 guidebook, bukan nilai yang diprediksi.

| Rubrik | Bobot | Kekuatan implementasi | Bukti tambahan yang paling bernilai |
|---|---:|---|---|
| Relevansi dan dampak ketangguhan | 25% | Lokasi, warga rentan, pengungsian, Absen Evakuasi dan pemulihan saling terhubung | Gladi terukur dengan penerima HP/relawan; catat durasi, hasil check-in dan batas data sintetis. |
| Inovasi dan kreativitas | 20% | Absen pelaksanaan rekomendasi serta kanal alternatif saat koneksi warga hilang | Demonstrasikan satu alur tertutup dari kabar sampai laporan pelaksanaan, termasuk satu kegagalan kanal. |
| Pemanfaatan dan integrasi API MAGMA | 20% | Banyak jenis data, cache, token, quota, atribusi dan proksi WMS | Backend live di HTTPS; tunjukkan sumber/waktu yang cocok dengan data resmi dan dashboard quota tanpa membuka secret. |
| Fungsionalitas dan kualitas teknis | 20% | Unit, PostGIS, gateway, keamanan dependensi, dan integrasi browser terotomasi | Jalankan alur pada URL publik, uji refresh login/restart, rute Valhalla/jalan putus dan notifikasi HP. Radio fisik dinilai sesuai bukti yang benar-benar ada. |
| Keberlanjutan dan pengembangan | 15% | Panduan adopsi BPBD, Docker Compose, seed wilayah, konfigurasi logistik dan komponen terbuka | Handoff pemasangan yang dapat diulang, kebutuhan server terukur, backup/pemulihan, serta peran pemelihara. |

Menambah fitur bonus sebelum bukti inti tersebut tersedia belum tentu meningkatkan hasil penilaian. Prioritas rilis: koreksi temuan, deployment backend, uji publik, lalu rekam bukti penggunaan dan lengkapi submission.
