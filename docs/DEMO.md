# Naskah Demo

Panduan demonstrasi lengkap dari PRD Bagian 19, dengan wilayah demo Kec. Cangkringan (Sleman). Video singkat pengumpulan mengikuti alur warga dan petugas dalam mode contoh. [Video 71 detik](https://ayamedayoo.github.io/gethok-tular/demo/tutorial-gethok-tular.mp4)

## Persiapan

| | Server Gethok Tular (live) | Demo daring (mode contoh) |
|---|---|---|
| Alamat | URL HTTPS staging | https://ayamedayoo.github.io/gethok-tular/ |
| Akun | `juri_id` (semua fitur, kata sandi `SEED_JURI_PASSWORD`), `admin`, `bpbd.sleman`, `desa.glagaharjo`, `posko.kepuharjo`; kata sandi = `SEED_DEMO_PASSWORD` | akun sama, kata sandi apa saja yang tidak kosong |
| Push ke HP (adegan 1:20) | ntfy sungguhan, topik `gt-kec-3404170` | tidak ada; tampilkan QR dan contoh notifikasi saja |
| Kentongan (adegan 1:50) | gateway + node fisik, atau `gateway.py --fake` | ACK contoh |
| Rute | Valhalla dengan ekstrak OSM wilayah demo | rute contoh tersimpan dari geometri OSM |

Sebelum merekam:

1. Peramban bersih (jendela privat), zoom 100%, lebar 1440 px untuk layar petugas; HP 360–412 px untuk layar warga.
2. Mode contoh: buka `Pengaturan latihan` di bilah atas lalu atur ulang data contoh.
3. Mode simulasi **mati** sebelum adegan 0:30. Sebut data resmi pada server live atau data contoh saat memakai GitHub Pages.
4. Siapkan pesan palsu di catatan HP (adegan 2:20):
   `Masyarakat agar tidak melakukan kegiatan apa pun di daerah potensi bahaya dalam radius 2 km dari puncak Gunung Merapi. Sebarkan!`

## Adegan

| Waktu | Layar | Yang dilakukan | Yang harus terlihat |
|---|---|---|---|
| 0:00–0:30 | – | Narasi masalah: kabar resmi ada, tetapi tidak sampai ke warga; sinyal hilang; evakuasi tidak terpantau | – |
| 0:30–1:00 | `/` lalu `/lokasi` | Peta satelit status gunung; klik Merapi. Cek lokasi: pilih Cangkringan | Atribusi "Sumber: MAGMA Indonesia, PVMBG", level persis dari sumber, "bukan kanal peringatan resmi" |
| 1:00–1:20 | `/ops/simulasi` (admin) | Pilih skenario Merapi, aktifkan, konfirmasi | Watermark merah "SIMULASI — BUKAN DATA RESMI" di semua layar |
| 1:20–1:50 | HP warga | Notifikasi masuk di HP yang berlangganan Cangkringan; HP kecamatan lain diam | Format push F05, kode keaslian |
| 1:50–2:20 | `/ops/zona` → `/ops/absen` → `/ops/kentongan` | Setujui draf zona 7 km. Absen: dusun baru, KK, warga rentan, pengungsian yang harus dikosongkan. Umumkan ke kentongan → konfirmasi | Label zona kerja operator; node berbunyi walau WiFi HP dimatikan |
| 2:20–2:40 | `/cek` | Tempel pesan palsu → hasil "diubah" dengan kata yang diganti ditandai. Lalu kode asli → cocok | Selisih 7 → 2 km terlihat jelas |
| 2:40–3:20 | `/rute` → `/ops/jalan` → `/rute` | Rute dari Kalitengah Lor. Node melapor jalan putus (kode 3); BPBD setujui di Jalan putus; buka lagi `/rute` | Rute berpindah jalur; "Usulan rute. Ikuti arahan petugas di lapangan." |
| 3:20–3:50 | `/ops/jemput` → `/ops/posko` → `/ops/absen` | Susun rencana jemput 3 kendaraan. Check-in QR di posko. Progres dusun naik. Argomulyo penuh → saran ke pengungsian lain | Okupansi lega/padat/penuh dengan ikon rumah dan persen |
| 3:50–4:20 | `/ops/absen` → `/ops/gladi` | Unduh Laporan Pelaksanaan Rekomendasi (tanpa nama warga). Sekilas Gladi: waktu 90% warga tiba dan pengungsian yang perlu cadangan | Label "Angka ini dihitung Gethok Tular…" dan "HASIL SIMULASI — perencanaan, bukan prediksi" |
| 4:20–4:50 | `/ops/simulasi` | Penutup: semua open source, siklus pra–darurat–pasca tertutup. Matikan simulasi | Watermark hilang |

Cadangan bila waktu tersisa:

- `/ops/zona`: gambar zona manual di sepanjang Kali Gendol → draf dengan luas dan dusun tambahan → BPBD setujui.
- `/ops/kerusakan`: foto rumah → saran kategori draf → petugas memutuskan.
- `/belajar`: latihan rute dengan radius pura-pura, berlabel LATIHAN.
- `/dampak`: waktu dari kabar terbit sampai warga tahu, per kanal.
- `/ops/logistik`.

## Aturan video

- Watermark simulasi terlihat setiap kali data simulasi tampil.
- Tidak ada logo PVMBG, Badan Geologi, atau ESDM. Tidak menampilkan CCTV.
- Sebut "sumber MAGMA Indonesia, PVMBG" saat menampilkan data resmi.
- Data warga sintetis; jangan menampilkan data pribadi sungguhan.

## Checklist E2E

Diperiksa 13 Des 2026. Mode contoh diperiksa manual di peramban; mode live oleh `frontend/e2e/smoke.py` di CI (backend fixture, tanpa Valhalla dan radio).

| Langkah | Mode contoh | Live (CI) |
|---|---|---|
| Beranda, detail gunung, atribusi | ✅ | ✅ |
| Cek lokasi | ✅ | ✅ |
| Aktifkan simulasi, watermark | ✅ | ✅ |
| Setujui zona → episode absen baru | ✅ | ✅ |
| Gambar zona manual → draf → setujui | ✅ | |
| Check-in posko → progres naik | ✅ | ✅ |
| Tandai mengungsi mandiri → progres naik | | ✅ |
| Unduh laporan tanpa nama/kode KK | | ✅ |
| Susun rencana jemput | ✅ | ✅ |
| Kentongan: naskah dan pratinjau | ✅ | ✅ (tanpa node, tombol nonaktif) |
| Laporan node → setujui jalan putus → rute berubah | ✅ | butuh Valhalla |
| Cek keaslian: diubah, cocok | ✅ | |
| Langganan: topik, QR, feed | ✅ | ✅ |
| Gladi digital | ✅ | butuh graf OSM |
| Laporan kerusakan: unggah, verifikasi | ✅ | |
| Belajar siaga: kuis, tas siaga, latihan rute | ✅ | halaman terbuka |
| Ukuran keberhasilan | ✅ | halaman terbuka |
| Hentikan simulasi → data latihan tidak tersisa | | ✅ |
| Tanpa luapan horizontal di 360 dan 1440 px | ✅ | ✅ |
| Push ke HP via ntfy | | perlu server |
| Node fisik berbunyi | | perlu perangkat |
