# Integrasi antarmuka dan evakuasi

Navy 900 tetap menjadi sistem tampilan. Mode mock menyediakan skenario mandiri; mode live memakai
backend, PostGIS, Valhalla, ntfy, dan gateway yang dikonfigurasi tim. Angka antar-mode dapat berbeda:
jumlah pada backend dihitung dari geometri dan seed yang tersedia, bukan disalin dari rancangan layar.

## Alur yang diperiksa

1. Admin mengaktifkan latihan. Daftar/detail gunung dan kabar berpindah ke endpoint simulasi.
2. Petugas memeriksa pratinjau dampak, lalu menyetujui ID zona yang diberikan server.
3. Episode baru menyimpan geometri aktif dan hubungan dengan episode sebelumnya.
4. Check-in di luar zona atau laporan mandiri menaikkan progres dalam cakupan akun.
5. Pengungsian yang masuk zona ditandai; warga di sana perlu dicatat kepindahannya.
6. Laporan Markdown/cetak memuat rekomendasi dan angka agregat tanpa nama/kode keluarga.
7. Penghentian atau mulai ulang latihan tidak membawa catatan latihan ke operasi biasa/sesi berikutnya.

Jemput mempertahankan pengelompokan per rumah dan menampilkan warga yang belum mendapat kendaraan.
Kentongan memakai pratinjau dari server dan pilihan wilayah; keberhasilan gateway dibedakan dari ACK node.
Tanpa node terdaftar, tombol pengiriman dinonaktifkan. Cek Lokasi meneruskan titik bulat ke Rute.
Backend yang tidak memiliki Valhalla membalas kegagalan yang terlihat, tanpa rute pengganti palsu.

## Pemeriksaan berulang

Workflow CI menjalankan backend/PostGIS, uji gateway, pemindaian rahasia, serta lint/test/build/audit frontend.
Job integrasi membangun frontend dalam mode live, menjalankan backend fixture pada DB khusus
`gethok_ui_test`, dan menguji browser melalui proxy origin yang sama dengan CSP dari Caddyfile.
Hasil 28 tangkapan layar dan laporan agregat disimpan sebagai artefak CI.

Skrip `frontend/e2e/smoke.py` membutuhkan Playwright Python. `UI_BROWSER_PATH` opsional untuk browser
lokal; `UI_ARTIFACT_DIR` menentukan direktori bukti. `UI_API_PROXY` hanya mengaktifkan proxy pada
Vite preview untuk pemeriksaan gabungan. Tanpa variabel tersebut, preview biasa tetap berlaku.
Seluruh domain ESDM diblokir pada skrip browser dan server uji.

## Sebelum penggunaan lapangan

Pengujian sumber memakai fixture; tidak mengakses kredensial atau layanan MAGMA langsung.
Mesin rute dan MQTT dipalsukan pada uji unit. Pada uji browser, layanan tersebut tidak diaktifkan
sehingga kondisi tidak tersedia juga diperiksa. Radio fisik, jangkauan, fasilitas pengungsian,
serta jaringan jalan setempat tetap memerlukan verifikasi tim di lingkungan operasional.
