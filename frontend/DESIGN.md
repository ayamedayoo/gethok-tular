# Desain antarmuka Gethok Tular

Antarmuka memakai Navy 900 dan abu vulkanik. Susunan beranda dan absen mempertahankan arah Peta Terang: peta asli, ringkasan yang langsung terbaca, lalu rincian sesuai kebutuhan.

## Pengguna dan kebutuhan

| Pengguna | Kebutuhan desain |
|---|---|
| Warga pada HP dan sinyal terbatas | Satu jawaban utama, angka besar, ikon, satu aksi utama, teks sumber dapat dibuka utuh |
| BPBD dan perangkat desa | Peta, progres pelaksanaan, perbandingan zona dan daftar tindak lanjut |
| Petugas posko | Formulir kedatangan yang jelas, QR, okupansi, antrean offline |

## Warna dan tipografi

| Peran | Warna |
|---|---|
| Identitas, header, aksi utama, progres | Navy 900 #0B1A24 |
| Struktur di atas navy | #24343F |
| Teks pendukung di atas navy | #A3ADB7 |
| Pilihan aktif dan aksi kedua | #E3E8EC |
| Latar halaman | Abu vulkanik #F7F6F2 |
| Permukaan putih, latar isian, pemisah | #FFFFFF, #EFEDE7, #E2DFD6 |
| Teks utama / kedua | #171614 / #6B6761 |
| Gempa/tsunami | #0B7285, tint #DDF1F4 |
| Perubahan / zona kerja | #7B3FC4, tint #EFE7FA |
| Kentongan / kode keaslian | #7A4524, tint #F4E9DF |
| Simulasi | #B0103F |
| Data kedaluwarsa | #8A5A00, tint #FFF2D4 |

Level I–IV tetap #2E7D32, #F2C230, #EF7D1F dan #C62828, selalu dengan teks sumber. Warna tersebut juga menandai okupansi sesuai spesifikasi: bentuk kotak, ikon rumah dan persentase membedakannya dari level gunung. Warna hangat tidak menjadi dekorasi maupun tombol.

Figtree untuk teks, JetBrains Mono untuk kode, angka tabular untuk data. Font disajikan lokal. Token lama bernama nila menjadi alias navy agar komponen yang sudah ada tetap konsisten. Radius kartu 20–24 px, tombol 16–18 px. Aksi utama setinggi 56 px; kontrol interaktif sekurangnya 44 px. Tautan atribusi peta berada dalam baris legal.

## Susunan layar

- Beranda: peta asli, kartu level navy 90%, sorotan gunung, cek lokasi dan daftar yang dapat diperluas.
- Cek Lokasi: status navy, angka jarak, penggaris dari koordinat, aksi rute/langganan, kartu bahaya, lalu peta. Pemilih lokasi melipat setelah hasil tersedia.
- Bahaya: chip hanya dari istilah pada sumber, meter gerakan tanah hanya pada kelas tunggal yang eksplisit, dan skala MMI hanya jika laporan menyebut MMI. Data kosong tidak dianggap aman.
- Kabar: sorotan, status/radius yang tersedia dari sumber, kode keaslian, lalu baris laporan lain. Peta memakai koordinat yang tersedia.
- Langganan: pemilih wilayah dan kartu topik dengan QR asli. Tombol ntfy hanya tersedia jika alamat server diberikan backend.
- Rute: peta jalan, pilihan moda berikon, angka waktu/jarak, okupansi dan langkah perjalanan.
- Petugas: header navy, angka operasional, peta, progres, status node, kapasitas dan aksi dengan konfirmasi yang sudah ada.
- Laporan, verifikasi dan pencarian keluarga mempertahankan teks sumber serta batas privasi.

Teks sumber tidak ditulis ulang. Komponen VerbatimText menyimpan seluruh teks dan baris baru, dengan pemotongan visual dua baris serta tombol Selengkapnya. Versi cetak membuka teks utuh.

## Peta dan data

MapLibre menampilkan Esri World Imagery sebagai pilihan awal (tekstur medan dan relief dasar laut setara peta MAGMA), dengan Sentinel-2 EOxCloudless 2016 sebagai cadangan. Pilihan "Peta" memakai Peta Rupabumi Indonesia dari BIG; label dan jalan vektor disembunyikan di mode ini karena RBI sudah memuatnya, dan peta vektor OpenFreeMap menjadi cadangan bila server BIG tidak terjangkau. Geser peta dibatasi ke sekitar Indonesia. Di atas citra, garis jalan vektor dibuat 55% supaya tekstur tetap terbaca. Tahun citra dan atribusi selalu terlihat. Citra merupakan latar historis, bukan pengamatan bencana terkini.

Peta dapat dimaksimalkan dan dipulihkan, termasuk dengan Escape. Panel lapisan mengelola fokus keyboard; saat panel terbuka, Escape menutup panel dahulu sebelum memulihkan peta. Watermark simulasi tetap terlihat di atas peta.

Peta dan geometri tidak diganti radar atau ilustrasi. Zona resmi bergaris putus merah #E03131 agar terbaca di atas citra satelit (bukan warna level), zona kerja ungu dan berlabel, rute navy. WMS hanya pada zoom 8–15 tanpa prefetch. Penggaris jarak adalah visual hitungan Gethok Tular; tidak menyimpulkan zona baru dari kalimat sumber.

Skenario Merapi menyamakan laporan detail dan Kabar pada radius 7 km. Zona peta awal tetap 5 km dengan peringatan perbedaan; zona kerja 7 km tetap membutuhkan persetujuan.

## Interaksi dan aksesibilitas

Kartu pilihan terangkat 3–4 px saat hover dengan bayangan singkat 180 ms. Kartu informasi mendapat elevasi 3 px. Tombol memberi respons tekan; tidak ada pantulan atau animasi angka. Kontrol nonaktif tidak terangkat. Semua perpindahan tersebut dimatikan saat prefers-reduced-motion aktif.

Navigasi memulihkan posisi gulir saat berpindah halaman. Menu petugas yang aktif digulir ke area terlihat pada HP. Kontrol memiliki nama, fokus terlihat, pemilih lapisan dapat dipakai dengan keyboard, dan tabel logistik memiliki area gulir yang dapat difokuskan.

Review dilakukan pada 360 dan 1440 px: hierarki informasi, konsistensi warna, keterbacaan, target sentuh, hover, gerak minimal, data kosong/gagal/kedaluwarsa, fokus, peta, serta laporan cetak. Temuan seperti stylesheet preview lama, target kecil, hasil lokasi terlalu jauh di bawah, fokus panel, tabel logistik, judul keadaan gagal dan konsistensi radius latihan diperbaiki sebelum pemeriksaan akhir.

## Komponen kepatuhan

SourceBadge tetap menampilkan sumber, waktu yang tersedia, keterangan bukan kanal resmi dan kedaluwarsa. Bila waktu terbit tidak tersedia, waktu pengambilan diberi label tersendiri. SimulationWatermark berlaku di semua layar. Tidak ada logo instansi atau CCTV. Nama keluarga sintetis hanya berada di area petugas dan disembunyikan pada laporan cetak.
