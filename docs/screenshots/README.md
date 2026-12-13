# Screenshot bukti atribusi

Diambil 13 Des 2026 dari demo mode contoh (`VITE_API_MODE=mock`) dengan Chromium headless, halaman penuh, lebar 1440 dan 360 px. Selama pengambilan, semua permintaan ke domain ESDM diblokir, jadi angka di gambar berasal dari data contoh, bukan dari MAGMA. Layar petugas diambil dengan akun `admin`. Gambar berakhiran `-simulasi` diambil setelah mode simulasi diaktifkan dari `/ops/simulasi`.

Tiap layar diperiksa otomatis dari teks halaman:

- **Sumber**: tertulis "Sumber: MAGMA Indonesia, PVMBG" di dekat data, atau "Sumber MAGMA Indonesia, PVMBG" di kaki halaman warga dan "Sumber kabar bencana: MAGMA Indonesia, PVMBG" di kaki halaman petugas.
- **Waktu**: waktu ambil atau waktu terbit tampil. Tanda – berarti layar itu tidak menampilkan data MAGMA. Ada tiga jenisnya:
  - layar data warga sintetis, seperti absen, posko, dan logistik;
  - layar formulir yang masih kosong;
  - layar simulasi, yang memakai label "Skenario simulasi Gethok Tular, bukan data MAGMA".
- **Disclaimer**: tertulis "bukan kanal peringatan resmi PVMBG".
- **Luapan**: halaman tidak lebih lebar dari layar.

| Layar | Sumber | Waktu | Disclaimer | Luapan |
|---|---|---|---|---|
| [beranda-1440](beranda-1440.jpg) | ✓ | ✓ | ✓ | tidak |
| [beranda-360](beranda-360.jpg) | ✓ | ✓ | ✓ | tidak |
| [gunung-MER-1440](gunung-MER-1440.jpg) | ✓ | ✓ | ✓ | tidak |
| [gunung-MER-360](gunung-MER-360.jpg) | ✓ | ✓ | ✓ | tidak |
| [kabar-1440](kabar-1440.jpg) | ✓ | ✓ | ✓ | tidak |
| [kabar-360](kabar-360.jpg) | ✓ | ✓ | ✓ | tidak |
| [lokasi-1440](lokasi-1440.jpg) | ✓ | – | ✓ | tidak |
| [lokasi-360](lokasi-360.jpg) | ✓ | – | ✓ | tidak |
| [rute-1440](rute-1440.jpg) | ✓ | ✓ | ✓ | tidak |
| [rute-360](rute-360.jpg) | ✓ | ✓ | ✓ | tidak |
| [langganan-1440](langganan-1440.jpg) | ✓ | – | ✓ | tidak |
| [langganan-360](langganan-360.jpg) | ✓ | – | ✓ | tidak |
| [cek-1440](cek-1440.jpg) | ✓ | – | ✓ | tidak |
| [cek-360](cek-360.jpg) | ✓ | – | ✓ | tidak |
| [keluarga-1440](keluarga-1440.jpg) | ✓ | – | ✓ | tidak |
| [keluarga-360](keluarga-360.jpg) | ✓ | – | ✓ | tidak |
| [belajar-1440](belajar-1440.jpg) | ✓ | – | ✓ | tidak |
| [belajar-360](belajar-360.jpg) | ✓ | – | ✓ | tidak |
| [dampak-1440](dampak-1440.jpg) | ✓ | ✓ | ✓ | tidak |
| [dampak-360](dampak-360.jpg) | ✓ | ✓ | ✓ | tidak |
| [ops-1440](ops-1440.jpg) | ✓ | ✓ | ✓ | tidak |
| [ops-absen-1440](ops-absen-1440.jpg) | ✓ | – | ✓ | tidak |
| [ops-zona-1440](ops-zona-1440.jpg) | ✓ | ✓ | ✓ | tidak |
| [ops-jalan-1440](ops-jalan-1440.jpg) | ✓ | – | ✓ | tidak |
| [ops-posko-1440](ops-posko-1440.jpg) | ✓ | – | ✓ | tidak |
| [ops-kentongan-1440](ops-kentongan-1440.jpg) | ✓ | ✓ | ✓ | tidak |
| [ops-jemput-1440](ops-jemput-1440.jpg) | ✓ | – | ✓ | tidak |
| [ops-logistik-1440](ops-logistik-1440.jpg) | ✓ | – | ✓ | tidak |
| [ops-kerusakan-1440](ops-kerusakan-1440.jpg) | ✓ | – | ✓ | tidak |
| [ops-gladi-1440](ops-gladi-1440.jpg) | ✓ | – | ✓ | tidak |
| [ops-simulasi-1440](ops-simulasi-1440.jpg) | ✓ | – | ✓ | tidak |
| [ops-360](ops-360.jpg) | ✓ | ✓ | ✓ | tidak |
| [ops-absen-360](ops-absen-360.jpg) | ✓ | – | ✓ | tidak |
| [ops-kentongan-360](ops-kentongan-360.jpg) | ✓ | ✓ | ✓ | tidak |
| [beranda-1440-simulasi](beranda-1440-simulasi.jpg) | ✓ | – | ✓ | tidak |
| [kabar-1440-simulasi](kabar-1440-simulasi.jpg) | ✓ | – | ✓ | tidak |
| [rute-1440-simulasi](rute-1440-simulasi.jpg) | ✓ | – | ✓ | tidak |
| [ops-1440-simulasi](ops-1440-simulasi.jpg) | ✓ | – | ✓ | tidak |
| [ops-absen-1440-simulasi](ops-absen-1440-simulasi.jpg) | ✓ | – | ✓ | tidak |
| [ops-zona-1440-simulasi](ops-zona-1440-simulasi.jpg) | ✓ | – | ✓ | tidak |
| [ops-kentongan-1440-simulasi](ops-kentongan-1440-simulasi.jpg) | ✓ | – | ✓ | tidak |
| [beranda-360-simulasi](beranda-360-simulasi.jpg) | ✓ | – | ✓ | tidak |
| [ops-absen-360-simulasi](ops-absen-360-simulasi.jpg) | ✓ | – | ✓ | tidak |

Watermark "SIMULASI — BUKAN DATA RESMI" dan bingkai merah tampil di semua gambar `-simulasi`. Simulasi dimatikan lagi setelah pengambilan, sehingga build final dimulai tanpa simulasi.

## Membuat ulang

1. `cd frontend && npm run dev` (mode contoh adalah bawaan).
2. Jalankan Playwright untuk setiap rute di tabel pada lebar yang sama. Blokir `esdm.go.id` lewat `context.route`, lalu tunggu 6–7,5 detik di halaman berpeta sampai tile termuat.
3. Simpan sebagai JPEG kualitas 68.
