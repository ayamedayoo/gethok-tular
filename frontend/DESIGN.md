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

## Warna

| Nama token | Hex | Dipakai untuk |
|---|---|---|
| `abu` | `#F3F4F1` | Latar halaman (abu vulkanik muda) |
| `kertas` | `#FFFFFF` | Permukaan panel |
| `basal` | `#1F2328` | Teks utama |
| `batu` | `#5B6058` | Teks sekunder (kontras 5,9 : 1 di atas `abu`) |
| `garis` | `#D7DAD3` | Garis pemisah dan border |
| `nila` | `#2B3E7A` | Aksi utama, pilihan aktif, tautan. Dari warna nila batik; sengaja jauh dari warna level |
| `level-1` … `level-4` | `#2E7D32`, `#F2C230`, `#EF7D1F`, `#C62828` | Hanya untuk Level I–IV |
| `sim` | `#B0103F` | Watermark dan banner simulasi |
| `basi` | `#8A5A00` | Peringatan data kedaluwarsa |

## Huruf

**Plus Jakarta Sans** (Tokotype, lisensi OFL), di-*self-host* lewat `@fontsource`, tanpa layanan font pihak ketiga. Satu keluarga huruf untuk seluruh antarmuka. Angka memakai *tabular numerals* (`tabular`) supaya jam dan jumlah sejajar. Tidak memakai huruf kapital semua untuk label, kecuali watermark simulasi yang memang harus berteriak.

## Komponen wajib

- `SourceBadge`: sumber "MAGMA Indonesia, PVMBG", waktu terbit/diperbarui, keterangan bukan kanal peringatan resmi, dan tanda kedaluwarsa.
- `SimulationWatermark`: watermark merah "SIMULASI — BUKAN DATA RESMI" di seluruh layar.
- `LevelBadge`: blok warna + angka Romawi + teks level verbatim.

## Yang sengaja dihindari

Latar krem dengan aksen oranye, label huruf kapital di atas judul, deretan kartu identik, teks gradien, efek kaca, emoji sebagai ikon, panah "→" di tombol, animasi masuk di setiap bagian, dan kalimat promosi. Ikon dari Lucide (ISC) dengan satu ketebalan garis.

## Gerak

Hanya untuk perubahan keadaan: panel terbuka, progres naik, dusun baru masuk zona. Durasi 150–250 ms. Menghormati `prefers-reduced-motion`.
