# PRD — Gethok Tular

**Platform siklus penuh bencana geologi berbasis API MAGMA: dari gladi, peringatan, evakuasi, sampai pemulihan.**

| | |
|---|---|
| Kompetisi | MAGMA API Hackathon 2026 (PVMBG) |
| Tim | William · Samuel (Ketua) · Faris |
| Versi dokumen | 1.2 — 12 Desember 2026 (tambah F27 Absen Evakuasi) |
| Masa pengembangan | Jumat 11 – Minggu 13 Desember 2026 |
| **Batas internal submit** | **Minggu 13 Desember 2026, 21.00 WIB** (batas resmi: sebelum 14 Desember) |
| Status | Disetujui untuk eksekusi |

> Dokumen ini adalah sumber kebenaran tunggal tim. Kalau ada keputusan baru, ubah dokumen ini lewat PR, jangan cuma di chat.

---

## Daftar isi

1. [Ringkasan](#1-ringkasan)
2. [Masalah](#2-masalah)
3. [Tujuan, non-tujuan, dan metrik keberhasilan](#3-tujuan-non-tujuan-dan-metrik-keberhasilan)
4. [Pengguna dan persona](#4-pengguna-dan-persona)
5. [Batasan dari aturan lomba (wajib dibaca semua)](#5-batasan-dari-aturan-lomba-wajib-dibaca-semua)
6. [Lingkup fitur dan prioritas](#6-lingkup-fitur-dan-prioritas)
7. [Spesifikasi fitur detail](#7-spesifikasi-fitur-detail)
8. [Arsitektur sistem](#8-arsitektur-sistem)
9. [Integrasi API MAGMA dan anggaran kuota](#9-integrasi-api-magma-dan-anggaran-kuota)
10. [Model data](#10-model-data)
11. [Kontrak API internal](#11-kontrak-api-internal)
12. [Kontrak MQTT dan mesh](#12-kontrak-mqtt-dan-mesh)
13. [Keamanan dan privasi](#13-keamanan-dan-privasi)
14. [Tumpukan teknologi dan lisensi](#14-tumpukan-teknologi-dan-lisensi)
15. [Pembagian kerja 3 orang](#15-pembagian-kerja-3-orang)
16. [Jadwal eksekusi per jam](#16-jadwal-eksekusi-per-jam)
17. [Alur kerja Git](#17-alur-kerja-git)
18. [Pengujian dan Definition of Done](#18-pengujian-dan-definition-of-done)
19. [Skenario demo dan video](#19-skenario-demo-dan-video)
20. [Checklist submission](#20-checklist-submission)
21. [Risiko dan mitigasi](#21-risiko-dan-mitigasi)
22. [Pertanyaan terbuka untuk panitia](#22-pertanyaan-terbuka-untuk-panitia)
23. [Lampiran](#23-lampiran)

---

## 1. Ringkasan

Informasi MAGMA (status gunung api, laporan aktivitas, VONA, gempa, gerakan tanah) sudah resmi dan lengkap, tetapi **berhenti di layar**. Warga di lereng gunung tidak membuka situs MAGMA tiap 6 jam, desa sering kehilangan sinyal saat bencana, dan evakuasi masih diatur dengan kertas dan HT.

**Gethok Tular** (bahasa Jawa: kabar yang diteruskan dari mulut ke mulut) menyambungkan informasi resmi MAGMA ke empat fase siklus bencana:

```
 PRA-BENCANA             SAAT STATUS NAIK         TANGGAP DARURAT          PASCA-BENCANA
 (preventif/mitigasi) →  (peringatan)          →  (represif/evakuasi)   →  (kuratif/pemulihan)
   Gladi Digital           Penerus Kabar +          Evakuasi Cerdas +        Pulih +
                           Kentongan Mesh +         Absen Evakuasi           Laporan Pelaksanaan
                           Cek Keaslian                                      Rekomendasi
        ▲                                                                       │
        └────────────── data kejadian nyata mengkalibrasi gladi berikutnya ─────┘
```

**Prinsip yang tidak boleh dilanggar:** Gethok Tular **tidak pernah membuat, mengubah, atau memprediksi status resmi**. Gethok Tular hanya *menampilkan apa adanya*, *meneruskan ke orang yang tepat*, dan *membantu merencanakan* berdasarkan zona resmi. Setiap keputusan (sirene, rute, jemput) tetap di tangan manusia (operator BPBD atau perangkat desa).

**Pembeda utama (v1.2):** kebanyakan aplikasi berhenti di menyampaikan kabar (satu arah). Gethok Tular juga **mengabsen pelaksanaannya** (F27 Absen Evakuasi): saat rekomendasi PVMBG memperluas zona, sistem langsung tahu dusun, KK, warga rentan, dan pengungsian mana yang sekarang di dalam zona, lalu memantau berapa persen yang sudah aman sampai keluar Laporan Pelaksanaan Rekomendasi. Ini menjawab pertanyaan yang belum terjawab hari ini: *rekomendasi PVMBG sampai dan dijalankan atau tidak?*

**Kalimat jualan untuk juri:**
> "Satu panggilan API MAGMA, ribuan warga tahu, bahkan saat sinyal mati. Lalu sistem yang sama menuntun evakuasi, menjemput yang rentan lebih dulu, dan mengabsen sampai semua warga di zona tercatat aman."

---

## 2. Masalah

| # | Masalah di lapangan | Bukti / konteks | Fase |
|---|---|---|---|
| M1 | Informasi resmi tidak sampai ke warga yang tepat pada waktu yang tepat | Warga harus aktif membuka MAGMA; laporan VAR terbit tiap 6–24 jam | Peringatan |
| M2 | Saat bencana, BTS bisa mati sehingga notifikasi HP tidak sampai | Desa lereng gunung sering blank spot | Peringatan |
| M3 | Hoaks status gunung dan gempa susulan menyebar lebih cepat dari klarifikasi | PVMBG rutin meluruskan hoaks | Peringatan |
| M4 | Rute evakuasi biasa bisa melewati zona bahaya atau jalan putus | Jalur berubah karena lahar, longsor | Darurat |
| M5 | Lansia, ibu hamil, penyandang disabilitas tertinggal | Tidak ada daftar jemput yang terurut | Darurat |
| M6 | Satu pengungsian penuh, yang lain kosong | Tidak ada data okupansi waktu nyata | Darurat |
| M7 | Keluarga terpisah tidak tahu anggotanya aman di mana | Pencarian manual dari pos ke pos | Darurat |
| M8 | Desa tidak tahu titik macet evakuasi sebelum kejadian | Gladi fisik mahal dan jarang | Pra-bencana |
| M9 | Kebutuhan logistik pengungsian ditebak, bukan dihitung | Data pengungsi tidak terstruktur | Pasca |
| M10 | Pelajaran dari satu kejadian tidak masuk ke perencanaan berikutnya | Tidak ada data linimasa evakuasi | Siklus |
| M11 | Saat rekomendasi PVMBG memperluas zona, tidak ada yang tahu siapa saja yang sekarang harus pergi dan berapa yang sudah aman; pelaksanaan rekomendasi tidak terukur | Lewotobi Laki-laki Nov 2024: radius 7 km lalu ditambah sektoral 8 km dalam 4 hari, 13.240 jiwa terdampak. Marapi Des 2023: rekomendasi radius 3 km sudah ada tetapi tidak tercantum di SOP pendakian (temuan Ombudsman). **Jangan** membingkai sebagai kesalahan status PVMBG | Darurat |

---

## 3. Tujuan, non-tujuan, dan metrik keberhasilan

### 3.1 Tujuan
- **T1.** Meneruskan informasi resmi MAGMA ke warga berdasarkan lokasi (kecamatan atau titik) tanpa mengubah isi.
- **T2.** Pesan tetap sampai lewat jaringan LoRa mesh saat internet di desa mati.
- **T3.** Setiap pesan bisa diverifikasi keasliannya oleh siapa pun.
- **T4.** Membantu operator mengatur evakuasi: rute yang menghindari zona bahaya, urutan jemput kelompok rentan, dan pemerataan pengungsian.
- **T5.** Memberi gambaran kebutuhan pemulihan dari data check-in.
- **T6.** Lolos 100% kepatuhan aturan teknis dan keamanan lomba.
- **T7.** Membuat pelaksanaan rekomendasi PVMBG terukur: saat zona berubah, langsung tahu siapa yang harus pergi dan berapa persen yang sudah aman per dusun.

### 3.2 Non-tujuan (tegas tidak dikerjakan)
- ❌ Memprediksi erupsi, gempa, atau perubahan status gunung.
- ❌ Menyalakan sirene otomatis tanpa konfirmasi manusia.
- ❌ Menampilkan diri sebagai kanal resmi PVMBG atau memakai logo PVMBG/Badan Geologi/ESDM.
- ❌ Memakai data pribadi warga asli selama lomba (semua data warga **sintetis**).
- ❌ Aplikasi mobile native. Kita buat **web PWA** (bisa dipasang di HP) supaya satu basis kode.
- ❌ Merekonstruksi poligon dengan menembak `my-location` secara massal, menarik tile WMS secara massal, atau memakai layer di luar daftar resmi (Bagian 9.4).

### 3.3 Metrik keberhasilan (diukur saat demo)

| Metrik | Target |
|---|---|
| Waktu dari laporan MAGMA terdeteksi sampai notifikasi tiba di HP | ≤ 60 detik setelah polling berikutnya |
| Waktu pesan sampai ke node mesh setelah operator menekan "umumkan" | ≤ 30 detik |
| Pemakaian kuota API MAGMA per hari | ≤ 3.500 dari 5.000 (≤ 70%) |
| Rute dihitung ulang setelah jalan ditandai putus | ≤ 5 detik |
| Rencana jemput untuk 20 warga rentan dan 3 kendaraan | ≤ 10 detik |
| Daftar dusun/KK/warga rentan terdampak muncul setelah zona disetujui | ≤ 5 detik |
| Progres dusun di dashboard naik setelah check-in | ≤ 5 detik |
| Layar yang menampilkan data bencana tanpa atribusi | 0 |
| Secret/token di riwayat Git | 0 (dicek gitleaks) |
| Temuan kerentanan kritis di `pip-audit` / `npm audit` | 0 |

---

## 4. Pengguna dan persona

| Persona | Siapa | Kebutuhan utama | Akses |
|---|---|---|---|
| **Warga** | Penduduk di zona rawan | Tahu kabar resmi untuk lokasinya, rute ke pengungsian, cek hoaks | Publik, tanpa akun |
| **Perangkat desa** | Kades, kadus, operator desa | Umumkan lewat kentongan mesh, kelola daftar rentan, lapor kondisi | Login, peran `desa` |
| **Operator BPBD** | Petugas BPBD kabupaten | Dashboard wilayah, jemput prioritas, okupansi pengungsian, tandai jalan putus | Login, peran `bpbd` |
| **Petugas pengungsian** | Relawan di posko | Check-in pengungsi cepat | Login, peran `posko` |
| **Admin** | Tim Gethok Tular | Kelola akun, node, konfigurasi | Login, peran `admin` |
| **Pengamat PVMBG** (stretch) | Pengamat gunung api | Time-lapse CCTV + penanda perubahan visual | Login, peran `pengamat` |

---

## 5. Batasan dari aturan lomba (wajib dibaca semua)

Sumber: Peraturan & Ketentuan, Ketentuan Teknis & Keamanan, pengumuman panitia di grup, dan NDA. Pelanggaran bisa berarti **diskualifikasi**.

### 5.1 Kredensial dan akses API
| ID | Aturan | Implementasi wajib |
|---|---|---|
| R1 | 1 pasang App ID + Secret Key per tim, tidak boleh dibagikan | **Hanya backend pusat** yang memegang kredensial. Node, server desa, dan frontend tidak pernah memegang token. |
| R2 | Login maksimal 1x per jam; token berlaku sepanjang langganan | Token disimpan (terenkripsi di DB atau file di luar repo) dan dipakai ulang. Login hanya kalau token ditolak 401/403, dengan kunci (lock) supaya tidak login paralel. |
| R3 | Secret/token tidak boleh di kode, repo, atau sisi klien | `.env` (di-gitignore) + `.env.example`. Pre-commit **gitleaks**. |
| R4 | Panggilan API wajib dari backend | Frontend memanggil backend kita, bukan MAGMA. |
| R5 | 60 req/menit, 5.000 req/hari; lewat batas → 429 + `Retry-After` | Penjadwal terpusat + anggaran kuota (Bagian 9). Hormati `Retry-After`. |
| R6 | Wajib cache; polling tidak boleh < 3 detik | Semua respons di-cache di Valkey + Postgres. Polling minimum 2 menit. |
| R7 | Hanya endpoint di dokumentasi; dilarang scanning/fuzzing/brute force | Daftar endpoint di-*whitelist* di klien MAGMA. Layer WMS hanya dari daftar resmi panitia (Bagian 9.4); GetCapabilities ditolak server, jangan dicoba. |
| R7a | WMS publik tanpa token, tetapi wajib cache, tanpa polling, tanpa tarik tile massal; penyalahgunaan bisa diblokir per IP oleh CSIRT ESDM | Frontend boleh memuat tile WMS langsung (diizinkan panitia, khusus render peta) dengan `minzoom`/`maxzoom` dibatasi dan cache browser. Backend hanya memakai `GetFeatureInfo` untuk titik yang dibutuhkan, cache 24 jam. Tidak ada skrip yang mengunduh tile untuk wilayah luas. |
| R8 | **Satu kredensial dipakai bertiga** | Pengembangan lokal **memakai fixture/mock**, bukan API asli. Hanya server staging yang memanggil MAGMA. |

### 5.2 Akurasi dan atribusi
| ID | Aturan | Implementasi wajib |
|---|---|---|
| R9 | Setiap tampilan data bencana mencantumkan sumber "MAGMA Indonesia, PVMBG", waktu terbit/diperbarui, dan keterangan bukan kanal peringatan resmi | Komponen wajib `<SourceBadge>` di frontend, field `attribution` di setiap respons API, footer ringkas di layar node mesh. |
| R10 | Status/level gunung harus sama dengan sumber resmi | Status ditampilkan *verbatim* dari `volcano/list/status-date`. Tidak ada logika yang menghitung status. |
| R11 | Dilarang menafsir ulang/memprakirakan status lalu menyajikannya sebagai resmi | Fitur CV dan simulasi diberi label tegas dan tidak pernah mengeluarkan level/status. |
| R12 | Cache kedaluwarsa tidak boleh tampil sebagai data terkini | Field `stale: true` kalau umur cache > 2× interval polling; UI menampilkan "Data mungkin kedaluwarsa, terakhir diperbarui …". |
| R13 | Dilarang memakai logo PVMBG/Badan Geologi/ESDM | Tidak ada logo instansi di UI, video, maupun dokumen. |
| R14 | **Mode Simulasi** untuk demo tidak boleh terlihat seperti data resmi | Mode simulasi mati secara default; saat aktif, seluruh layar diberi **watermark merah "SIMULASI — BUKAN DATA RESMI"** dan pesan simulasi tidak pernah dikirim ke topik publik. |

### 5.3 Keamanan hasil karya
| ID | Aturan | Implementasi wajib |
|---|---|---|
| R15 | `.env.example` wajib ada | Di root repo |
| R16 | HTTPS untuk demo daring | Caddy dengan sertifikat otomatis |
| R17 | Validasi semua input dan unggahan (jenis + ukuran) | Pydantic untuk semua body; unggahan foto: JPEG/PNG/WebP, ≤ 5 MB, cek *magic bytes* |
| R18 | Tidak ada fungsi unggah atau admin tanpa autentikasi | Semua `/api/ops/*` butuh JWT + peran |
| R19 | Lampirkan hasil scan kerentanan dependensi | `pip-audit` + `npm audit` → `docs/SECURITY_SCAN.md` |
| R20 | Keamanan dinilai 7% dari aspek teknis | Bagian 13 |

### 5.4 Lisensi dan komponen
| ID | Aturan | Implementasi wajib |
|---|---|---|
| R21 | Semua komponen hasil akhir, **termasuk runtime**, wajib open source berlisensi jelas | Tabel Bagian 14. Sebelum menambah dependensi baru, cek lisensinya dan tambahkan ke `docs/DEPENDENCIES.md` **di PR yang sama**. |
| R22 | Layanan runtime proprietary (peta, notifikasi) hanya jika ada alternatif open source | Peta: MapLibre + OSM. Notifikasi: ntfy self-host, mode tanpa Firebase. |
| R23 | Daftar komponen: nama, versi, sumber, lisensi | `docs/DEPENDENCIES.md` |
| R24 | Cantumkan asisten AI dan kegunaannya | `docs/AI_USAGE.md` |

### 5.5 Proses dan submission
| ID | Aturan | Implementasi wajib |
|---|---|---|
| R25 | **Git wajib**, folder `.git` ikut disubmit, juri membaca perkembangan | Commit kecil dan sering, dari akun masing-masing, tanpa squash, tanpa force-push ke `main`. |
| R26 | Video demo wajib | Bagian 19 |
| R27 | Hak ekonomi dialihkan ke PVMBG | Tidak memasang lisensi yang bertentangan; README menyebutkan pengalihan hak. |
| R28 | Data dari API (dan karya turunannya) tunduk pada NDA | Jangan commit dump data API atau kumpulan frame CCTV ke repo. Fixture hanya berisi contoh respons dari dokumentasi publik, dipangkas. |

### 5.6 Hukum lain
- **UU 27/2022 PDP:** data kesehatan (disabilitas, kehamilan) adalah data pribadi spesifik → selama lomba hanya data sintetis; enkripsi kolom sensitif; tampilkan seminimal mungkin.
- **Frekuensi LoRa Indonesia:** pakai pita **920–923 MHz** (region Meshtastic yang sesuai untuk Indonesia). Catat di dokumentasi.
- **OpenStreetMap (ODbL):** cantumkan "© OpenStreetMap contributors" di setiap peta; jangan membebani tile server OSM (cache, zoom terbatas, atau self-host).

---

## 6. Lingkup fitur dan prioritas

**P0 = wajib jadi untuk demo** · **P1 = sebaiknya jadi** · **P2 = bonus, hanya kalau P0 dan P1 selesai**

| Kode | Fitur | Fase | Prioritas | Pemilik |
|---|---|---|---|---|
| F01 | Klien MAGMA: token, cache, penjadwal, anggaran kuota | Fondasi | **P0** | Samuel |
| F02 | Halaman status gunung api resmi + atribusi | Peringatan | **P0** | William (UI), Samuel (API) |
| F03 | Cek lokasi saya (`my-location` + kabar relevan) | Pra/Peringatan | **P0** | William (UI), Samuel (API) |
| F04 | Mesin pencocok kabar → kecamatan | Peringatan | **P0** | Samuel |
| F05 | Langganan & push per kecamatan (ntfy) | Peringatan | **P0** | Samuel |
| F06 | Zona bahaya: poligon resmi Zona Rekomendasi (`pmbgi:ga_rek`) via GetFeatureInfo + pembanding dengan VAR terbaru + gambar manual operator untuk jalan/sungai | Darurat | **P0** | Faris (logika), William (UI) |
| F26 | Panel layer peta resmi (KRB gunung api, zona rekomendasi, ZKGT, KRB gempa, KRB tsunami, potensi tsunami, prakiraan gerakan tanah bulanan) + legenda | Pra/Darurat | **P0** | William |
| F07 | Rute evakuasi dinamis menghindari zona + jalan putus | Darurat | **P0** | Faris |
| F08 | Pengungsian: kapasitas, check-in QR, okupansi waktu nyata, pengarahan ke pengungsian longgar | Darurat | **P0** | Faris (API), William (UI) |
| F09 | Jemput prioritas kelompok rentan (VRP) | Darurat | **P0** | Faris |
| F27 | **Absen Evakuasi**: siapa yang harus pergi saat zona berubah, progres aman per dusun, Laporan Pelaksanaan Rekomendasi | Darurat/Pasca | **P0** | Samuel (API), William (UI) — *usulan, konfirmasi di stand-up* |
| F10 | Dashboard operator BPBD | Semua | **P0** | William |
| F11 | Autentikasi & peran (JWT, RBAC) | Fondasi | **P0** | Samuel |
| F12 | Mode Simulasi berwatermark untuk demo | Demo | **P0** | Samuel (API), William (watermark) |
| F13 | Kentongan Mesh: gateway MQTT ↔ Meshtastic, node menampilkan pesan, tombol "umumkan" dengan konfirmasi | Peringatan | **P1** | Faris |
| F14 | Lapor balik dari node (evakuasi selesai / butuh jemput / jalan putus) | Darurat | **P1** | Faris |
| F15 | Cek Keaslian: tanda tangan Ed25519 + log transparansi + halaman verifikasi | Peringatan | **P1** | Samuel (API), William (UI) |
| F16 | Feed per kecamatan: RSS, GeoJSON, CAP | Integrasi | **P1** | Samuel |
| F17 | Mode Pengumuman: naskah 30 detik dari teks resmi | Peringatan | **P1** | Samuel (template), William (UI) |
| F18 | Arah abu dari VONA (panah + teks verbatim) | Peringatan | **P1** | William |
| F19 | Cari keluarga (dengan persetujuan) | Darurat | **P1** | Faris (API), William (UI) |
| F20 | Pulih: kebutuhan logistik per pengungsian dari komposisi pengungsi | Pasca | **P1** | Samuel |
| F21 | ~~Laporan evaluasi otomatis~~ → dilebur ke F27 (Laporan Pelaksanaan Rekomendasi) | Siklus | – | – |
| F22 | Gladi Digital: simulasi evakuasi berbasis agen | Pra | **P2** | Faris |
| F23 | Mata Kedua: time-lapse CCTV + penanda perubahan visual (khusus pengamat) | Siklus | **P2** | Samuel |
| F24 | Laporan kerusakan dengan saran kategori dari OpenCLIP | Pasca | **P2** | Faris |
| F25 | Kalibrasi gladi dari data kejadian | Siklus | **P2** | Faris |

**Aturan potong lingkup:** kalau pada **Sabtu 12 Desember 20.00** ada P0 yang belum jalan, semua P1/P2 yang belum dimulai **dibatalkan**, dan seluruh tim membantu P0.

---

## 7. Spesifikasi fitur detail

Format: *cerita pengguna → perilaku → kriteria penerimaan (AC)*.

### F01 — Klien MAGMA (P0, Samuel)
**Cerita:** Sebagai sistem, saya mengambil data MAGMA secara hemat dan aman supaya semua fitur punya data tanpa melanggar batas.

**Perilaku:**
- Modul `magma_client` adalah **satu-satunya** kode yang boleh memanggil MAGMA.
- Whitelist endpoint sesuai dokumentasi (Lampiran A). Permintaan ke path di luar whitelist dilempar error di kode, bukan dikirim.
- Token:
  1. Saat start, baca token dari penyimpanan.
  2. Kalau tidak ada, login (`POST /api/login/stakeholder`) dengan `MAGMA_APP_ID` dan `MAGMA_SECRET_KEY` dari env.
  3. Simpan token + waktu login. Catat `days_remaining`.
  4. Kalau respons 401/403: cek waktu login terakhir. Kalau < 60 menit, **jangan login**, tandai sistem `degraded` dan kirim alert ke log. Kalau ≥ 60 menit, login sekali.
  5. Kunci distribusi (Valkey `SET NX`) supaya hanya satu proses yang login.
- Rate limit: token bucket lokal 50/menit (di bawah 60) dan penghitung harian (reset 07.00 WIB). Kalau penghitung harian > 4.500, hanya endpoint prioritas tinggi yang dijalankan.
- 429: baca `Retry-After`, tunda semua permintaan sampai waktu itu.
- Setiap respons disimpan ke `magma_cache` dengan `fetched_at`, `source_updated_at` (kalau ada di payload), dan hash payload.
- **Mode fixture:** `MAGMA_MODE=fixture` membaca JSON dari `backend/fixtures/magma/` (default untuk pengembangan lokal). `MAGMA_MODE=live` memanggil API asli (hanya staging/produksi).
- Endpoint publik tanpa token (`/api/public/geohazard/*`, `/api/public/cap/*`) tetap lewat klien yang sama, dengan cache.

**AC:**
- [ ] Mengganti `MAGMA_MODE` antara `fixture` dan `live` tidak mengubah kode pemanggil.
- [ ] Dalam uji 10 menit, tidak ada lebih dari 1 login.
- [ ] Simulasi respons 429 membuat penjadwal berhenti sesuai `Retry-After`.
- [ ] Endpoint `/api/ops/quota` menampilkan pemakaian hari ini, sisa, dan per endpoint.
- [ ] Unit test untuk logika token, rate limit, dan whitelist.

### F02 — Status gunung api resmi (P0)
**Perilaku:**
- Sumber: `GET /api/v2/volcano/list/status-date` (level + tanggal berlaku) digabung `volcano/list` (koordinat).
- Peta MapLibre: penanda tiap gunung dengan warna level (I hijau, II kuning, III oranye, IV merah) **persis sesuai teks level dari API**. Tidak ada logika turunan.
- Daftar: urut level tertinggi dulu, lalu nama.
- Klik gunung → panel: level, berlaku sejak, laporan VAR terbaru (teks verbatim, termasuk rekomendasi), VEN/VONA terbaru kalau ada, tautan ke halaman MAGMA.
- Setiap panel dan peta menampilkan `<SourceBadge>`.

**AC:**
- [ ] Level setiap gunung di UI sama persis dengan respons API (uji otomatis membandingkan fixture vs render).
- [ ] Jika cache > 10 menit (2× interval 5 menit), badge berubah menjadi peringatan kedaluwarsa.
- [ ] Tampilan benar di lebar 360 px (HP) dan 1440 px.

### F03 — Cek lokasi saya (P0)
**Perilaku:**
- Warga menekan "Cek lokasi saya" (Geolocation API) atau memilih titik di peta atau memilih provinsi → kab/kota → kecamatan (API wilayah).
- Backend membulatkan koordinat ke 3 desimal (±100 m) sebelum memanggil `my-location`, lalu cache 24 jam per titik bulat. Ini mengurangi panggilan dan menjaga privasi.
- Hasil: provinsi, kab/kota, zona gunung api (nama gunung + keterangan), zona gerakan tanah, zona gempa, zona tsunami, dan `volcano_advisory` kalau ada. Teks keterangan ditampilkan verbatim.
- Ditambah: kabar resmi terbaru yang relevan (dari F04) dan tombol "Langganan kabar untuk kecamatan ini" (F05).
- Koordinat warga **tidak disimpan** di server (hanya titik bulat di cache tanpa identitas).

**AC:**
- [ ] Titik Magelang (-7.542, 110.446) di fixture menampilkan zona Merapi, gerakan tanah "Tinggi", dan gempa V–VI MMI.
- [ ] Memanggil titik yang sama dua kali dalam 24 jam hanya menghasilkan 1 panggilan ke MAGMA.
- [ ] Tidak ada koordinat mentah di log server.

### F04 — Mesin pencocok kabar (P0, Samuel)
**Cerita:** Sebagai warga, saya hanya menerima kabar yang relevan untuk kecamatan saya.

**Perilaku:**
- Penjadwal mendeteksi **item baru** dari VAR, VEN, VONA, gempa, gerakan tanah, dan laporan khusus dengan membandingkan ID/noticenumber dengan yang tersimpan.
- Aturan relevansi per jenis:

| Jenis | Kecamatan yang dianggap relevan |
|---|---|
| VAR / VEN / VONA gunung X | Kecamatan yang punya titik terdaftar (pengungsian, titik kumpul, titik referensi kecamatan) dengan `my-location.volcano.namobj == X`, **atau** yang beririsan dengan zona kerja F06 untuk gunung X |
| Gempa | Kecamatan di kab/kota yang disebut di laporan; kalau ada potensi tsunami, kecamatan dengan `tsunami != null` di provinsi yang sama |
| Gerakan tanah | Kecamatan di kab/kota lokasi kejadian |
| Laporan khusus | Kecamatan yang terkait gunung `volcode` laporan |

- Titik referensi kecamatan: centroid kecamatan (dari data OSM/BPS terbuka atau ditetapkan manual untuk wilayah demo). **Bukan grid sampling.** Maksimal 1 titik referensi per kecamatan di wilayah demo.
- Output: baris `alerts` (teks verbatim + metadata) dan `alert_targets` (kecamatan).
- Kabar yang **sama** tidak dikirim dua kali (idempoten berdasarkan `source_type + source_id`).

**AC:**
- [ ] Fixture VAR baru untuk Merapi menghasilkan alert untuk kecamatan demo di Sleman/Magelang dan tidak untuk kecamatan di Jawa Timur.
- [ ] Menjalankan pencocok dua kali tidak menggandakan alert.
- [ ] Teks alert identik byte-per-byte dengan teks sumber (uji otomatis).

### F05 — Langganan & push (P0, Samuel)
**Perilaku:**
- Warga berlangganan **tanpa akun**: topik ntfy per kecamatan, misal `gt-kec-3404170` (ID kecamatan dari API wilayah). Tidak ada data pribadi yang disimpan.
- Halaman langganan menampilkan: tombol "Buka di aplikasi ntfy", QR topik, dan petunjuk instalasi ntfy versi F-Droid (tanpa Firebase).
- Opsi web: Server-Sent Events dari backend ke PWA saat halaman terbuka.
- Format pesan push:
  ```
  [Gunung Merapi] Laporan Aktivitas 10/12 12:00 WIB
  <rekomendasi verbatim, dipotong rapi di batas kalimat bila > 400 karakter>
  Selengkapnya: <tautan ke halaman detail Gethok Tular>
  Sumber: MAGMA Indonesia, PVMBG · Bukan kanal peringatan resmi PVMBG
  ```
- Kalau teks dipotong, tautan detail **wajib** ada dan detail menampilkan teks lengkap.

**AC:**
- [ ] Dua HP berlangganan dua kecamatan berbeda; alert untuk kecamatan A hanya sampai ke HP A.
- [ ] Setiap pesan push memuat sumber, waktu, dan keterangan bukan kanal resmi.
- [ ] Mode simulasi mengirim ke topik `gt-sim-*`, tidak pernah ke `gt-kec-*`.

### F06 — Zona bahaya (P0, Faris + William)
**Latar (diperbarui 11 Des):** panitia memberikan layer WMS resmi. `GetFeatureInfo` dengan `info_format=application/json` pada layer `pmbgi:ga_rek` (Peta Zona Rekomendasi Gunungapi) mengembalikan **poligon vektor resmi** beserta teks rekomendasinya. Contoh hasil uji di koordinat Lewotobi Laki-laki (11 Des 2026):

```json
{"id":"ga_rek.19","geometry":{"type":"MultiPolygon","coordinates":[[...]]},
 "properties":{"NAMOBJ":"LEWOTOBI LAKI LAKI","TIM":"2024-01-16Z","STSAPI":3,"THNREK":2024,
   "REKOM":"Masyarakat di sekitar G. Lewotobi Laki-laki dan pengunjung/wisatawan tidak melakukan aktivitas apapun dalam radius 5 Km dari pusat erupsi ...",
   "RADUM":5000,"KOORDX":122.767357197,"KOORDY":-8.53809798883}}
```

**Perilaku:**
1. **Sumber utama: zona resmi `ga_rek`.** Untuk setiap gunung (koordinat dari `volcano/list`), backend memanggil **satu** `GetFeatureInfo` di titik puncak, menyimpan poligon + properti ke `hazard_zones` dengan `kind='official_rek'`, cache 24 jam. Tidak ada tarik tile; jumlah panggilan = jumlah gunung yang relevan (± puluhan per hari).
2. **Tanggal zona wajib tampil.** Properti `TIM`/`THNREK` menunjukkan kapan zona itu ditetapkan dan bisa lebih lama dari VAR terbaru. Label: "Zona Rekomendasi PVMBG per {TIM}".
3. **Pembanding dengan VAR terbaru.** Parser regex membaca rekomendasi VAR terbaru (`radius X km`, `sektor … X km`). Kalau radius VAR berbeda dari `RADUM` zona resmi, tampilkan peringatan **"Rekomendasi terbaru (VAR {waktu}) berbeda dengan zona di peta. Ikuti rekomendasi terbaru."** beserta kedua teks verbatim. Sistem **tidak** mengganti zona resmi secara diam-diam.
4. **Zona kerja tambahan (opsional, operator).** Kalau VAR terbaru lebih luas, operator `bpbd` boleh membuat zona kerja dari saran parser (lingkaran/irisan) atau menggambar manual (misal buffer sepanjang sungai). Zona ini berstatus `draf` sampai disetujui, dan diberi label "Zona kerja operator, turunan dari rekomendasi VAR {waktu}, bukan peta resmi".
5. **Rute dan pencocok** memakai: zona resmi `ga_rek` + zona kerja yang `disetujui`.
6. Untuk gempa/tsunami/gerakan tanah, layer resmi ditampilkan sebagai raster (F26); vektornya hanya diambil lewat `GetFeatureInfo` di titik yang dibutuhkan (rumah terdaftar, pengungsian), bukan per wilayah.

**AC:**
- [ ] `GetFeatureInfo` di koordinat Lewotobi menghasilkan poligon `ga_rek` tersimpan dengan properti `REKOM`, `RADUM`, `TIM`.
- [ ] Panggilan ulang dalam 24 jam memakai cache (0 panggilan baru).
- [ ] Ketidaksesuaian radius VAR vs `RADUM` memunculkan peringatan dengan kedua teks verbatim.
- [ ] Zona kerja berstatus draf tidak memengaruhi rute.
- [ ] Unit test parser dengan ≥ 10 variasi kalimat.

### F26 — Panel layer peta resmi (P0, William)
**Perilaku:**
- Endpoint WMS publik: `https://vsi.esdm.go.id/data/api/public/geohazard/map-layer/wms` (tanpa token; panitia mengizinkan dipanggil langsung dari klien peta khusus untuk render layer).
- MapLibre `raster` source dengan template:
  ```
  {WMS}?service=WMS&version=1.1.1&request=GetMap&layers=pmbgi:{layer}&styles=&format=image/png&transparent=true
  &srs=EPSG:3857&bbox={bbox-epsg-3857}&width=256&height=256&tiled=true
  ```
  `tileSize: 256` supaya bbox sejajar grid GeoWebCache.
- Layer (semua `pmbgi:`), bisa dinyalakan/dimatikan, default mati kecuali yang relevan halaman:

| Layer | Nama tampilan | Halaman default |
|---|---|---|
| `KRB_GA_2023_KSP` | KRB Gunung Api | Gunung, Lokasi |
| `ga_rek` | Zona Rekomendasi Gunung Api | Gunung, Rute, Dashboard |
| `zkgt_indonesia` | Zona Kerentanan Gerakan Tanah | Lokasi |
| `krb_gempa_bumi_indonesia` | KRB Gempa Bumi | Lokasi |
| `krb_tsunami_indonesia` | KRB Tsunami | Lokasi |
| `peta_potensi_tsunami_indonesia` | Potensi Tsunami | Lokasi |
| `prakiraan_{tahun}_{bulan}` | Prakiraan Gerakan Tanah bulan ini | Lokasi, Gladi |

  `prakiraan_*`: bulan tanpa angka nol di depan (Desember 2026 → `prakiraan_2026_12`). Kalau layer bulan ini belum tersedia, tampilkan bulan sebelumnya dengan label bulannya.
- Legenda dari `GetLegendGraphic` (`format=image/png`), di-cache.
- Klik peta → (opsional) `GetFeatureInfo` lewat **backend kita** (cache 24 jam per titik bulat) untuk menampilkan keterangan zona verbatim.
- Batas beban: `minzoom` 8, `maxzoom` 15 untuk layer WMS; layer default mati di zoom nasional kecuali `ga_rek`; tidak ada prefetch.
- Atribusi peta: "Layer: MAGMA Indonesia, PVMBG · © OpenStreetMap contributors".

**AC:**
- [ ] Semua 7 layer tampil dan bisa dinyalakan/dimatikan.
- [ ] Legenda tampil untuk layer yang aktif.
- [ ] Menggeser peta 1 menit di zoom 12 tidak menghasilkan > 200 permintaan tile (cek tab Network).
- [ ] Atribusi PVMBG dan OSM tampil di peta.

### F07 — Rute evakuasi dinamis (P0, Faris)
**Perilaku:**
- Mesin rute: **Valhalla** self-host (Docker) dengan ekstrak OSM wilayah demo (Geofabrik, dipotong ke provinsi demo supaya kecil).
- Input: titik asal (warga), tujuan (pengungsian atau titik kumpul terdekat yang **tidak** di dalam zona), moda (jalan kaki / motor / mobil).
- `exclude_polygons` = zona kerja yang disetujui + buffer 50 m di sekitar jalan yang ditandai putus.
- Kalau asal berada **di dalam** zona: rute diizinkan keluar dari zona lewat jalur terpendek, lalu menghindari zona sisanya (Valhalla tidak bisa memulai di dalam poligon yang dikecualikan; potong poligon di sekitar titik asal dengan radius kecil).
- Output: geometri GeoJSON, jarak, estimasi waktu, daftar instruksi, dan label "Usulan rute. Ikuti arahan petugas di lapangan."
- Saat jalan ditandai putus (dari operator atau laporan mesh F14), semua rute aktif dihitung ulang dan halaman warga diperbarui via SSE.

**AC:**
- [ ] Rute dari titik di dalam radius 3 km keluar dari zona lalu tidak memasukinya lagi.
- [ ] Menandai segmen jalan putus menghasilkan rute baru ≤ 5 detik.
- [ ] Peta menampilkan "© OpenStreetMap contributors".

### F08 — Pengungsian dan check-in (P0, Faris + William)
**Perilaku:**
- Data pengungsian (sintetis untuk wilayah demo): nama, lokasi, kapasitas, fasilitas (toilet, dapur, ramah disabilitas).
- Check-in oleh peran `posko`:
  - Pindai **QR kartu keluarga sintetis** (berisi kode acak, bukan NIK) atau input manual (nama + jumlah anggota + kebutuhan khusus).
  - Tercatat waktu, pengungsian, jumlah orang, komposisi (balita, lansia, disabilitas, ibu hamil).
- Okupansi waktu nyata: `terisi / kapasitas`, warna hijau < 70%, kuning 70–90%, merah > 90%.
- Pengarahan: kalau pengungsian > 90%, sistem menyarankan pengungsian terdekat (via rute F07) yang < 70%, tampil di layar posko dan halaman warga.
- Check-out (pulang/pindah) untuk menjaga angka tetap benar.

**AC:**
- [ ] Check-in 5 keluarga menaikkan okupansi secara langsung di dashboard (≤ 3 detik).
- [ ] Pengungsian > 90% memunculkan saran alternatif yang benar.
- [ ] QR tidak berisi data pribadi.

### F09 — Jemput prioritas (P0, Faris)
**Perilaku:**
- Input: daftar warga rentan sintetis yang **belum check-in** di pengungsian mana pun, posisi kendaraan desa (kapasitas kursi, kemampuan kursi roda), pengungsian tujuan dengan sisa kapasitas.
- Solver: **OR-Tools** CVRP dengan:
  - Kapasitas kendaraan.
  - Bobot prioritas: disabilitas berat & lansia > 80 = 3, ibu hamil & balita = 2, lainnya = 1 (dikonfigurasi). Prioritas tinggi diberi penalti keterlambatan lebih besar.
  - Matriks waktu tempuh dari Valhalla (`sources_to_targets`) dengan zona yang sama dikecualikan.
  - Batas waktu solver 5 detik.
- Output: per kendaraan, urutan jemput, rute peta, estimasi tiba, daftar nama (hanya untuk peran `desa`/`bpbd`).
- Tombol "Tandai sudah dijemput" mengeluarkan warga dari daftar dan memperbarui okupansi saat tiba.

**AC:**
- [ ] 20 warga rentan, 3 kendaraan: rencana keluar ≤ 10 detik dan tidak ada kendaraan melebihi kapasitas.
- [ ] Warga prioritas 3 rata-rata dijemput lebih awal dari prioritas 1 (uji pada data contoh).
- [ ] Data nama tidak muncul di endpoint publik.

### F27 — Absen Evakuasi (P0, Samuel API + William UI) — *baru di v1.2*
**Cerita:** Sebagai operator BPBD atau perangkat desa, saat PVMBG memperluas rekomendasi, saya langsung tahu siapa yang sekarang harus pergi, siapa yang sudah aman, dan siapa yang masih tertinggal, supaya petugas dikirim ke tempat yang tepat dan pelaksanaan rekomendasi bisa dilaporkan.

**Kenapa:** rencana sebelumnya sudah mencatat yang *datang* (check-in F08, jemput F09) dan sudah mendeteksi radius berubah (F06), tetapi tidak tahu *siapa yang seharusnya pergi*. Tanpa itu tidak ada angka "berapa persen sudah aman", perluasan zona tidak memunculkan daftar warga baru, dan pengungsian yang ikut masuk zona tidak diperingatkan. Analogi: absen saat latihan kebakaran, yaitu daftar satu kelas dibandingkan dengan yang sudah sampai di lapangan. Laporan akhirnya bisa diteruskan BPBD ke PVMBG sebagai umpan balik pelaksanaan rekomendasi.

**Perilaku:**
1. **Episode.** Setiap kali kumpulan zona aktif sebuah gunung berubah (zona kerja `disetujui`/`ditolak`/`kedaluwarsa`, atau poligon `ga_rek` berubah saat cache diperbarui), backend membuat baris `evac_episodes` baru: gabungan geometri zona aktif, label zona (F06), teks rekomendasi verbatim + waktu terbit sumber, dan tautan ke episode sebelumnya. Zona `draf` tidak memicu apa pun.
2. **Siapa yang harus pergi.** KK (`households`) yang titiknya di dalam geometri episode, dikelompokkan per desa/dusun. KK yang ada di episode ini tetapi tidak di episode sebelumnya ditandai **baru masuk zona**.
3. **Status KK** dihitung saat dibaca (query PostGIS), tanpa tabel status terpisah:

   | Status | Aturan |
   |---|---|
   | `aman` | Punya check-in aktif (F08) di pengungsian **di luar** zona episode |
   | `mandiri` | Ditandai petugas `desa`/`bpbd` mengungsi mandiri (ke kerabat di luar zona) |
   | `perlu_pindah` | Check-in aktif di pengungsian yang **di dalam** zona episode |
   | `belum` | Selain itu |

   Warga rentan (F09) yang belum dijemput ditampilkan di bawah KK `belum`, prioritas tertinggi di atas.
4. **Pengungsian di dalam zona** ditandai "harus dikosongkan" beserta jumlah pengungsi yang masih check-in di sana.
5. **Progres per dusun** = (KK `aman` + `mandiri`) / KK di zona. Ditampilkan juga dalam jumlah jiwa.
6. **Layar** (panel di dashboard F10 + halaman `/ops/absen`):
   ```
   Rekomendasi berubah: radius 5 km → 7 km   (MAGMA Indonesia, PVMBG · VAR 13/12 09.00 WIB)
   Sekarang di zona: 3 dusun · 420 KK · 37 warga rentan · 1 pengungsian harus dikosongkan

   Dusun A  ████████░░  80%   12 KK belum aman · 3 lansia belum dijemput
   Dusun B  █████░░░░░  52%   30 KK belum aman · 5 lansia belum dijemput
   Dusun C  ██████████ 100%   selesai 11.42
   ```
   Klik dusun → daftar KK `belum`/`perlu_pindah` (nama hanya untuk peran `desa`/`bpbd`) + tombol "Tandai mengungsi mandiri". Diperbarui tanpa reload (polling backend kita tiap 5 detik).
7. **Laporan Pelaksanaan Rekomendasi** (menggantikan F21), ekspor Markdown dan cetak PDF dari peramban:
   - Teks rekomendasi verbatim, sumber "MAGMA Indonesia, PVMBG", waktu terbit, label zona.
   - Waktu mulai episode dan waktu mencapai 50%, 90%, 100% KK aman (dari `checkins.checked_in_at` dan `households.self_evacuated_at`).
   - Per dusun: KK, jiwa, persen aman, waktu selesai.
   - Warga rentan: total, sudah dijemput, waktu jemput terakhir.
   - Pengungsian yang dikosongkan dan kapan.
   - Linimasa kabar (dari F21 lama): alert terbit → push terkirim → ACK kentongan (kalau F13 jadi).
   - Sisa yang belum aman: **jumlah saja**, tanpa nama.
8. **Label wajib:** "Angka ini dihitung Gethok Tular dari data check-in dan laporan petugas, bukan data resmi PVMBG." + `<SourceBadge>` untuk teks rekomendasi. Saat simulasi aktif: watermark F12 dan episode berflag `simulated`.
9. **Data demo:** seed sintetis wilayah demo berisi minimal 5 dusun di jarak 3–9 km dari puncak, sehingga skenario simulasi "radius 5 km → 7 km" menambah 2–3 dusun dan ada 1 pengungsian yang ikut masuk zona.

**AC:**
- [ ] Menyetujui zona kerja 7 km pada skenario simulasi menghasilkan jumlah dusun, KK, warga rentan, dan pengungsian yang sama dengan hitungan manual dari seed (uji otomatis).
- [ ] KK "baru masuk zona" benar terhadap episode sebelumnya (5 km).
- [ ] Check-in KK di pengungsian luar zona menaikkan persen dusunnya di dashboard ≤ 5 detik.
- [ ] Pengungsian di dalam zona baru ditandai "harus dikosongkan" dan KK di sana berstatus `perlu_pindah`.
- [ ] Zona `draf` tidak mengubah hitungan.
- [ ] Laporan memuat teks rekomendasi verbatim, sumber, waktu terbit, waktu capai 50/90/100%, dan label bukan data resmi; tidak memuat nama warga.
- [ ] Endpoint F27 tanpa token → 401, peran lain → 403; operator hanya melihat wilayah dalam `region_scope`-nya.

### F10 — Dashboard operator BPBD (P0, William)
**Isi layar (desktop-first, tetap responsif):**
1. Kartu ringkas: gunung di wilayah dengan level ≥ II, jumlah alert 24 jam, pengungsi terdaftar, warga rentan belum terjemput, node mesh online.
2. Peta: zona kerja (draf vs disetujui), pengungsian berwarna okupansi, kendaraan jemput, laporan mesh, jalan putus.
3. Panel alert terbaru (verbatim + atribusi) dengan tombol "Umumkan ke kentongan" (F13) dan "Naskah pengumuman" (F17).
4. Panel zona: daftar draf menunggu persetujuan, tombol setujui/tolak.
5. Panel jemput (F09) dan okupansi (F08).
6. **Panel Absen Evakuasi (F27):** ringkasan perubahan zona, progres per dusun, pengungsian yang harus dikosongkan, tombol Laporan Pelaksanaan.
7. Indikator kuota API dan status sistem (`ok` / `degraded` / `stale`).

**AC:**
- [ ] Semua data diperbarui tanpa reload (SSE atau polling backend kita ≥ 5 detik).
- [ ] Setiap kartu/panel yang berisi data bencana punya `<SourceBadge>`.
- [ ] Hanya peran `bpbd`/`admin` yang bisa menyetujui zona.

### F11 — Autentikasi dan peran (P0, Samuel)
- Login username + password, hash **Argon2id**.
- JWT akses 30 menit + refresh token 7 hari (httpOnly cookie, `SameSite=Strict`, `Secure`).
- Peran: `admin`, `bpbd`, `desa`, `posko`, `pengamat`. Matriks izin di Lampiran C.
- Rate limit login 5/menit/IP. Kunci akun 15 menit setelah 10 gagal.
- Akun demo di-*seed* dari `backend/seed/` dengan password dari env `SEED_DEMO_PASSWORD`, **bukan** di kode.

**AC:**
- [ ] Endpoint `/api/ops/*` tanpa token → 401; dengan peran salah → 403.
- [ ] Tidak ada password plaintext di DB, log, atau repo.

### F12 — Mode Simulasi (P0, Samuel + William)
**Kenapa perlu:** demo butuh "status naik" dan kejadian baru, padahal data resmi tidak bisa kita ubah.

- Diaktifkan hanya oleh `admin` lewat `/api/ops/simulation` atau env `SIMULATION_ENABLED=true`.
- Saat aktif:
  - Backend menyuntikkan kejadian dari skenario `backend/fixtures/simulation/*.json` ke tabel terpisah `sim_events`.
  - Semua respons yang menyertakan data simulasi memuat `"simulated": true`.
  - Frontend menampilkan **watermark merah diagonal "SIMULASI — BUKAN DATA RESMI"** di seluruh layar + banner atas.
  - Push hanya ke topik `gt-sim-*`; node mesh menampilkan awalan `[SIMULASI]`.
- Data resmi tetap tampil di tab terpisah dan **tidak pernah dicampur** dengan data simulasi.

**AC:**
- [ ] Saat simulasi mati, tidak ada data `sim_events` yang keluar dari API.
- [ ] Setiap layar saat simulasi aktif menampilkan watermark (cek screenshot semua halaman).

### F13 — Kentongan Mesh (P1, Faris)
**Perangkat:** 3× papan ESP32 + LoRa SX1262 (mis. Heltec WiFi LoRa 32 V3): 1 gateway, 2 node desa. Firmware **Meshtastic**, region pita Indonesia 920–923 MHz.

**Alur:**
1. Operator menekan "Umumkan ke kentongan" untuk alert tertentu dan memilih grup node (desa).
2. Muncul dialog konfirmasi berisi teks yang akan dikirim. **Tanpa konfirmasi, tidak ada yang terkirim.**
3. Backend menerbitkan ke MQTT `gt/v1/{kec_id}/down/alert`.
4. Layanan `mesh-gateway` (Python, pustaka `meshtastic`) di komputer yang terhubung ke papan gateway via USB menerima pesan MQTT lalu mengirimnya ke channel mesh desa.
5. Node menampilkan pesan di layar OLED dan berbunyi buzzer pola pendek. **Pengeras suara/relay hanya aktif kalau perangkat desa menekan tombol fisik "umumkan" di node** (atau tombol di dashboard).
6. Node mengirim ACK; gateway meneruskan ke MQTT `gt/v1/{kec_id}/up/ack`.

**Format pesan mesh (≤ 200 byte):**
```
GT|A1F3|MERAPI L3|Radius 3km dr puncak, sektor S-BD 5km|10/12 12:00|MAGMA-PVMBG bukan kanal resmi
```
`A1F3` = 4 karakter awal ID alert, dipakai untuk Cek Keaslian (F15).

**Rencana cadangan:** kalau papan LoRa tidak tersedia sampai **Jumat 11 Desember 18.00**, node memakai ESP32 biasa + WiFi + MQTT langsung (firmware Arduino + PubSubClient). Alur dan tampilan sama, dan di video dijelaskan bahwa produksi memakai LoRa.

**AC:**
- [ ] Pesan sampai di 2 node ≤ 30 detik setelah konfirmasi.
- [ ] Tanpa konfirmasi, tidak ada publikasi MQTT (uji API).
- [ ] Layar node selalu memuat `MAGMA-PVMBG` dan `bukan kanal resmi`.

### F14 — Lapor balik dari node (P1, Faris)
- Tombol/menu node: `1 = Evakuasi selesai`, `2 = Butuh jemput (N orang)`, `3 = Jalan putus`.
- Pesan: `GTR|{node_id}|{kode}|{n}|{lat,lng opsional}`.
- Gateway → MQTT `gt/v1/{kec_id}/up/report` → backend → tabel `mesh_reports` → dashboard. Kode 3 membuat `road_block` berstatus `perlu_verifikasi`; operator menyetujui sebelum dipakai rute.

**AC:**
- [ ] Laporan dari node muncul di dashboard ≤ 30 detik.
- [ ] Laporan "jalan putus" yang disetujui memicu hitung ulang rute (F07).

### F15 — Cek Keaslian (P1, Samuel + William)
- Setiap alert yang diterbitkan Gethok Tular ditandatangani **Ed25519** (PyNaCl). Kunci privat di env/secret file, **tidak di repo**; kunci publik dipublikasikan di `/api/public/keys` dan README.
- **Log transparansi** tambah-saja: setiap entri menyimpan `hash = SHA256(prev_hash || alert_json_kanonik)`. Endpoint `/api/public/log` menampilkan rantai; siapa pun bisa memverifikasi tidak ada entri yang diubah.
- Halaman `/cek`: tempel teks pesan atau kode 4–8 karakter atau pindai QR. Hasil:
  - ✅ "Pesan ini benar dikirim Gethok Tular pada … dan isinya sama dengan laporan MAGMA no. … (tautan)."
  - ⚠️ "Mirip pesan Gethok Tular, tetapi ada perubahan" + tampilkan selisih.
  - ❌ "Tidak ditemukan di log Gethok Tular. Periksa langsung di MAGMA Indonesia."
- **Jangan** memakai kata "resmi PVMBG" pada hasil verifikasi. Tanda tangan ini milik Gethok Tular.

**AC:**
- [ ] Mengubah satu karakter pesan menghasilkan ⚠️ dengan selisih yang benar.
- [ ] Skrip verifikasi independen (`scripts/verify_log.py`) bisa memeriksa rantai log dari endpoint publik.

### F16 — Feed per kecamatan (P1, Samuel)
- `GET /api/public/feeds/{kec_id}.rss` — RSS 2.0.
- `GET /api/public/feeds/{kec_id}.geojson` — FeatureCollection: zona kerja disetujui + pengungsian + alert terbaru sebagai properti.
- `GET /api/public/feeds/{kec_id}.cap.xml` — CAP 1.2: `sender` = domain Gethok Tular (**bukan** PVMBG), `<note>` berisi "Diteruskan dari MAGMA Indonesia, PVMBG. Bukan kanal peringatan resmi PVMBG.", `<description>` teks verbatim, `<web>` tautan ke sumber MAGMA.
- Cache HTTP 60 detik.

**AC:**
- [ ] Feed CAP lolos validasi skema CAP 1.2.
- [ ] RSS terbaca di pembaca RSS umum.

### F17 — Mode Pengumuman (P1)
- Template (bukan AI) menyusun naskah ±30 detik untuk dibacakan perangkat desa di pengeras suara/HT:
  ```
  Perhatian, warga Kecamatan {kecamatan}.
  Menurut MAGMA Indonesia dari PVMBG, pada {waktu} WIB, Gunung {nama} berstatus {level verbatim}.
  Rekomendasi resmi: {rekomendasi verbatim}.
  Ikuti arahan petugas desa dan BPBD. Pengumuman ini diteruskan, bukan peringatan resmi PVMBG.
  ```
- Tombol "Salin" dan "Cetak". Audio TTS (eSpeak NG, GPL-3) = P2.

### F18 — Arah abu dari VONA (P1, William)
- Dari VONA terbaru: tampilkan panah arah sebaran abu di sekitar gunung dengan label "Arah abu menurut VONA {waktu}: {arah}" dan teks VONA lengkap.
- **Tidak** mewarnai wilayah sebagai "terdampak abu".

### F19 — Cari keluarga (P1)
- Saat check-in, kepala keluarga bisa mencentang "Izinkan keluarga mencari saya".
- Pencarian publik: nama (≥ 3 huruf) + kecamatan asal → hanya menampilkan "Ada di Pengungsian X sejak HH:MM". Tidak menampilkan umur, kondisi, atau anggota lain.
- Rate limit 10 pencarian/menit/IP.

### F20 — Pulih: kebutuhan logistik (P1, Samuel)
- Dari komposisi check-in per pengungsian, hitung kebutuhan harian dengan rasio yang bisa dikonfigurasi (`backend/config/logistik.yaml`), misal air minum 2,5 L/orang/hari, popok untuk balita, masker untuk semua bila ada VONA aktif di gunung terkait.
- Tampilkan sebagai tabel per pengungsian + tombol ekspor CSV.
- Label: "Perkiraan kebutuhan berdasarkan rasio standar yang dapat diubah BPBD."

### F21 — Laporan evaluasi otomatis (P1, Samuel)
> **v1.2:** dilebur ke F27. Linimasa di bawah menjadi bagian Laporan Pelaksanaan Rekomendasi; tidak dikerjakan terpisah.

- Untuk satu kejadian (rentang waktu), susun linimasa: alert terbit → push terkirim (jumlah topik) → konfirmasi kentongan → ACK node → laporan balik → check-in pertama/terakhir per pengungsian → semua rentan terjemput.
- Metrik: median waktu alert → ACK, waktu evakuasi selesai per desa, titik jalan putus.
- Ekspor Markdown/PDF dari dashboard.

### F22 — Gladi Digital (P2, Faris)
- Mesa: agen warga dari titik rumah sintetis bergerak ke pengungsian lewat graf jalan OSM (OSMnx, MIT) dengan zona dikecualikan.
- Output: waktu evakuasi 50/90/100%, 5 segmen jalan terpadat, pengungsian yang melebihi kapasitas.
- Label "HASIL SIMULASI — perencanaan, bukan prediksi".

### F23 — Mata Kedua (P2, Samuel)
- Ambil frame dari `volcano/visual` untuk **maksimal 3 kamera**, tiap **10 menit** (masuk anggaran kuota).
- Simpan sementara (maks 72 jam, di luar repo). Time-lapse 24 jam.
- Deteksi perubahan: selisih terhadap median frame pada jam yang sama (OpenCV). Penanda: "perubahan visual pada frame ini".
- Hanya peran `pengamat`/`admin`. Tidak ada notifikasi ke warga, tidak ada level, tidak ada kata "erupsi".

### F24 — Laporan kerusakan + OpenCLIP (P2, Faris)
- Unggah foto (validasi R17) + lokasi. OpenCLIP zero-shot memberi **saran** kategori ringan/sedang/berat dengan label "draf, diverifikasi petugas". Pakai bobot model yang lisensinya tertulis jelas; catat di DEPENDENCIES.

### F25 — Kalibrasi gladi (P2, Faris)
- Parameter kecepatan jalan dan waktu reaksi warga di F22 diperbarui dari data F21 (waktu alert → check-in).

---

## 8. Arsitektur sistem

```
                         ┌──────────────────────────────┐
                         │   MAGMA API (PVMBG)          │
                         │   /api/v2/** (Bearer)        │
                         │   /api/public/** (tanpa token)│
                         └──────────────┬───────────────┘
                                        │ HTTPS, hanya dari backend
┌───────────────────────────────────────┼───────────────────────────────────────────┐
│ SERVER PUSAT (Docker Compose)         │                                           │
│                                       ▼                                           │
│  ┌──────────────┐   ┌──────────────────────────┐   ┌───────────────┐              │
│  │ Caddy (TLS)  │──▶│ backend (FastAPI)        │──▶│ PostgreSQL +  │              │
│  │ reverse proxy│   │ - magma_client + scheduler│  │ PostGIS       │              │
│  └──────┬───────┘   │ - matcher, alerts, signer │  └───────────────┘              │
│         │           │ - auth/RBAC, ops API      │  ┌───────────────┐              │
│         │           │ - evac (rute, VRP, posko) │─▶│ Valkey (cache,│              │
│         │           └──┬──────────┬─────────┬───┘  │ lock, kuota)  │              │
│         │              │          │         │      └───────────────┘              │
│         │              ▼          ▼         ▼                                     │
│         │        ┌─────────┐ ┌─────────┐ ┌────────────┐                           │
│         │        │ Valhalla│ │  ntfy   │ │ Mosquitto  │◀── MQTT/TLS ──┐           │
│         │        │ (rute)  │ │ (push)  │ │ (MQTT)     │               │           │
│         │        └─────────┘ └────┬────┘ └────────────┘               │           │
│         ▼                         │                                   │           │
│  ┌──────────────┐                 │                                   │           │
│  │ frontend     │                 │                                   │           │
│  │ (React PWA,  │                 │                                   │           │
│  │  static)     │                 │                                   │           │
│  └──────────────┘                 │                                   │           │
└───────────────────────────────────┼───────────────────────────────────┼───────────┘
                                    ▼                                   │
                         HP warga (ntfy F-Droid / PWA)                  │
                                                                        │
                      ┌─────────────────────────────────────────────────┴──┐
                      │ GATEWAY KECAMATAN (laptop/Raspberry Pi)             │
                      │ mesh-gateway (Python) ── USB ── papan LoRa gateway  │
                      └──────────────────────────┬─────────────────────────┘
                                                 │ LoRa mesh 920–923 MHz
                                ┌────────────────┴───────────────┐
                                ▼                                ▼
                       Node desa A (OLED, buzzer,        Node desa B
                       tombol umumkan, relay speaker)
```

### 8.1 Struktur repositori
```
gethok-tular/
├── backend/                 # FastAPI (Samuel; modul evac milik Faris)
│   ├── app/
│   │   ├── main.py
│   │   ├── core/            # config, security, db, logging
│   │   ├── magma/           # client, scheduler, whitelist, quota   (Samuel)
│   │   ├── alerts/          # matcher, signer, feeds, announce      (Samuel)
│   │   ├── auth/            # login, jwt, rbac                      (Samuel)
│   │   ├── evac/            # zones, routing, shelters, vrp, family (Faris)
│   │   ├── mesh/            # mqtt bridge, reports                  (Faris)
│   │   ├── recovery/        # logistik, laporan evaluasi            (Samuel)
│   │   └── api/             # router publik & ops
│   ├── fixtures/magma/      # contoh respons (dipangkas) untuk mode fixture
│   ├── fixtures/simulation/ # skenario demo
│   ├── seed/                # data sintetis wilayah demo
│   ├── tests/
│   └── pyproject.toml
├── frontend/                # React + Vite + TS (William)
│   ├── src/
│   │   ├── components/SourceBadge.tsx  # WAJIB dipakai di setiap data bencana
│   │   ├── components/SimulationWatermark.tsx
│   │   ├── pages/           # Beranda, Lokasi, Gunung, Rute, Cek, Langganan, Ops/*
│   │   ├── map/             # MapLibre layers
│   │   └── api/             # klien ke backend kita
│   └── package.json
├── iot/                     # Faris
│   ├── mesh-gateway/        # Python: MQTT ↔ Meshtastic
│   ├── node-firmware/       # konfigurasi Meshtastic + cadangan Arduino (PlatformIO)
│   └── README.md            # wiring, BOM, region frekuensi
├── infra/
│   ├── docker-compose.yml
│   ├── docker-compose.dev.yml
│   ├── Caddyfile
│   ├── mosquitto/
│   └── valhalla/
├── scripts/                 # verify_log.py, seed, export
├── docs/
│   ├── PRD.md               # dokumen ini
│   ├── DEPENDENCIES.md      # nama, versi, sumber, lisensi
│   ├── AI_USAGE.md
│   ├── SECURITY_SCAN.md
│   ├── API_USAGE.md         # pemanfaatan API MAGMA + anggaran kuota
│   └── DEMO.md              # naskah demo
├── .env.example
├── .gitignore
├── .gitleaks.toml
├── CONTRIBUTING.md
└── README.md
```

---

## 9. Integrasi API MAGMA dan anggaran kuota

**Base URL:** `https://vsi.esdm.go.id/data` (dari contoh di dokumentasi; dikonfigurasi lewat `MAGMA_BASE_URL`).
**Tanggal filter:** `start_date`/`end_date` dalam UTC (`YYYY-MM-DD`); gempa memakai WIB.

### 9.1 Endpoint yang dipakai dan fiturnya

| Endpoint | Token | Dipakai oleh |
|---|---|---|
| `POST /api/login/stakeholder` | – | F01 |
| `GET /api/v2/volcano/list` | ✔ | F02, F06 (koordinat puncak) |
| `GET /api/v2/volcano/list/status-date` | ✔ | F02, F04, F17 |
| `GET /api/v2/volcano/var` | ✔ | F02, F04, F06 (rekomendasi) |
| `GET /api/v2/volcano/var/:code` dan `/:code/:noticenumber` | ✔ | Detail F02 |
| `GET /api/v2/volcano/ven/latest`, `/ven/:id` | ✔ | F04 |
| `GET /api/v2/volcano/vona/latest`, `/vona/:uuid` | ✔ | F04, F18, F20 |
| `GET /api/v2/earthquake-tsunami/latest`, `/:id` | ✔ | F04 |
| `GET /api/v2/ground-movement/latest`, `/:id` | ✔ | F04 |
| `GET /api/v2/press-release` | ✔ | F04 |
| `GET /api/v2/geohazard-dashboard/rektek` | ✔ | F10 |
| `GET /api/v2/geohazard-dashboard/statistics` | ✔ | F10 |
| `GET /api/v2/area/provinces`, `/provinces/:id/cities`, `/cities/:id/districts` | ✔ | F03, F05 |
| `GET /api/v2/volcano/visual` | ✔ | F23 (P2) |
| `GET /api/public/geohazard/my-location` | – | F03, F04 |
| `GET /api/public/geohazard/map-layer/wms` (GetMap, GetLegendGraphic) | – | F26 (langsung dari frontend) |
| `GET /api/public/geohazard/map-layer/wms` (GetFeatureInfo, JSON) | – | F06 (poligon `ga_rek` per gunung), F03 (keterangan zona di titik) — lewat backend, cache 24 jam |
| `GET /api/public/cap/feed` | – | F04 (deteksi VONA/VEN baru cepat) |

### 9.2 Jadwal polling dan anggaran harian (produksi/staging)

| Endpoint | Interval | Panggilan/hari |
|---|---|---|
| `volcano/list/status-date` | 5 menit | 288 |
| `volcano/var` | 10 menit | 144 |
| `volcano/ven/latest` | 2 menit | 720 |
| `volcano/vona/latest` | 2 menit | 720 |
| `earthquake-tsunami/latest` | 2 menit | 720 |
| `ground-movement/latest` | 5 menit | 288 |
| `press-release` | 30 menit | 48 |
| `geohazard-dashboard/rektek` + `statistics` | 30 menit | 96 |
| `volcano/list` | 24 jam | 1 |
| Wilayah (provinsi, kab/kota, kecamatan demo) | sekali, cache 7 hari | ~40 |
| Detail item baru (VAR/VEN/VONA/gempa/GT) | saat ada item baru | ~50 |
| `volcano/visual` (P2) | 10 menit | 144 |
| **Total** | | **≈ 3.260** (65% dari 5.000) |

Puncak per menit < 10 panggilan (jauh di bawah 60). Sisa ±1.700/hari untuk uji di staging. `cap/feed` dan `my-location` tidak memakai token tetapi tetap di-cache (feed 60 detik, lokasi 24 jam per titik bulat).

### 9.4 Layer WMS resmi (jawaban panitia, 11 Des 2026)
- URL: `https://vsi.esdm.go.id/data/api/public/geohazard/map-layer/wms` — publik, tanpa token.
- Layanan aktif: **GetMap, GetFeatureInfo, GetLegendGraphic**. GetCapabilities, nama layer tanpa workspace, dan layer di luar daftar → 403.
- Parameter wajib GetMap: `version=1.1.1`, `srs`, `tiled=true`, bbox sejajar grid tile.
- Daftar layer (workspace `pmbgi`, dipakai sebagai `pmbgi:<nama>`):
  `KRB_GA_2023_KSP`, `ga_rek`, `zkgt_indonesia`, `krb_gempa_bumi_indonesia`, `krb_tsunami_indonesia`, `peta_potensi_tsunami_indonesia`, `prakiraan_{tahun}_{bulan}`.
- Tidak ada batas per kredensial, **tetapi**: wajib cache, jangan polling, jangan tarik tile massal. Penyalahgunaan dapat diblokir per IP publik oleh CSIRT ESDM, di luar kendali PVMBG. Karena seluruh tim dan server staging bisa berbagi IP, satu orang yang ceroboh bisa memblokir semua.

### 9.3 Aturan untuk anggota tim
1. **Jangan pernah** menaruh kredensial MAGMA di laptop masing-masing kecuali Samuel (pemegang staging).
2. Pengembangan lokal: `MAGMA_MODE=fixture`.
3. Butuh data asli? Panggil **backend staging** kita (`https://<staging>/api/...`), bukan MAGMA.
4. Jangan menjalankan skrip loop yang memanggil API, termasuk endpoint tanpa token dan WMS.
5. Jangan menulis skrip yang mengunduh tile WMS untuk wilayah luas (risiko blokir IP oleh CSIRT ESDM).

---

## 10. Model data

PostgreSQL 16 + PostGIS. Geometri SRID 4326. Kolom sensitif dienkripsi di aplikasi (Fernet dari `cryptography`, Apache-2/BSD) dengan kunci di env.

```sql
-- Fondasi
users(id uuid pk, username text unique, password_hash text, role text check (role in ('admin','bpbd','desa','posko','pengamat')),
      region_scope text[] /* id kab/kota atau kecamatan yang boleh diakses */, failed_logins int, locked_until timestamptz, created_at timestamptz)

regions(id text pk /* id dari API wilayah */, level text check (level in ('province','city','district')),
        parent_id text, name text, ref_point geometry(Point,4326) null, fetched_at timestamptz)

magma_cache(endpoint text, cache_key text, payload jsonb, payload_hash text, fetched_at timestamptz,
            source_updated_at timestamptz null, primary key(endpoint, cache_key))

magma_token(id int pk default 1, token_enc bytea, logged_in_at timestamptz, days_remaining int)

quota_usage(day date, endpoint text, count int, primary key(day, endpoint))

hazard_points(lat_r numeric(6,3), lng_r numeric(6,3), payload jsonb, fetched_at timestamptz, primary key(lat_r,lng_r))

-- Kabar
alerts(id uuid pk, source_type text check (source_type in ('VAR','VEN','VONA','EQ','GM','LAPSUS')),
       source_id text, volcano_code text null, title text, text_verbatim text, source_issued_at timestamptz,
       source_url text, detected_at timestamptz, simulated boolean default false,
       signature bytea, unique(source_type, source_id, simulated))

alert_targets(alert_id uuid fk, region_id text fk, reason text, primary key(alert_id, region_id))

alert_deliveries(id bigserial pk, alert_id uuid fk, channel text check (channel in ('ntfy','sse','mesh','feed')),
                 target text, status text, sent_at timestamptz, ack_at timestamptz null)

transparency_log(seq bigserial pk, alert_id uuid fk, canonical_json text, prev_hash text, hash text, created_at timestamptz)

-- Zona dan evakuasi
hazard_zones(id uuid pk, volcano_code text null, kind text check (kind in ('official_rek','radius','sector','manual')),
             official_props jsonb null /* properti ga_rek: REKOM, RADUM, TIM, THNREK, ... */,
             geom geometry(MultiPolygon,4326), source_alert_id uuid null, source_sentence text,
             status text check (status in ('draf','disetujui','ditolak','kedaluwarsa')),
             created_by uuid, approved_by uuid null, created_at timestamptz, approved_at timestamptz null)

road_blocks(id uuid pk, geom geometry(LineString,4326), source text check (source in ('operator','mesh')),
            status text check (status in ('perlu_verifikasi','disetujui','ditolak','dibuka')), note text,
            created_at timestamptz, approved_by uuid null)

shelters(id uuid pk, name text, region_id text fk, geom geometry(Point,4326), capacity int,
         facilities jsonb, is_assembly_point boolean default false)

households(id uuid pk, qr_code text unique /* acak, bukan NIK */, head_name_enc bytea, region_id text fk,
           desa text, dusun text /* sintetis, untuk F27 */,
           geom geometry(Point,4326) /* sintetis */, members int, searchable boolean default false,
           self_evacuated_at timestamptz null /* F27: ditandai mengungsi mandiri */)

vulnerable_persons(id uuid pk, household_id uuid fk, name_enc bytea, category text check
                   (category in ('lansia','disabilitas','ibu_hamil','balita','sakit')), priority int,
                   needs_wheelchair boolean, picked_up_at timestamptz null)

checkins(id uuid pk, household_id uuid fk, shelter_id uuid fk, people int, composition jsonb,
         checked_in_at timestamptz, checked_out_at timestamptz null, by_user uuid)

vehicles(id uuid pk, name text, region_id text, geom geometry(Point,4326), seats int, wheelchair boolean, status text)

pickup_plans(id uuid pk, created_at timestamptz, created_by uuid, solver_ms int, plan jsonb)

-- Absen Evakuasi (F27). Status KK dihitung saat dibaca dari households + checkins + shelters.
evac_episodes(id uuid pk, volcano_code text, geom geometry(MultiPolygon,4326) /* gabungan zona aktif */,
              zone_ids uuid[], zone_label text, recommendation_text text /* verbatim */, source_alert_id uuid null,
              source_issued_at timestamptz, prev_episode_id uuid null, started_at timestamptz,
              closed_at timestamptz null, simulated boolean default false)

-- Mesh
mesh_nodes(id text pk /* id Meshtastic */, name text, region_id text, geom geometry(Point,4326),
           last_seen timestamptz, battery int null)

mesh_reports(id uuid pk, node_id text fk, code int, people int null, geom geometry(Point,4326) null,
             raw text, received_at timestamptz, handled_by uuid null)

-- Simulasi
sim_events(id uuid pk, scenario text, payload jsonb, inject_at timestamptz, injected boolean)

-- Pemulihan (P1/P2)
damage_reports(id uuid pk, geom geometry(Point,4326), photo_path text, suggested_category text null,
               verified_category text null, verified_by uuid null, created_at timestamptz)
```

**Migrasi:** Alembic. Setiap perubahan skema = satu file migrasi, dibuat oleh pemilik modulnya.

---

## 11. Kontrak API internal

Semua respons JSON memakai amplop:
```json
{
  "data": {},
  "attribution": {
    "source": "MAGMA Indonesia, PVMBG",
    "fetched_at": "2026-12-11T05:00:00Z",
    "source_updated_at": "2026-12-11T04:00:00Z",
    "stale": false,
    "disclaimer": "Gethok Tular bukan kanal peringatan resmi PVMBG."
  },
  "simulated": false
}
```
`attribution` wajib ada di respons yang memuat data bencana; boleh `null` untuk data non-bencana (mis. daftar pengungsian sintetis).

Error: `{"error": {"code": "string", "message": "string"}}` dengan status HTTP yang sesuai.

### 11.1 Publik (tanpa login)
| Metode & path | Fitur | Keterangan |
|---|---|---|
| `GET /api/public/health` | – | `{status: ok|degraded|stale}` |
| `GET /api/public/volcanoes` | F02 | Daftar gunung + level verbatim + koordinat |
| `GET /api/public/volcanoes/{code}` | F02 | Detail + VAR terbaru + VEN/VONA terbaru |
| `GET /api/public/location-check?lat=&lng=` | F03 | Hasil `my-location` + alert relevan; koordinat dibulatkan |
| `GET /api/public/regions/provinces` · `/{id}/cities` · `/cities/{id}/districts` | F03/F05 | Dari cache |
| `GET /api/public/alerts?region_id=&limit=` | F04 | Alert untuk kecamatan |
| `GET /api/public/alerts/{id}` | F04 | Detail verbatim |
| `GET /api/public/stream?region_id=` | F05/F07 | SSE: `alert`, `route_update`, `shelter_update` |
| `GET /api/public/subscribe/{region_id}` | F05 | Topik ntfy + URL + QR (PNG) |
| `GET /api/public/shelters?region_id=` | F08 | Nama, lokasi, okupansi (tanpa data pribadi) |
| `GET /api/public/route?from=lat,lng&to=shelter_id|auto&mode=foot|motor|car` | F07 | GeoJSON rute + label usulan |
| `GET /api/public/zones?region_id=` | F06 | Hanya zona `disetujui` + label turunan |
| `POST /api/public/verify` body `{text?: string, code?: string}` | F15 | Hasil ✅/⚠️/❌ |
| `GET /api/public/log?after_seq=` | F15 | Rantai log transparansi |
| `GET /api/public/keys` | F15 | Kunci publik Ed25519 |
| `GET /api/public/feeds/{region_id}.rss|.geojson|.cap.xml` | F16 | Feed |
| `GET /api/public/family-search?name=&region_id=` | F19 | Rate limit ketat |

### 11.2 Operator (JWT + peran)
| Metode & path | Peran | Fitur |
|---|---|---|
| `POST /api/auth/login` · `POST /api/auth/refresh` · `POST /api/auth/logout` | – | F11 |
| `GET /api/ops/me` | semua | F11 |
| `GET /api/ops/dashboard/summary` | bpbd, admin | F10 |
| `GET /api/ops/quota` | admin | F01 |
| `GET /api/ops/zones?status=` · `POST /api/ops/zones` · `POST /api/ops/zones/{id}/approve` · `/reject` | bpbd, admin (approve); desa (create draf) | F06 |
| `POST /api/ops/zones/suggest?alert_id=` | bpbd, admin | F06: jalankan parser |
| `GET/POST /api/ops/road-blocks` · `POST /api/ops/road-blocks/{id}/approve` | bpbd, admin | F07/F14 |
| `GET/POST /api/ops/shelters` | bpbd, admin | F08 |
| `POST /api/ops/checkins` · `POST /api/ops/checkins/{id}/checkout` | posko, bpbd | F08 |
| `GET /api/ops/vulnerable?region_id=` · `POST /api/ops/vulnerable` | desa, bpbd | F09 |
| `POST /api/ops/pickups/plan` · `POST /api/ops/pickups/{person_id}/done` | desa, bpbd | F09 |
| `GET /api/ops/evac-progress?volcano_code=` | desa, bpbd, admin | F27: episode aktif, ringkasan, progres per dusun, pengungsian harus dikosongkan |
| `GET /api/ops/evac-progress/{episode_id}/households?dusun=&status=` | desa, bpbd | F27: daftar KK (nama hanya untuk peran ini) |
| `POST /api/ops/households/{id}/self-evacuated` | desa, bpbd | F27: tandai mengungsi mandiri |
| `GET /api/ops/evac-progress/{episode_id}/report.md` | bpbd, admin | F27: Laporan Pelaksanaan Rekomendasi |
| `POST /api/ops/announce` body `{alert_id, node_group, confirm: true}` | desa, bpbd | F13 |
| `GET /api/ops/mesh/nodes` · `GET /api/ops/mesh/reports` | desa, bpbd | F13/F14 |
| `GET /api/ops/announcement-script?alert_id=&region_id=` | desa, bpbd | F17 |
| `GET /api/ops/recovery/needs?shelter_id=` | bpbd | F20 |
| ~~`GET /api/ops/reports/evaluation`~~ | – | F21, dilebur ke laporan F27 |
| `POST /api/ops/simulation` body `{enabled, scenario}` | admin | F12 |
| `GET /api/ops/visual/{camera_id}/timelapse` | pengamat, admin | F23 |

Skema request/response lengkap akan tersedia otomatis di `/docs` (OpenAPI FastAPI). **Frontend mulai dengan mock dari tabel ini** sampai endpoint asli siap.

---

## 12. Kontrak MQTT dan mesh

Broker: Mosquitto, TLS port 8883, username/password per klien (backend, gateway). ACL: gateway hanya boleh `subscribe gt/v1/+/down/#` dan `publish gt/v1/+/up/#`.

| Topik | Arah | Payload (JSON) |
|---|---|---|
| `gt/v1/{kec_id}/down/alert` | backend → gateway | `{"alert_id","short_code","mesh_text","node_group","simulated"}` |
| `gt/v1/{kec_id}/down/sound` | backend → gateway | `{"alert_id","node_id","pattern"}` — dikirim saat tombol umumkan di dashboard ditekan |
| `gt/v1/{kec_id}/up/ack` | gateway → backend | `{"alert_id","node_id","rx_at"}` |
| `gt/v1/{kec_id}/up/report` | gateway → backend | `{"node_id","code","people","lat","lng","raw","rx_at"}` |
| `gt/v1/{kec_id}/up/node` | gateway → backend | `{"node_id","battery","last_seen"}` |

Format teks mesh: lihat F13 dan F14. Batas 200 byte; `mesh_text` disusun backend dan diuji panjangnya.

---

## 13. Keamanan dan privasi

| Area | Kontrol |
|---|---|
| Rahasia | `.env` di-gitignore; `.env.example` lengkap tanpa nilai; pre-commit gitleaks; kunci Ed25519, kunci Fernet, kredensial MAGMA hanya di server |
| Transport | HTTPS (Caddy), HSTS; MQTT TLS; tidak ada HTTP polos di demo daring |
| Autentikasi | Argon2id, JWT pendek + refresh httpOnly, lockout, rate limit login |
| Otorisasi | RBAC per endpoint + `region_scope` (operator hanya melihat wilayahnya) |
| Validasi | Pydantic strict untuk semua body/query; batas panjang string; koordinat dalam rentang Indonesia (lat -11..6, lng 95..141) |
| Unggahan | JPEG/PNG/WebP, ≤ 5 MB, cek magic bytes, nama file acak, simpan di luar web root, EXIF di-strip kecuali GPS yang dibutuhkan |
| Rate limit API kita | slowapi: publik 60/menit/IP, verify 20/menit, family-search 10/menit |
| Header | CSP ketat, `X-Content-Type-Options`, `Referrer-Policy`, CORS hanya domain frontend |
| Data pribadi | Data sintetis; kolom nama dienkripsi; endpoint publik tidak pernah mengembalikan nama kecuali family-search dengan persetujuan; log tidak memuat koordinat mentah atau nama |
| Dependensi | `pip-audit`, `npm audit`, hasil di `docs/SECURITY_SCAN.md`; perbaiki semua temuan kritis/tinggi |
| Logging | Log JSON; masking token (`Bearer ****`) |
| Pelaporan kerentanan MAGMA | Kalau tidak sengaja menemukan celah di API MAGMA: **lapor tertutup ke panitia ≤ 1×24 jam**, jangan bahas di grup |

---

## 14. Tumpukan teknologi dan lisensi

Semua komponen di bawah open source. Versi pasti dikunci di `pyproject.toml`/lockfile dan `package-lock.json`, lalu disalin ke `docs/DEPENDENCIES.md` sebelum submit.

### 14.1 Runtime server
| Komponen | Fungsi | Lisensi |
|---|---|---|
| Python 3.12 | Bahasa backend | PSF |
| FastAPI, Starlette, Pydantic | API | MIT / BSD-3 / MIT |
| Uvicorn | ASGI server | BSD-3 |
| SQLAlchemy 2, GeoAlchemy2, Alembic | ORM, migrasi | MIT |
| psycopg 3 | Driver Postgres | LGPL-3 |
| httpx | Klien HTTP ke MAGMA | BSD-3 |
| APScheduler | Penjadwal polling | MIT |
| redis-py (klien ke Valkey) | Cache/lock | MIT |
| PyNaCl | Ed25519 | Apache-2.0 |
| cryptography | Fernet | Apache-2.0 / BSD |
| argon2-cffi | Hash password | MIT |
| PyJWT | JWT | MIT |
| slowapi | Rate limit | MIT |
| Shapely | Geometri zona | BSD-3 |
| OR-Tools | VRP jemput | Apache-2.0 |
| paho-mqtt | Klien MQTT | EPL-2.0 / EDL-1.0 |
| lxml | CAP XML | BSD-3 |
| qrcode | QR topik & kartu | BSD |
| PostgreSQL 16 | DB | PostgreSQL License |
| PostGIS 3 | Spasial | GPL-2.0 |
| Valkey 8 | Cache | BSD-3 |
| Valhalla | Rute | MIT |
| ntfy | Push | Apache-2.0 / GPL-2.0 |
| Eclipse Mosquitto | MQTT | EPL-2.0 / EDL-1.0 |
| Caddy | TLS + reverse proxy | Apache-2.0 |
| Docker Engine / Podman | Kontainer runtime | Apache-2.0 |

> Catatan: **Redis** versi baru berlisensi RSAL/SSPL/AGPL; kita pakai **Valkey** (BSD-3) supaya tidak ada perdebatan. **Docker Desktop** proprietary, tetapi hanya alat bantu pengembangan; runtime produksi memakai Docker Engine atau Podman.

### 14.2 Frontend
| Komponen | Fungsi | Lisensi |
|---|---|---|
| React 18, React DOM | UI | MIT |
| Vite | Build | MIT |
| TypeScript | Bahasa | Apache-2.0 |
| MapLibre GL JS | Peta | BSD-3 |
| TanStack Query | Data fetching | MIT |
| React Router | Routing | MIT |
| Tailwind CSS | Gaya | MIT |
| vite-plugin-pwa | PWA | MIT |
| terra-draw (atau maplibre-gl-draw) | Gambar zona | MIT |
| html5-qrcode | Pindai QR check-in | Apache-2.0 |

Data peta: **OpenStreetMap** (ODbL). Tile: untuk demo boleh tile publik OSM dengan pemakaian ringan dan atribusi; rencana produksi: tile self-host (mis. Protomaps/PMTiles, BSD-3).

### 14.3 IoT
| Komponen | Fungsi | Lisensi |
|---|---|---|
| Meshtastic firmware | Mesh LoRa | GPL-3.0 |
| meshtastic (Python) | Gateway | GPL-3.0 |
| Arduino-ESP32 core | Cadangan firmware | LGPL-2.1 |
| PubSubClient | MQTT di ESP32 (cadangan) | MIT |
| U8g2 | OLED | BSD-2 |
| PlatformIO Core | Alat build (dev tool) | Apache-2.0 |

**Perangkat keras (perkiraan):** 3× Heltec WiFi LoRa 32 V3 (atau setara ESP32 + SX1262, pita 920–923 MHz), 2× buzzer aktif, 2× modul relay 1 kanal (simulasi pengeras suara), 2× push button, kabel USB-C, powerbank.

### 14.4 Bonus (P2)
| Komponen | Fungsi | Lisensi |
|---|---|---|
| Mesa | Simulasi agen | Apache-2.0 |
| OSMnx, NetworkX | Graf jalan | MIT / BSD-3 |
| OpenCV | Deteksi perubahan frame | Apache-2.0 |
| PyTorch (opsional) | Autoencoder | BSD-3 |
| open_clip | Zero-shot kerusakan | MIT (cek lisensi bobot yang dipilih) |
| eSpeak NG | TTS naskah | GPL-3.0 |

### 14.5 Alat pengembangan (tidak wajib open source)
Editor/IDE, Docker Desktop, Postman, asisten AI, OS. Tetap dicatat di AI_USAGE bila asisten AI.

**Aturan menambah dependensi:** cek lisensi di repo resminya → kalau lisensi tidak jelas atau proprietary, **jangan dipakai** → tambahkan baris ke `docs/DEPENDENCIES.md` di PR yang sama.

---

## 15. Pembagian kerja 3 orang

Pembagian dibuat supaya **tiga orang bisa bekerja paralel tanpa saling menunggu**: kontrak API (Bagian 11) dan MQTT (Bagian 12) sudah dikunci, jadi frontend bisa mulai dengan mock dan backend bisa mulai dengan fixture.

### 15.1 Peran

| | **Samuel (Ketua)** | **William** | **Faris** |
|---|---|---|---|
| GitHub | `@ayamedayoo` | `@williamorln` | `@Ambaturizz` |
| Peran | Platform, data MAGMA, keamanan, submission | Frontend, UX, peta, video | Evakuasi, optimasi, IoT |
| Folder milik | `backend/app/{core,magma,alerts,auth,recovery}`, `infra/`, `docs/` | `frontend/` | `backend/app/{evac,mesh}`, `iot/` |
| Fitur P0 | F01, F04, F05, F11, F12 (API), F02/F03 (API), **F27 (API)** | F02, F03, F10, F12 (watermark), F26, UI F06, UI F08, **UI F27** | F06 (logika), F07, F08 (API), F09 |
| Fitur P1 | F15 (API), F16, F17, F20 | F15 (UI), F17 (UI), F18, F19 (UI) | F13, F14, F19 (API) |
| Fitur P2 | F23 | Audio naskah (UI) | F22, F24, F25 |
| Tanggung jawab tambahan | Satu-satunya pemegang kredensial MAGMA; deploy staging HTTPS; review PR backend Faris; komunikasi panitia; dokumen submission | Komponen `SourceBadge` & watermark wajib dipakai di semua halaman; screenshot semua halaman untuk cek atribusi; **video demo** | Beli/siapkan perangkat Jumat pagi; dokumentasi wiring & frekuensi; review PR backend Samuel |
| Reviewer PR-nya | Faris | Samuel | Samuel |

> **Asumsi keahlian:** Samuel nyaman dengan Python/backend, William dengan React, Faris dengan Python + elektronika. Kalau tidak sesuai, tukar peran pada stand-up pertama dan perbarui tabel ini.

### 15.2 Titik serah-terima (handoff) antar orang

| Kapan | Dari → Ke | Yang diserahkan |
|---|---|---|
| Jumat 12.00 | Samuel → semua | Skeleton backend jalan di Docker Compose, `MAGMA_MODE=fixture`, `/api/public/volcanoes` mengembalikan data fixture |
| Jumat 12.00 | Faris → William | Contoh respons `/api/public/route` dan `/api/public/shelters` (JSON statis) |
| Jumat 18.00 | Faris → semua | Keputusan: LoRa tersedia atau pakai cadangan WiFi |
| Jumat 21.00 | Samuel → William | Endpoint F02/F03 asli di staging |
| Sabtu 12.00 | Samuel → Faris | Tabel `alerts` + event "alert baru" (untuk F13) |
| Sabtu 12.00 | Faris → William | Endpoint F07/F08/F09 asli |
| Sabtu 20.00 | Semua | **Integrasi penuh + keputusan potong lingkup** |
| Minggu 12.00 | Semua → William | Fitur dibekukan (*feature freeze*), mulai rekam video |
| Minggu 18.00 | Semua → Samuel | Semua PR digabung, dokumen lengkap |

### 15.3 Ritual tim
- **Stand-up 15 menit** pukul 08.00, 13.00, 20.00: kemarin/tadi apa, berikutnya apa, ada hambatan apa.
- Hambatan > 30 menit → tulis di grup dengan tag orang yang bisa bantu.
- Semua keputusan desain dicatat sebagai komentar di issue terkait atau PR ke PRD.

---

## 16. Jadwal eksekusi per jam

### Kamis 10 Desember (malam) — Hari 0
| Jam | Samuel | William | Faris |
|---|---|---|---|
| 20.00–21.00 | Repo, PRD, issue (selesai) | Baca PRD, setup Node 20 | Baca PRD, cek stok papan LoRa di toko daring |
| 21.00–23.00 | Kirim 3 pertanyaan ke panitia (Bagian 22) | Setup Vite + Tailwind + MapLibre (PR pertama) | Pesan perangkat (instan/same-day), setup Python + OR-Tools |

### Jumat 11 Desember — Hari 1: fondasi
| Jam | Samuel | William | Faris |
|---|---|---|---|
| 08.00 | Stand-up | Stand-up | Stand-up |
| 08.00–12.00 | Skeleton FastAPI, Docker Compose (Postgres/PostGIS, Valkey), config, F01 mode fixture | Layout PWA, routing halaman, `SourceBadge`, `SimulationWatermark`, peta dasar | Ekstrak OSM wilayah demo + Valhalla di Docker; uji rute dasar |
| 12.00 | **Handoff skeleton backend** | | **Handoff JSON contoh rute/shelter** |
| 13.00–17.00 | F11 auth + RBAC, migrasi awal, seed data sintetis | F02 halaman status + detail gunung (mock → API); F26 panel layer WMS + legenda | F06 ambil poligon `ga_rek` via GetFeatureInfo + cache; parser pembanding VAR + unit test |
| 17.00–20.00 | F01 mode live (begitu kredensial ada), deploy staging HTTPS | F03 cek lokasi (geolocation + pilih wilayah) | Ambil/flash perangkat Meshtastic; uji 2 node saling kirim |
| 18.00 | | | **Keputusan LoRa vs cadangan** |
| 20.00 | Stand-up | Stand-up | Stand-up |
| 20.00–23.00 | F04 pencocok (fixture) | Halaman login + kerangka dashboard F10 | F07 exclude_polygons + rute keluar dari zona |

### Sabtu 12 Desember — Hari 2: fitur inti
| Jam | Samuel | William | Faris |
|---|---|---|---|
| 08.00–12.00 | F05 ntfy + SSE; F12 simulasi | F10 dashboard: kartu, peta, panel alert | F08 API pengungsian + check-in + okupansi |
| 12.00 | **Handoff alerts → Faris** | | **Handoff F07/F08/F09** |
| 13.00–17.00 | F15 signer + log transparansi | UI F06 gambar & setujui zona; UI F08 check-in QR | F09 VRP OR-Tools + matriks Valhalla |
| 17.00–20.00 | F16 feed RSS/GeoJSON/CAP | Halaman rute warga + SSE update | F13 mesh-gateway MQTT ↔ Meshtastic |
| **20.00** | **INTEGRASI PENUH + keputusan potong lingkup** | | |
| 20.00–23.00 | F17 naskah, F20 logistik | UI F15 `/cek`, F18 arah abu | F14 lapor balik |

### Minggu 13 Desember — Hari 3: integrasi, polish, submit
| Jam | Samuel | William | Faris |
|---|---|---|---|
| 08.00–10.00 | Uji E2E skenario demo bersama | Uji E2E | Uji E2E |
| 10.00–12.00 | Perbaikan bug P0; F21 kalau sempat | Perbaikan UI; cek atribusi semua halaman (screenshot) | Perbaikan bug; dokumentasi IoT |
| **12.00** | **FEATURE FREEZE** | | |
| 12.00–15.00 | `pip-audit`/`npm audit`, perbaiki; gitleaks seluruh riwayat | Rekam video demo (Bagian 19) | Bantu rekam (perangkat fisik), foto perangkat |
| 15.00–18.00 | README, DEPENDENCIES, AI_USAGE, SECURITY_SCAN, API_USAGE | Edit video, ekspor | Lengkapi DEPENDENCIES bagian IoT |
| 18.00–20.00 | Gabung semua PR, tag `v1.0.0`, uji instalasi bersih dari README | Unggah video | Uji instalasi bersih (orang kedua) |
| **21.00** | **SUBMIT** (repo + folder `.git` + video + dokumen) | | |
| 21.00–23.59 | Cadangan waktu untuk masalah unggah | | |

---

## 17. Alur kerja Git

**Ingat: juri membaca riwayat Git.** Riwayat yang rapi adalah nilai tambah.

1. **Cabang:** `main` selalu bisa jalan. Kerja di cabang `feat/<area>-<deskripsi>`, `fix/...`, `docs/...`. Contoh: `feat/evac-vrp-solver`.
2. **Commit:** kecil, sering (minimal tiap 1–2 jam kerja), pesan format Conventional Commits berbahasa Indonesia:
   ```
   feat(magma): tambah penghitung kuota harian
   fix(evac): rute tidak lagi mulai di dalam zona
   docs(prd): perbarui jadwal integrasi
   ```
3. **Akun masing-masing:** setiap orang commit dari akun GitHub sendiri dengan `user.name` dan `user.email` (boleh email noreply GitHub) miliknya.
4. **Pull request:** satu fitur/issue per PR, tautkan issue (`Closes #12`), minimal 1 reviewer (Bagian 15.1). PR kecil (< 400 baris) lebih cepat direview.
5. **Merge:** pakai **merge commit** (bukan squash) supaya riwayat tiap commit tetap terlihat. **Dilarang** `git push --force` ke `main` dan dilarang menulis ulang riwayat yang sudah di-push.
6. **Rahasia:** pasang pre-commit gitleaks (`pre-commit install`). Kalau rahasia terlanjur ter-commit: **jangan** coba hapus diam-diam; lapor ke Samuel, cabut kredensial (lapor panitia sesuai aturan), lalu ganti.
7. **Tag:** `v0.1.0` (akhir Hari 1), `v0.2.0` (integrasi Hari 2), `v1.0.0` (submit).

---

## 18. Pengujian dan Definition of Done

### 18.1 Pengujian
| Jenis | Alat | Cakupan minimum |
|---|---|---|
| Unit backend | pytest | Token & kuota (F01), pencocok (F04), parser zona (F06), VRP kecil (F09), status KK & selisih zona (F27), signer & log (F15), format pesan mesh (F13) |
| API | pytest + httpx TestClient | 401/403 untuk semua `/api/ops/*`; amplop `attribution` ada di semua respons data bencana |
| Frontend | Vitest + Testing Library | `SourceBadge` (stale vs segar), watermark simulasi |
| Kepatuhan | Skrip `scripts/check_attribution.py` | Membandingkan level di fixture vs respons `/api/public/volcanoes` |
| E2E manual | Checklist di `docs/DEMO.md` | Skenario demo lengkap, dijalankan Minggu 08.00 |
| Keamanan | gitleaks, pip-audit, npm audit | Seluruh riwayat + dependensi |

### 18.2 Definition of Done (berlaku untuk setiap issue)
- [ ] Kriteria penerimaan (AC) di PRD terpenuhi.
- [ ] Ada test untuk logika inti (bukan UI murni).
- [ ] Setiap tampilan data bencana memakai `SourceBadge` / field `attribution`.
- [ ] Tidak ada rahasia di kode; konfigurasi baru ditambahkan ke `.env.example`.
- [ ] Dependensi baru tercatat di `docs/DEPENDENCIES.md` dengan lisensinya.
- [ ] PR direview dan digabung dengan merge commit.
- [ ] Jalan di `docker compose up` dari kondisi bersih.

---

## 19. Skenario demo dan video

**Durasi target: 4–5 menit.** Wilayah demo: satu kecamatan di lereng satu gunung (ditentukan Jumat pagi berdasarkan data fixture dan ketersediaan data OSM; usulan awal: Kec. Cangkringan, Sleman, lereng Merapi).

| Menit | Adegan | Fitur |
|---|---|---|
| 0:00–0:30 | Masalah: kabar resmi ada, tapi tidak sampai; sinyal hilang; evakuasi kacau | – |
| 0:30–1:00 | Data **resmi** hari ini: peta status gunung dari MAGMA, atribusi jelas; warga cek lokasinya | F02, F03 |
| 1:00–1:20 | **Aktifkan Mode Simulasi** (watermark merah terlihat): skenario status naik + VAR baru dengan rekomendasi radius | F12 |
| 1:20–1:50 | HP warga di kecamatan demo menerima push; HP kecamatan lain tidak | F04, F05 |
| 1:50–2:20 | Operator melihat saran zona radius, menyetujuinya → **Absen Evakuasi langsung menampilkan dusun, KK, warga rentan, dan pengungsian yang harus dikosongkan**; menekan "Umumkan ke kentongan" → konfirmasi → **node fisik berbunyi** walau WiFi HP dimatikan | F06, F27, F13 |
| 2:20–2:40 | Warga menerima forward palsu di WhatsApp → `/cek` → ❌; pesan asli → ✅ | F15 |
| 2:40–3:20 | Warga melihat rute ke pengungsian; operator menandai jembatan putus (atau node melapor) → rute berubah | F07, F14 |
| 3:20–3:50 | Jemput prioritas: 3 kendaraan, urutan otomatis; check-in QR di posko → **progres dusun di Absen Evakuasi naik**; pengungsian A penuh → arahkan ke B | F08, F09, F27 |
| 3:50–4:20 | **Laporan Pelaksanaan Rekomendasi**: "rekomendasi radius 7 km dijalankan 94% dalam 3 jam 20 menit" + linimasa dari kabar terbit sampai warga terakhir aman; kebutuhan logistik kalau F20 jadi | F27, F20 |
| 4:20–4:50 | Penutup: semua open source, siklus tertutup, siap diadopsi PVMBG/BPBD; matikan simulasi | – |

**Aturan video:** watermark simulasi harus terlihat setiap kali data simulasi tampil; tidak ada logo instansi; sebut "sumber MAGMA Indonesia, PVMBG" saat menampilkan data resmi.

---

## 20. Checklist submission

- [ ] Repo lengkap **termasuk folder `.git`** (kirim sebagai arsip zip dari folder repo, atau sesuai mekanisme panitia).
- [ ] Aplikasi bisa dijalankan: `docker compose up` + langkah di README; URL demo HTTPS (kalau dideploy).
- [ ] README: nama & deskripsi, masalah, fitur & cara kerja, pemanfaatan API MAGMA, teknologi, instalasi & penggunaan, tautan repo.
- [ ] Video demo.
- [ ] `docs/DEPENDENCIES.md`: nama, versi, sumber, lisensi (backend, frontend, IoT, infra, data).
- [ ] `docs/SECURITY_SCAN.md`: keluaran `pip-audit` dan `npm audit`.
- [ ] `docs/AI_USAGE.md`: asisten AI yang dipakai dan kegunaannya.
- [ ] `docs/API_USAGE.md`: endpoint MAGMA yang dipakai + anggaran kuota.
- [ ] `.env.example` lengkap.
- [ ] gitleaks bersih untuk seluruh riwayat.
- [ ] Semua layar data bencana punya atribusi (bukti: folder screenshot).
- [ ] Simulasi **mati** di build yang disubmit.
- [ ] Dokumen pengalihan hak ekonomi ditandatangani seluruh anggota tim (Peraturan Bagian 9.3).

---

## 21. Risiko dan mitigasi

| # | Risiko | Peluang | Dampak | Mitigasi | Pemilik |
|---|---|---|---|---|---|
| K1 | Kredensial MAGMA terlambat dibagikan | Tinggi | Sedang | Mode fixture sejak awal; endpoint tanpa token sudah bisa dipakai | Samuel |
| K2 | Kuota API habis karena uji coba | Sedang | Tinggi | Satu staging; dev pakai fixture; penghitung kuota + batas 4.500 | Samuel |
| K3 | Papan LoRa tidak datang tepat waktu | Sedang | Sedang | Cadangan ESP32 + WiFi + MQTT; keputusan Jumat 18.00 | Faris |
| K4 | ~~Nama layer KRB tidak diberikan~~ **Selesai 11 Des:** layer diberikan. Risiko baru: zona `ga_rek` lebih lama dari VAR terbaru | Sedang | Sedang | Tampilkan tanggal `TIM` + pembanding VAR (F06) | Faris |
| K13 | IP diblokir CSIRT ESDM karena beban WMS | Rendah | Tinggi | Batas zoom, tanpa prefetch, GetFeatureInfo lewat backend + cache, larangan skrip tile | William, Faris |
| K5 | Valhalla build tile lama/berat | Sedang | Tinggi | Pakai ekstrak provinsi saja; build Kamis malam/Jumat pagi; cadangan GraphHopper | Faris |
| K6 | Lingkup terlalu besar | Tinggi | Tinggi | Prioritas P0/P1/P2 + aturan potong Sabtu 20.00 | Samuel |
| K7 | Data simulasi terlihat seperti data resmi | Rendah | **Diskualifikasi** | Watermark wajib, topik terpisah, test otomatis | William, Samuel |
| K8 | Rahasia bocor ke Git | Rendah | **Pelanggaran** | gitleaks pre-commit, review PR | Semua |
| K9 | Dependensi berlisensi tidak jelas | Sedang | **Tidak diperkenankan** | Aturan menambah dependensi (Bagian 14) | Semua |
| K10 | Salah satu anggota berhalangan | Rendah | Tinggi | Issue jelas + PRD; reviewer silang tahu kode rekannya | Samuel |
| K11 | Deploy HTTPS gagal di hari terakhir | Sedang | Sedang | Deploy staging sejak Jumat malam | Samuel |
| K12 | Status di aplikasi berbeda dengan MAGMA saat dicek juri | Rendah | **Tidak memenuhi syarat** | Tampilkan verbatim, tanda stale, test perbandingan | Samuel |
| K14 | F27 bergantung pada zona (F06) dan check-in (F08); kalau salah satu telat, adegan inti demo hilang | Sedang | Tinggi | Endpoint F27 dibuat lebih dulu di atas data seed (zona 5 km & 7 km + check-in contoh), lalu disambungkan ke F06/F08 asli begitu siap | Samuel |

---

## 22. Pertanyaan terbuka untuk panitia

Dikirim oleh Samuel lewat kanal resmi (bukan berisi detail kerentanan apa pun):

1. ~~Apakah nama layer WMS untuk KRB bisa diberikan?~~ **Terjawab 11 Des** (Bagian 9.4).
2. Field `volcano_advisory` pada respons `my-location`: apa isinya bila terisi (misalnya radius rekomendasi)?
3. Bolehkah frame CCTV dari endpoint Visual disimpan sementara (maks. 72 jam, tidak dipublikasikan) untuk fitur time-lapse dan deteksi perubahan visual khusus petugas?
4. Apakah perlu meterai (fisik/e-meterai) pada NDA yang dikirim?
5. Bagaimana mekanisme pengumpulan folder `.git` (zip repo atau tautan repository)?

---

## 23. Lampiran

### Lampiran A — Whitelist endpoint MAGMA
```
POST /api/login/stakeholder
GET  /api/v2/press-release
GET  /api/v2/press-release/{route}
GET  /api/v2/volcano/list
GET  /api/v2/volcano/list/status
GET  /api/v2/volcano/list/status-date
GET  /api/v2/home/esdm
GET  /api/v2/volcano/var
GET  /api/v2/volcano/var/{code}
GET  /api/v2/volcano/var/{code}/{noticenumber}
GET  /api/v2/volcano/var/filter
GET  /api/v2/volcano/ven
GET  /api/v2/volcano/ven/{id}
GET  /api/v2/volcano/ven/latest
GET  /api/v2/volcano/ven/filter
GET  /api/v2/volcano/vona
GET  /api/v2/volcano/vona/{uuid}
GET  /api/v2/volcano/vona/latest
GET  /api/v2/volcano/vona/filter
GET  /api/v2/volcano/visual
GET  /api/v2/volcano/visual/{id}/detail
GET  /api/v2/volcano/helicorder
GET  /api/v2/volcano/helicorder/{scnl}/detail
GET  /api/v2/ground-movement
GET  /api/v2/ground-movement/{id}
GET  /api/v2/ground-movement/latest
GET  /api/v2/earthquake-tsunami
GET  /api/v2/earthquake-tsunami/{id}
GET  /api/v2/earthquake-tsunami/latest
GET  /api/v2/geohazard-dashboard/rektek
GET  /api/v2/geohazard-dashboard/statistics
GET  /api/v2/area/provinces
GET  /api/v2/area/provinces/{province_id}/cities
GET  /api/v2/area/cities/{city_id}/districts
GET  /api/public/geohazard/my-location
GET  /api/public/geohazard/map-layer/wms    (GetMap, GetFeatureInfo, GetLegendGraphic; hanya layer pmbgi resmi, Bagian 9.4)
GET  /api/public/geohazard/map-layer/layers
GET  /api/public/cap/vona/{noticeNumber}
GET  /api/public/cap/vona/latest/{smithsonianId}
GET  /api/public/cap/ven/{uuid}
GET  /api/public/cap/feed
```

### Lampiran B — Contoh respons `my-location` (diuji 10 Des 2026, titik Magelang)
```json
{"success":true,"data":{"provinsi":"JAWA TENGAH","kab_kota":"MAGELANG",
 "volcano":{"namobj":"MERAPI","remark":"sering terlanda aliran awan panas, aliran lava, guguran batu pijar, gas beracun, dan lontaran batu pijar","indga":3},
 "volcano_advisory":null,
 "ground_movement":{"unsur":"Tinggi","wilayah":"Jawa Tengah"},
 "earthquake":{"kelas":"Kawasan Rawan Bencana Gempabumi Rendah","namobj":"Kawasan berpotensi terlanda goncangan gempabumi dengan skala intensitas antara V-VI MMI (Modified Mercally Intensity)."},
 "tsunami":null}}
```
(dipangkas)

### Lampiran C — Matriks izin peran
| Aksi | admin | bpbd | desa | posko | pengamat | publik |
|---|---|---|---|---|---|---|
| Lihat status, alert, rute, pengungsian (tanpa nama) | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| Buat zona draf | ✔ | ✔ | ✔ | | | |
| Setujui/tolak zona | ✔ | ✔ | | | | |
| Tandai/setujui jalan putus | ✔ | ✔ | buat | | | |
| Kelola pengungsian | ✔ | ✔ | | | | |
| Check-in/out | ✔ | ✔ | | ✔ | | |
| Lihat & kelola warga rentan (wilayahnya) | ✔ | ✔ | ✔ | | | |
| Rencana jemput | ✔ | ✔ | ✔ | | | |
| Lihat Absen Evakuasi (wilayahnya), tandai mengungsi mandiri | ✔ | ✔ | ✔ | | | |
| Laporan Pelaksanaan Rekomendasi | ✔ | ✔ | | | | |
| Umumkan ke kentongan | ✔ | ✔ | ✔ | | | |
| Kebutuhan logistik, laporan evaluasi | ✔ | ✔ | | | | |
| Mode simulasi, kuota, akun | ✔ | | | | | |
| Time-lapse CCTV (P2) | ✔ | | | | ✔ | |

### Lampiran D — Glosarium
- **VAR**: Volcano Activity Report, laporan aktivitas berkala gunung api.
- **VEN**: Volcano Eruption Notice, laporan kejadian letusan.
- **VONA**: Volcano Observatory Notice for Aviation, peringatan abu untuk penerbangan.
- **KRB**: Kawasan Rawan Bencana.
- **CAP**: Common Alerting Protocol v1.2.
- **VRP/CVRP**: (Capacitated) Vehicle Routing Problem.
- **Mesh**: jaringan tempat setiap node ikut meneruskan pesan.
- **Stale**: data cache yang sudah melewati batas kesegaran.
