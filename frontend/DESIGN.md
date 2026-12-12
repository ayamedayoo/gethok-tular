# Desain antarmuka Gethok Tular

Dokumen ini menjelaskan kenapa tampilan Gethok Tular seperti ini, supaya siapa pun yang melanjutkan (tim, BPBD, atau PVMBG) bisa menjaga konsistensinya.

## Siapa yang memakai, di mana

| Pengguna | Situasi | Akibatnya pada desain |
|---|---|---|
| Warga lereng gunung | HP Android kelas menengah ke bawah, di luar rumah, siang hari, sinyal lemah, sering dalam keadaan cemas | Tema terang dengan kontras tinggi, huruf besar, satu kolom, halaman ringan (peta dimuat terpisah) |
| Operator BPBD dan perangkat desa | Laptop di posko, jam kerja panjang, banyak tugas sekaligus | Tata letak padat tapi teratur, peta sebagai pusat, komponen yang familiar |
| Petugas posko | HP atau tablet, antrean pengungsi | Formulir besar dan sedikit langkah |

## Prinsip

1. **Data resmi tidak pernah diubah.** Level dan teks rekomendasi ditampilkan apa adanya, selalu dengan sumber dan waktu (`SourceBadge`).
2. **Warna level hanya untuk level.** Hijau, kuning, oranye, merah adalah bahasa MAGMA untuk Level I–IV. Warna itu tidak dipakai untuk dekorasi atau tombol.
3. **Satu hal yang berani: angka Romawi level.** Level ditampilkan sebagai blok warna dengan angka Romawi besar (I–IV), seperti papan rambu. Selain itu, tampilan dibuat tenang.
4. **Warna tidak pernah berdiri sendiri.** Setiap warna level selalu ditemani teks level dari sumber, supaya tetap terbaca oleh pengguna buta warna.
5. **Simulasi tidak bisa disangka data resmi.** Saat mode simulasi aktif, seluruh layar diberi watermark merah tua bergaris diagonal.

## Peta Terang

Beranda mengikuti arah D Peta Terang: peta interaktif di atas, ringkasan level di atas peta, lalu kartu Siaga & Awas dan aksi Cek lokasi. Detail memakai susunan peta dan panel yang sama. Satelit menjadi tampilan awal sesuai kebutuhan demo lapangan. Pilihan Peta/Satelit mempertahankan lokasi dan layer. Citra Sentinel-2 EOxCloudless 2016 merupakan latar historis berlisensi CC BY 4.0; NASA Blue Marble tersedia sebagai cadangan. Tahun citra dan atribusi selalu terlihat. Tombol maksimalkan/pulihkan dan Escape memudahkan pemeriksaan peta tanpa meninggalkan halaman. Penanda gunung berbentuk segitiga dan mengikuti warna level sumber.

Latar abu vulkanik, panel putih, teks basal, aksi nila, zona kerja ungu dan kentongan jati. Figtree untuk teks dan angka tabular, JetBrains Mono untuk kode. Keduanya disajikan dari aplikasi (OFL). Daftar progres memisahkan dusun yang baru masuk zona dan zona sebelumnya. Diagram cincin menampilkan persentase keluarga aman, ditemani angka KK yang belum tercatat aman. Rekomendasi sumber tersedia melalui panel buka/tutup, tetap utuh dan disertakan pada laporan cetak. Beranda memperlihatkan enam gunung terlebih dahulu dengan pencarian dan pilihan melihat semua. Kabar kebencanaan memakai ikon, filter jenis, kartu ringkas dan peta koordinat laporan bila tersedia.

## Komponen wajib

- `SourceBadge`: sumber "MAGMA Indonesia, PVMBG", waktu terbit/diperbarui, keterangan bukan kanal peringatan resmi, dan tanda kedaluwarsa.
- `SimulationWatermark`: watermark merah "SIMULASI — BUKAN DATA RESMI" di seluruh layar.
- `LevelBadge`: blok warna + angka Romawi + teks level verbatim.

## Yang sengaja dihindari

Latar krem dengan aksen oranye, label huruf kapital di atas judul, deretan kartu identik, teks gradien, efek kaca, emoji sebagai ikon, panah "→" di tombol, animasi masuk di setiap bagian, dan kalimat promosi. Ikon dari Lucide (ISC) dengan satu ketebalan garis.

## Gerak

Gerak dibatasi pada umpan balik pemuatan dan perubahan kamera peta yang singkat. Diagram progres tidak dianimasikan. Menghormati `prefers-reduced-motion`.
