# Pemanfaatan API MAGMA

Ringkasan untuk juri. Detail teknis: PRD Bagian 9 dan Lampiran A. Kode: `backend/app/magma/`.

## Prinsip
- **Satu pintu.** Hanya `backend/app/magma/client.py` yang memanggil MAGMA. Path di luar whitelist
  (`whitelist.py`, PRD Lampiran A) ditolak. Peta mode live mengakses GetMap/GetLegendGraphic melalui backend
  Gethok Tular. GitHub Pages memakai peta dasar dan geometri contoh tanpa permintaan API MAGMA.
- **Token.** Disimpan terenkripsi (Fernet) di DB dan dipakai ulang. Login hanya bila token belum ada; respons 401/403
  memicu login ulang hanya bila login terakhir ≥ 60 menit lalu, selain itu sistem `degraded`. Kunci `SET NX` di Valkey
  mencegah dua proses login bersamaan (diuji: 20 penolakan dalam 10 menit = 1 login).
- **Kuota.** Batas lokal 50/menit, penghitung harian per endpoint (reset 07.00 WIB = 00.00 UTC), di atas 4.500/hari
  hanya endpoint prioritas tinggi yang dipanggil, dan pada 5.000/hari seluruh panggilan ditahan hingga reset.
  `429` menunda panggilan sesuai `Retry-After`. Pemakaian terlihat di `GET /api/ops/quota`.
- **Cache.** Setiap respons disimpan di tabel `magma_cache` dengan `fetched_at`, `source_updated_at`, dan hash SHA-256
  payload. Bila MAGMA gagal, data JSON terakhir ditandai `stale`. Tile WMS cadangan diberi penanda
  kedaluwarsa dan waktu pengambilan tile tertua pada peta dan panel lapisan. Citra zona rekomendasi diberi
  TTL 1 jam; lapisan lain 24 jam.
- **Privasi.** `my-location` dipanggil dengan koordinat dibulatkan 3 desimal (±100 m), cache 24 jam per titik bulat.
  Koordinat mentah tidak disimpan dan disamarkan di log.
- **Pengembangan.** `MAGMA_MODE=fixture` membaca contoh respons dari dokumentasi resmi (`backend/fixtures/magma`),
  sehingga anggota tim tidak memerlukan kredensial. Mengganti ke `live` tidak mengubah kode pemanggil.

## Endpoint dan pemakaiannya

| Endpoint MAGMA | Interval / cache | Dipakai untuk |
|---|---|---|
| `volcano/list` | 24 jam | Koordinat, zona waktu, nama gunung |
| `volcano/list/status-date` | 5 menit | Level verbatim (`Level III (Siaga)`) dan tanggal laporan terakhir |
| `volcano/var` | 10 menit | Deteksi laporan baru → kabar ke kecamatan; rekomendasi verbatim |
| `volcano/ven/latest`, `volcano/vona/latest` | 2 menit | Kejadian letusan, VONA (arah abu, masker di kebutuhan logistik) |
| `earthquake-tsunami/latest` | 2 menit | Kabar gempa ke kab/kota yang disebut, zona tsunami bila berpotensi |
| `ground-movement/latest` | 5 menit | Kabar gerakan tanah ke kab/kota lokasi kejadian |
| `press-release` | 30 menit | Laporan khusus |
| `geohazard-dashboard/rektek`, `statistics` | 30 menit | Dashboard operator |
| `area/provinces`, `/cities`, `/districts` | 7 hari | Pilih kecamatan untuk langganan |
| `public/geohazard/my-location` | 24 jam per titik | Cek lokasi warga; zona di titik referensi kecamatan (maks 1 per kecamatan) |
| `public/geohazard/map-layer/wms` | GetFeatureInfo 24 jam | Poligon `pmbgi:ga_rek` per gunung untuk rute (modul evac) |
| `volcano/visual/{id}/detail` | 10 menit, maks 3 kamera | Mata Kedua (fitur bonus, mati bawaan) |

Perkiraan anggaran: ± 3.260 panggilan/hari (65% dari 5.000), puncak < 10 panggilan/menit.

## Cara data ditampilkan
- Semua respons berisi `attribution` (`source: MAGMA Indonesia, PVMBG`, `fetched_at`, `source_updated_at`, `stale`,
  keterangan bukan kanal resmi).
- Teks rekomendasi disalin byte-per-byte (diuji otomatis). Push hanya memotong di batas kalimat dan selalu menautkan
  halaman detail berisi teks lengkap.
- Status tidak pernah diprediksi atau ditafsir ulang. CAP keluaran kita memakai `urgency/severity/certainty = Unknown`
  dan `sender` = domain Gethok Tular, bukan PVMBG.
- Data simulasi terpisah total (tabel, endpoint `/api/public/sim/*`, topik `gt-sim-*`) dan selalu `simulated: true`.
