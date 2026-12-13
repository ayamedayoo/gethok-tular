# Gethok Tular: Penerus Kabar Resmi Gunung Api Berlapis Berbasis API MAGMA, Jaringan LoRa Mesh, dan Kanal Suara Desa untuk Peringatan Dini sampai Pemulihan di Tingkat Kecamatan

Dokumentasi teknis untuk MAGMA API Hackathon 2026
Tim: William, Samuel (ketua), dan Faris
Repositori: https://github.com/ayamedayoo/gethok-tular · Demo publik (data contoh): https://ayamedayoo.github.io/gethok-tular/

> Gethok Tular bukan kanal peringatan resmi PVMBG. Status dan rekomendasi yang ditampilkan pada mode live diteruskan apa adanya dari MAGMA Indonesia, PVMBG. Demo publik di GitHub Pages memakai data contoh.

---

## Abstrak

Indonesia memiliki 127 gunung api aktif dan 69 di antaranya dipantau terus-menerus oleh Badan Geologi, sedangkan lebih dari 5 juta penduduk tinggal di kawasan rawan bencana gunung api menurut Badan Geologi pada 2018. Erupsi Semeru pada 4 Desember 2021 yang menewaskan 51 orang menunjukkan bahwa informasi yang sudah diterbitkan lembaga resmi belum tentu sampai ke warga di lereng, terutama di desa yang sinyal selulernya lemah atau padam. Karya ini merancang Gethok Tular, sistem lima lapis yang mengambil laporan resmi dari API MAGMA, menormalkan dan menandatanganinya secara digital, mencocokkannya dengan kecamatan terdampak, lalu meneruskannya tanpa mengubah teks rekomendasi melalui notifikasi ntfy, SMS, WhatsApp, papan videotron desa, node kentongan LoRa mesh, serta pengumuman suara untuk pengeras suara masjid. Lapis kelima membantu Badan Penanggulangan Bencana Daerah (BPBD) dan perangkat desa mengatur rute evakuasi, penjemputan warga rentan, okupansi pengungsian, dan kebutuhan logistik. Pengujian dilakukan dengan uji otomatis, data warga sintetis, dan satu putaran uji langsung terhadap API MAGMA pada 13 Desember 2026. Uji langsung membaca 69 gunung api (42 Level I, 24 Level II, dan 3 Level III), seluruh enam jenis polling berhasil dalam batas kuota lokal 50 panggilan per menit dan 4.500 per hari, dan tile peta resmi yang semula 5,8 detik turun menjadi 0,007 detik setelah tersimpan di cache. Seluruh 100 uji frontend dan uji backend lulus. Jeda kirim per kanal dan konfirmasi kentongan sudah terukur oleh sistem tetapi baru diisi data simulasi, sehingga keandalan pada kejadian nyata masih perlu dibuktikan melalui uji coba bersama BPBD.

**Kata kunci:** gunung api; peringatan dini; API MAGMA; LoRa mesh; evakuasi berbasis kecamatan

---

## 1. Pendahuluan

### 1.1 Latar Belakang

Indonesia menghadapi ancaman gunung api dalam skala yang jarang dimiliki negara lain, karena dari sekitar 500 gunung api terdapat 127 yang berstatus aktif dan 69 di antaranya dipantau secara waktu nyata dari 74 pos pengamatan menurut Pusat Vulkanologi dan Mitigasi Bencana Geologi (PVMBG) pada Desember 2025 (CNN Indonesia, 2025). Angka 69 itu sama dengan jumlah gunung api yang dikembalikan endpoint daftar gunung api MAGMA pada uji langsung tim tanggal 13 Desember 2026, dengan sebaran 42 gunung pada Level I (Normal), 24 pada Level II (Waspada), dan 3 pada Level III (Siaga), yaitu Awu, Merapi, dan Semeru. Ancaman tersebut menyentuh banyak orang, karena Kepala Badan Geologi pada 2018 menyatakan lebih dari 5 juta penduduk Indonesia berada di kawasan rawan bencana (KRB) gunung api (Kementerian ESDM, 2018), sedangkan pada akhir 2025 PVMBG memperkirakan sekitar 15 juta orang tinggal di sekitar gunung api yang berstatus Waspada atau Siaga (CNN Indonesia, 2025).

Pengalaman Merapi 2010 memperlihatkan bahwa prakiraan yang tepat dapat menyelamatkan banyak nyawa tetapi tetap menyisakan korban ketika evakuasi tidak menjangkau semua warga. Data Badan Nasional Penanggulangan Bencana (BNPB) yang dikutip Surono dkk. (2012) mencatat 367 orang meninggal, 277 orang luka, dan 410.388 orang mengungsi, sedangkan prakiraan PVMBG dan evakuasi yang cepat diperkirakan menyelamatkan 10.000–20.000 jiwa. Surono dkk. (2012) juga mencatat bahwa banyak korban meninggal di Desa Bronggang yang evakuasinya belum berjalan, serta menegaskan bahwa PVMBG hanya memberi rekomendasi, sedangkan perintah evakuasi berada di tangan BNPB dan pemerintah daerah. Pembagian peran ini berarti informasi resmi harus berpindah tangan beberapa kali sebelum sampai ke rumah warga, dan setiap perpindahan menambah jeda.

Erupsi Semeru pada 4 Desember 2021 menjadi wajah paling jelas dari masalah jarak terakhir tersebut. Hingga 22 Desember 2021 BNPB mencatat 51 orang meninggal (Setiawan, 2021), sedangkan Reuters melaporkan bahwa tidak satu pun dari delapan warga Curah Kobokan yang diwawancarai mengaku menerima peringatan sebelum awan panas guguran turun (Lamb dkk., 2021). Laporan yang sama memuat pernyataan Badan Geologi bahwa pesan sudah dikirim ke pejabat setempat, sehingga persoalannya terletak pada penerusan pesan dari instansi ke warga, bukan pada ketiadaan data pemantauan [PERLU VERIFIKASI: kutipan BPBD Jawa Timur dalam laporan Reuters baru terbaca dari cuplikan pencarian].

Hambatan penerusan itu bertambah ketika jaringan seluler lemah atau padam. Asosiasi Penyelenggara Jasa Internet Indonesia (APJII) mencatat penetrasi internet nasional 79,5% pada 2024 (Kristianti, 2024), sehingga sekitar seperlima penduduk belum terhubung, sedangkan Badan Aksesibilitas Telekomunikasi dan Informasi (BAKTI) Komdigi menyebut sekitar 2.121 desa masih *blank spot* tanpa cakupan 4G sama sekali pada Desember 2025 (detikFinance, 2025). Desa di lereng gunung juga menghadapi risiko BTS padam karena abu, listrik putus, atau lonjakan lalu lintas saat krisis [PERLU DATA: angka BTS yang padam pada erupsi tertentu belum ditemukan dari sumber resmi]. Pada saat yang sama, kentongan, pengeras suara masjid, dan grup WhatsApp warga tetap menjadi saluran yang dipercaya, tetapi saluran ini menerima kabar dari mulut ke mulut tanpa cara memeriksa apakah teksnya masih sama dengan rekomendasi resmi.

Peluang untuk menutup celah itu terbuka sejak PVMBG menyediakan API MAGMA bagi pihak luar, karena data status, laporan aktivitas (VAR), kejadian letusan (VEN), peringatan abu penerbangan (VONA), gempa bumi, gerakan tanah, laporan khusus, serta layanan geospasial zona bahaya dapat dibaca langsung oleh mesin. Kerangka Sendai menetapkan target perluasan akses masyarakat terhadap sistem peringatan dini multibahaya hingga 2030 (UNDRR, 2015), sedangkan inisiatif *Early Warnings for All* menargetkan setiap orang terlindungi oleh peringatan dini pada akhir 2027 (WMO, t.t.). Karya ini menempatkan Gethok Tular sebagai penghubung jarak terakhir antara kabar resmi MAGMA dan warga satu kecamatan, sehingga informasi PVMBG sampai melalui beberapa kanal sekaligus, dapat diperiksa keasliannya, dan langsung tersambung dengan pekerjaan evakuasi BPBD.

### 1.2 Kajian Terdahulu dan Celah

Aplikasi MAGMA Indonesia (Multiplatform Application for Geohazard Mitigation and Assessment in Indonesia) sudah menyajikan informasi bahaya geologi beserta rekomendasinya hampir waktu nyata dan dikembangkan mandiri oleh Badan Geologi (Kementerian ESDM, 2017), tetapi warga perlu membuka aplikasi atau situs untuk mengetahui pembaruan dan pesan tidak dipilah per kecamatan. InaRISK milik BNPB, yang diluncurkan pada 10 November 2016, memetakan bahaya, kapasitas, kerentanan, dan risiko per wilayah serta tersedia sebagai aplikasi inaRISK Personal (Pertiwi, 2025), tetapi fungsinya lebih dekat pada perencanaan risiko daripada penerusan kabar kejadian. Aplikasi peringatan gempa dan cuaca BMKG mengirim notifikasi ke ponsel pintar, tetapi tidak menangani laporan gunung api PVMBG dan tetap bergantung pada internet. Grup WhatsApp, pengeras suara masjid, dan kentongan menjangkau warga yang tidak memakai aplikasi, tetapi isi pesannya mudah berubah ketika diteruskan dan tidak ada catatan siapa yang sudah menerima.

Celahnya terletak pada keterpisahan pendekatan tersebut, karena kanal digital resmi berhenti pada ponsel pintar yang terhubung internet, sedangkan kanal tradisional menjangkau seluruh dusun tetapi tidak membawa bukti keaslian dan tidak tersambung dengan data evakuasi. Penulis belum menemukan sistem terbuka yang menggabungkan pengambilan otomatis dari API MAGMA, pencocokan per kecamatan, tanda tangan digital yang dapat diperiksa warga, kanal radio LoRa dan suara desa yang tetap berjalan tanpa BTS, serta modul evakuasi yang membaca zona rekomendasi resmi. Tabel 1 merangkum posisi Gethok Tular terhadap kanal yang ada.

**Tabel 1.** Posisi Gethok Tular terhadap kanal informasi yang sudah ada

| Kanal | Sumber resmi PVMBG | Dipilah per kecamatan | Tetap jalan tanpa internet | Keaslian dapat diperiksa | Tersambung ke evakuasi |
|---|---|---|---|---|---|
| Aplikasi/situs MAGMA Indonesia | Ya | Tidak | Tidak | Ya (sumber langsung) | Tidak |
| InaRISK (BNPB) | Sebagian (peta risiko) | Ya (wilayah) | Tidak | Ya (sumber langsung) | Tidak |
| Aplikasi BMKG | Tidak untuk gunung api | Ya (lokasi) | Tidak | Ya (sumber langsung) | Tidak |
| Grup WhatsApp warga | Diteruskan manual | Tergantung admin | Tidak | Tidak | Tidak |
| Pengeras suara masjid, kentongan | Diteruskan lisan | Ya (desa) | Ya | Tidak | Tidak |
| Gethok Tular | Ya, teks verbatim | Ya | Ya (LoRa, SMS, suara) | Ya (Ed25519 + log) | Ya |

### 1.3 Rumusan Masalah dan Tujuan

Karya ini menjawab tiga rumusan masalah, yaitu (1) bagaimana merancang alur yang mengambil kabar resmi dari API MAGMA dan meneruskannya ke warga kecamatan terdampak tanpa mengubah teks rekomendasi dan tanpa melanggar batas kuota, (2) bagaimana kabar tersebut tetap sampai dan dapat diperiksa keasliannya ketika warga tidak memiliki ponsel pintar atau sinyal seluler padam, dan (3) bagaimana kabar yang sudah diterima diterjemahkan menjadi pekerjaan evakuasi dan pemulihan yang dapat diukur oleh BPBD dan perangkat desa.

Ketiga rumusan itu dipasangkan dengan tiga tujuan terukur, yaitu (1) membangun klien MAGMA satu pintu yang memakai paling banyak 50 panggilan per menit dan 4.500 panggilan per hari, login paling banyak sekali per jam, serta menyalin teks rekomendasi byte demi byte yang dibuktikan dengan uji otomatis, (2) menyediakan paling sedikit lima kanal penerusan di luar aplikasi web, dengan minimal dua kanal yang tidak membutuhkan internet pada sisi warga dan setiap pesan bertanda tangan yang dapat dicek di halaman publik, serta (3) menyediakan ukuran kinerja publik berupa jeda deteksi, jeda kirim per kanal, jeda ujung ke ujung, dan tingkat konfirmasi kentongan, ditambah laporan persentase warga yang sudah aman per dusun ketika zona rekomendasi berubah.

### 1.4 Manfaat

Bagi warga, Gethok Tular memberi kabar resmi yang sesuai lokasinya melalui saluran yang sudah biasa mereka pakai, termasuk ponsel biasa, papan informasi desa, dan pengeras suara masjid. Bagi BPBD dan perangkat desa, sistem ini memberi satu layar kerja yang menghubungkan kabar MAGMA dengan zona, rute, penjemputan, pengungsian, dan logistik, sekaligus ukuran untuk evaluasi pascakejadian. Bagi PVMBG, sistem ini memperluas jangkauan informasi resmi tanpa membuat kanal tandingan, karena status tidak pernah ditafsir ulang dan setiap tampilan mencantumkan sumber MAGMA Indonesia, PVMBG.

---

## 2. Metode

### 2.1 Pendekatan

Karya ini merupakan rancang bangun perangkat lunak yang mengikuti Design Science Research (Hevner dkk., 2004), yaitu (1) identifikasi masalah dari data korban dan kesenjangan jaringan, (2) penetapan tujuan terukur pada Bagian 1.3, (3) perancangan dan pembangunan artefak selama masa pengembangan 10–13 Desember 2026, (4) demonstrasi melalui demo publik dan Mode Simulasi, (5) evaluasi melalui uji otomatis dan uji langsung API, serta (6) komunikasi melalui repositori terbuka dan dokumen ini. Gambar 1 menunjukkan bahwa setiap fitur hanya dianggap selesai bila lulus uji otomatis, sedangkan fitur yang belum dapat diuji pada data nyata diberi label simulasi atau estimasi.

```mermaid
flowchart LR
  A[Identifikasi masalah<br/>korban, jarak terakhir, blank spot] --> B[Tujuan terukur<br/>kuota, kanal, ukuran kinerja]
  B --> C[Rancang dan bangun<br/>backend, frontend, IoT]
  C --> D{Uji otomatis lulus?}
  D -- tidak --> C
  D -- ya --> E[Uji langsung API MAGMA<br/>13 Des 2026]
  E --> F{Sesuai aturan kuota<br/>dan atribusi?}
  F -- tidak --> C
  F -- ya --> G[Demonstrasi: demo publik,<br/>Mode Simulasi, video]
  G --> H[Komunikasi: repositori terbuka,<br/>dokumentasi]
```

**Gambar 1.** Alur rancang bangun dan evaluasi Gethok Tular

### 2.2 Sumber Data

Sumber data utama adalah API MAGMA dengan endpoint yang terdaftar di daftar izin (*whitelist*) `backend/app/magma/whitelist.py`. Tabel 2 merinci endpoint yang benar-benar dipanggil beserta interval dan kegunaannya, sehingga terlihat bahwa seluruh fitur peringatan bergantung pada data PVMBG dan tidak ada status yang dibuat sendiri.

**Tabel 2.** Endpoint API MAGMA yang dipakai Gethok Tular

| Endpoint MAGMA | Interval polling/cache | Kegunaan |
|---|---|---|
| `volcano/list` | 24 jam | Nama, kode, dan koordinat gunung api |
| `volcano/list/status-date` | 5 menit | Level verbatim dan tanggal laporan terakhir |
| `volcano/var` | 10 menit | Deteksi laporan aktivitas baru dan teks rekomendasi |
| `volcano/ven/latest`, `volcano/vona/latest` | 2 menit | Kejadian letusan dan arah abu |
| `earthquake-tsunami/latest` | 2 menit | Kabar gempa per kabupaten/kota dan potensi tsunami |
| `ground-movement/latest` | 5 menit | Kabar gerakan tanah |
| `press-release` | 30 menit | Laporan khusus |
| `geohazard-dashboard/rektek`, `statistics` | 30 menit | Ringkasan untuk dasbor petugas |
| `area/provinces`, `cities`, `districts` | 7 hari | Pilihan kecamatan untuk langganan |
| `public/geohazard/my-location` | 24 jam per titik | Zona bahaya di titik warga (dibulatkan ±100 m) |
| `public/geohazard/map-layer/wms` | 1 jam (`ga_rek`) / 24 jam | Tile peta resmi dan poligon zona rekomendasi |
| `public/cap/feed` | sesuai cache sumber | Deteksi VONA/VEN baru dalam format CAP |
| `volcano/visual/{id}/detail` | 10 menit, maks. 3 kamera | Fitur Mata Kedua, mati secara bawaan |

Data pendukung berasal dari OpenStreetMap (ODbL 1.0) untuk jaringan jalan, sungai, dan bangunan, dari Open-Meteo (data CC BY 4.0) untuk prakiraan angin dan hujan, dan dari citra radar Sentinel-1 RTC di Microsoft Planetary Computer untuk deteksi perubahan permukaan. Data warga, kepala keluarga, warga rentan, pengungsian, dan check-in pada demo adalah data sintetis, karena data kependudukan desa tidak terbuka untuk publik dan pemakaiannya memerlukan persetujuan pemerintah daerah. Kode QR kartu keluarga hanya berisi kode acak dan tidak memuat Nomor Induk Kependudukan.

### 2.3 Cara Pengujian

Pengujian berjalan pada empat tingkat. Pertama, uji unit dan integrasi backend dengan pytest mencakup klien MAGMA (whitelist, kuota, Retry-After, token), pencocok kecamatan, tanda tangan dan log, format pesan, model estimasi, serta kontrol akses, dan seluruhnya lulus pada 13 Desember 2026. Kedua, uji frontend dengan Vitest menghasilkan 100 dari 100 uji lulus. Ketiga, *continuous integration* (CI) di GitHub Actions menjalankan uji backend, uji frontend, uji integrasi peramban dengan Playwright, dan pemindaian rahasia Gitleaks, dan keempatnya berstatus lulus. Keempat, satu putaran uji langsung terhadap API MAGMA pada 13 Desember 2026 memeriksa daftar gunung api, polling enam jenis data, proksi peta WMS, dan GetFeatureInfo zona rekomendasi. Pemindaian kerentanan dependensi memakai pip-audit dan npm audit, sedangkan aksesibilitas diperiksa dengan axe-core 4.14.1 pada 20 halaman di lebar 360 dan 1.440 piksel, sebagaimana dicatat di `docs/SECURITY_SCAN.md`.

Kanal yang memerlukan perangkat atau akun pihak ketiga diuji dengan pengganti. Pengirim SMS dan WhatsApp diganti pengirim tiruan melalui fungsi `set_sender` sehingga uji tidak menyentuh jaringan operator, sedangkan gerbang kentongan memiliki mode `--fake` untuk demo tanpa radio. Uji lapangan dengan papan LoRa fisik di desa belum dilaporkan dalam dokumen ini [PERLU VERIFIKASI: status uji perangkat keras node Meshtastic].

---

## 3. Model dan Arsitektur

### 3.1 Prinsip Rancangan

Gethok Tular memegang satu prinsip, yaitu meneruskan kabar resmi tanpa menafsir ulang, sehingga teks rekomendasi PVMBG disalin byte demi byte, level gunung api ditampilkan persis seperti sumber, dan semua keluaran olahan tim diberi label estimasi atau simulasi. Prinsip ini membedakan Gethok Tular dari aplikasi yang membuat skor atau status sendiri, karena nilai tambah sistem terletak pada ketepatan sasaran, keragaman kanal, bukti keaslian, dan sambungan ke pekerjaan evakuasi. Setiap respons publik memuat objek atribusi yang berisi `source: MAGMA Indonesia, PVMBG`, waktu pengambilan, waktu pembaruan di sumber, penanda data basi (`stale`), dan keterangan bukan kanal resmi.

### 3.2 Arsitektur Berlapis

Sistem terdiri atas lima lapis yang berjalan dalam satu server Docker Compose ditambah gerbang LoRa di tingkat kecamatan. Gambar 2 memperlihatkan bahwa hanya backend yang berbicara dengan MAGMA, sedangkan ponsel warga, papan desa, dan node kentongan menerima data dari server Gethok Tular. Lapis pertama adalah pengambilan data dari MAGMA melalui klien satu pintu dan penjadwal polling. Lapis kedua menormalkan laporan, membuat kabar yang idempoten, menandatanganinya, dan mencatatnya di log transparansi. Lapis ketiga mencocokkan kabar dengan kecamatan dan zona. Lapis keempat mengirim kabar ke kanal ntfy, SSE untuk PWA, SMS, WhatsApp, feed terbuka, papan videotron, kentongan LoRa mesh, dan audio pengumuman. Lapis kelima menangani evakuasi dan pemulihan.

```mermaid
flowchart TB
  subgraph SUMBER[MAGMA Indonesia, PVMBG]
    M1[API v2 bertoken<br/>status, VAR, VEN, VONA, gempa, GT, lapsus]
    M2[API publik<br/>my-location, WMS, CAP]
  end
  subgraph L1[Lapis 1 - Pengambilan]
    C[Klien satu pintu<br/>whitelist, kuota 50/menit, token terenkripsi]
    P[Penjadwal polling<br/>120 sampai 1.800 detik]
    K[(Cache magma_cache<br/>+ Valkey)]
  end
  subgraph L2[Lapis 2 - Normalisasi dan keaslian]
    N[Normalisasi + kabar idempoten]
    S[Tanda tangan Ed25519<br/>log hash berantai]
  end
  subgraph L3[Lapis 3 - Pencocokan]
    MT[Pencocok kecamatan<br/>gunung, kab/kota, zona ga_rek]
  end
  subgraph L4[Lapis 4 - Kanal]
    NT[ntfy + SSE/PWA]
    SW[SMS gateway Android<br/>WhatsApp opsional]
    FD[Feed RSS, GeoJSON, CAP 1.2]
    PB[Papan videotron /papan]
    KM[Kentongan LoRa mesh<br/>via MQTT/TLS]
    AU[Audio eSpeak NG + nada 16-FSK]
  end
  subgraph L5[Lapis 5 - Evakuasi dan pemulihan]
    R[Rute Valhalla menghindari zona]
    J[Jemput rentan OR-Tools]
    SH[Pengungsian, check-in, Absen Evakuasi]
    LG[Logistik, laporan evaluasi, kerusakan]
  end
  M1 --> C
  M2 --> C
  P --> C --> K --> N --> S --> MT
  MT --> NT & SW & FD & PB & KM & AU
  MT --> SH
  M2 -. zona ga_rek .-> R
  SH --> J --> LG
```

**Gambar 2.** Arsitektur lima lapis Gethok Tular

Komponen server terdiri atas Python 3.12 dengan FastAPI, PostgreSQL dengan PostGIS, Valkey untuk cache, kunci, dan penghitung kuota, Valhalla untuk rute, OR-Tools untuk rencana jemput, ntfy untuk notifikasi, Eclipse Mosquitto sebagai broker MQTT, dan Caddy sebagai *reverse proxy* HTTPS. Frontend dibangun dengan React, Vite, dan MapLibre GL JS sebagai *progressive web app* (PWA). Gerbang kecamatan menjalankan `iot/mesh-gateway/gateway.py` pada laptop atau Raspberry Pi yang tersambung lewat USB ke papan LoRa Meshtastic, sedangkan node desa memakai papan ESP32 LoRa dengan layar OLED, *buzzer*, tombol, dan relai pengeras suara.

### 3.3 Alur Kabar

Gambar 3 menelusuri satu laporan VAR dari terbit di MAGMA sampai diterima warga, sehingga terlihat titik-titik tempat waktu dicatat untuk ukuran kinerja pada Bagian 5.2. Penjadwal memanggil `volcano/var` setiap 10 menit, klien memeriksa kuota dan cache, lalu laporan yang belum pernah dilihat dijadikan kabar dengan kunci idempoten agar polling berikutnya tidak membuat duplikat. Kabar ditandatangani, ditambahkan ke log, dicocokkan ke kecamatan, lalu dikirim ke setiap kanal, sedangkan kanal kentongan menunggu konfirmasi petugas.

```mermaid
sequenceDiagram
  autonumber
  participant MG as MAGMA API
  participant PL as Penjadwal
  participant CL as Klien MAGMA
  participant AL as Layanan kabar
  participant MC as Pencocok
  participant KN as Kanal (ntfy, SMS, WA, feed, papan)
  participant OP as Petugas desa/BPBD
  participant KT as Kentongan LoRa
  participant WG as Warga
  PL->>CL: jadwal var (10 menit)
  CL->>CL: cek whitelist, kuota, cache
  CL->>MG: GET volcano/var (Bearer)
  MG-->>CL: laporan + waktu terbit
  CL->>AL: kandidat kabar
  AL->>AL: idempotensi, detected_at, tanda tangan Ed25519, log hash
  AL->>MC: cocokkan kecamatan
  MC-->>AL: daftar kecamatan
  AL->>KN: kirim teks verbatim + tautan detail
  KN-->>WG: notifikasi, SMS, papan, feed
  AL->>OP: kabar menunggu "Umumkan"
  OP->>KT: konfirmasi kirim (MQTT/TLS)
  KT-->>WG: layar node + bunyi pendek, pengeras suara setelah tombol UMUMKAN
  KT-->>AL: ACK node (jeda konfirmasi)
```

**Gambar 3.** Urutan penerusan satu laporan VAR

### 3.4 Pembagian Kerja Lintas Aktor

Gambar 4 menunjukkan bahwa keputusan tetap berada di tangan manusia, karena sistem hanya menyiapkan kabar, usulan zona kerja, usulan rute, dan usulan urutan jemput, sedangkan BPBD menyetujui zona kerja dan jalan putus, dan perangkat desa memutuskan kapan pengeras suara berbunyi.

```mermaid
flowchart LR
  subgraph PVMBG
    a1[Terbitkan status,<br/>VAR, VEN, VONA]
  end
  subgraph Gethok_Tular[Sistem Gethok Tular]
    b1[Ambil, tanda tangani,<br/>cocokkan kecamatan]
    b2[Kirim ntfy, SMS, WA,<br/>feed, papan]
    b3[Hitung zona kerja draf,<br/>rute, urutan jemput]
    b4[Ukur jeda, absen,<br/>laporan evaluasi]
  end
  subgraph BPBD
    c1[Setujui zona kerja<br/>dan jalan putus]
    c2[Pantau pengungsian,<br/>ekspor logistik]
  end
  subgraph Desa[Perangkat desa]
    d1[Umumkan ke kentongan,<br/>putar audio pengumuman]
    d2[Daftarkan warga rentan,<br/>jalankan jemput]
  end
  subgraph Warga
    e1[Terima kabar, cek keaslian,<br/>ikuti rute, check-in]
  end
  a1 --> b1 --> b2 --> e1
  b1 --> d1 --> e1
  b1 --> b3 --> c1 --> b3
  b3 --> d2 --> e1
  e1 --> b4 --> c2
```

**Gambar 4.** Pembagian peran antara PVMBG, sistem, BPBD, desa, dan warga

### 3.5 Persamaan yang Dipakai Kode

Beberapa modul menghitung nilai dengan persamaan yang tertulis di kode sumber. Persamaan berikut disajikan agar juri dapat memeriksa asal setiap angka, sedangkan keluaran Persamaan (2), (3), (4), dan (8) selalu diberi label estimasi.

Log transparansi disusun sebagai rantai hash agar entri lama tidak dapat diubah tanpa merusak semua entri sesudahnya.

$$h_n = \mathrm{SHA256}\left(h_{n-1} \,\|\, \mathrm{JSON}_{\mathrm{kanonik}}(e_n)\right),\qquad h_0 = 0^{64} \tag{1}$$

dengan $h_n$ hash entri ke-$n$, $e_n$ isi kabar ke-$n$, dan $h_0$ berupa 64 karakter nol (`backend/app/alerts/signer.py`). Setiap $h_n$ kemudian ditandatangani dengan kunci Ed25519 milik Gethok Tular, bukan kunci PVMBG.

Estimasi intensitas guncangan per kecamatan memakai persamaan prediksi intensitas Allen dkk. (2012) versi jarak hiposenter, karena laporan gempa MAGMA hanya memuat episenter dan kedalaman.

$$\mathrm{MMI} = c_0 + c_1 M + c_2 \ln\sqrt{R_{hyp}^2 + R_M^2} + S,\qquad R_M = m_1 + m_2 e^{(M-5)} \tag{2}$$

dengan $S = 0$ bila $R_{hyp} \le 50$ km dan $S = c_4 \ln(R_{hyp}/50)$ bila $R_{hyp} > 50$ km, $M$ magnitudo, $R_{hyp}$ jarak hiposenter (km), serta koefisien $c_0 = 2{,}085$, $c_1 = 1{,}428$, $c_2 = -1{,}402$, $c_4 = 0{,}078$, $m_1 = -0{,}209$, dan $m_2 = 2{,}042$ (`backend/app/sains/gempa.py`). Uji otomatis mencocokkan keluaran dengan tabel verifikasi OpenQuake, misalnya M5,0 pada $R_{hyp}$ 10 km menghasilkan MMI 5,9736.

Estimasi sebaran abu memakai partikel Lagrangian yang terbawa angin Open-Meteo dan menyebar secara acak dengan simpangan baku horizontal

$$\sigma(t) = \sqrt{2 K t} \tag{3}$$

dengan $K$ koefisien difusi horizontal (bawaan 2.000 m²/s) dan $t$ waktu sejak pelepasan (s). Kecepatan jatuh partikel bernilai tetap 0,3, 1, dan 3 m/s untuk abu halus, sedang, dan kasar dengan porsi massa 30%, 40%, dan 30% (`backend/app/sains/abu.py`). Kelas tipis, sedang, dan tebal bersifat relatif terhadap sel terberat (≥2%, ≥15%, dan ≥50% dari maksimum), bukan ketebalan dalam milimeter, karena VONA tidak memuat massa erupsi.

Pantauan lahar per sungai memakai tiga ambang hujan dari disertasi Syarifuddin (2018) yang diterapkan pada prakiraan Open-Meteo.

$$L = \begin{cases} \text{Jauhi sungai}, & H_{2j} \ge 40\ \text{mm} \ \lor\ H_{akum} \ge 100\ \text{mm} \\ \text{Waspadai lahar}, & I_{1j} \ge 9\ \text{mm/jam} \\ \text{Aman}, & \text{lainnya} \end{cases} \tag{4}$$

dengan $H_{2j}$ hujan dalam 2 jam, $H_{akum}$ akumulasi hujan, dan $I_{1j}$ intensitas per jam yang diambil sebagai nilai terbesar dari beberapa titik hulu (`backend/app/sains/lahar.py`). Ambang 9 mm/jam berasal dari garis kritis $T_r = 0{,}143\,D$ pada data 1994–1995. Penerapan ambang penakar hujan pada keluaran model cuaca beresolusi kasar adalah asumsi yang perlu dikalibrasi BPBD dan Balai Penyelidikan dan Pengembangan Teknologi Kebencanaan Geologi (BPPTKG).

Kentongan Suara Digital memancarkan data lewat bunyi dengan 16 nada.

$$f_k = 1.875 + 125\,k\ \ \text{Hz},\qquad k = 0, 1, \dots, 15 \tag{5}$$

sehingga setiap simbol 100 ms membawa 4 bit, rentang nada 1.875–3.750 Hz masih dihasilkan corong toa dengan baik, dan bingkai ditutup CRC-16/CCITT-FALSE agar pesan rusak ditolak (`backend/app/dampak/gelombang.py`).

Statistik agregat publik tentang pengungsian dan warga rentan diberi derau dengan mekanisme geometrik dua sisi agar individu tidak dapat diungkap dengan mengurangkan dua rilis.

$$P(Z = k) \propto \alpha^{|k|},\qquad \alpha = e^{-\varepsilon/\Delta} \tag{6}$$

dengan $\varepsilon$ anggaran privasi per rilis dan $\Delta$ sensitivitas, yaitu kontribusi maksimum satu rumah tangga (`backend/app/sains/privasi.py`, mengikuti Ghosh dkk., 2009).

Kebutuhan logistik per pengungsian dihitung secara deterministik dari jumlah dan komposisi pengungsi.

$$Q_i = n_{g(i)} \times r_i \times d \tag{7}$$

dengan $Q_i$ jumlah barang $i$, $n_{g(i)}$ jumlah orang pada kelompok sasaran barang itu (semua, balita, lansia, disabilitas, atau ibu hamil), $r_i$ rasio per orang per hari dari berkas konfigurasi, dan $d$ jumlah hari (`backend/app/recovery/logistics.py`). Barang tertentu seperti masker hanya dihitung bila ada VONA aktif dengan kode warna selain hijau dalam 24 jam terakhir.

Bila Valhalla tidak tersedia, matriks waktu tempuh untuk rencana jemput memakai cadangan

$$t_{ij} = \frac{1{,}35 \times d_{ij}}{25\ \text{km/jam}} \tag{8}$$

dengan $d_{ij}$ jarak garis lurus (km) dan faktor 1,35 sebagai koreksi kelokan jalan, dan hasilnya ditandai estimasi (`backend/app/evac/pickups.py`). Penalti keterlambatan dalam OR-Tools sebanding dengan kuadrat prioritas, sehingga warga berprioritas 3 (lansia di atas 80 tahun atau disabilitas berat) dijemput lebih awal.

Ukuran kinerja pada `GET /api/public/impact` meringkas setiap jeda dengan jumlah sampel, median, persentil ke-90, dan nilai maksimum.

$$\Delta t_{deteksi} = t_{deteksi} - t_{terbit},\quad \Delta t_{kirim,c} = t_{kirim,c} - t_{deteksi},\quad \Delta t_{ujung} = \min_c t_{kirim,c} - t_{terbit} \tag{9}$$

dengan $t_{terbit}$ waktu terbit laporan di MAGMA, $t_{deteksi}$ waktu kabar terdeteksi backend, dan $t_{kirim,c}$ waktu pesan pertama terkirim pada kanal $c$ (`backend/app/dampak/metrics.py`). Batas atas $\Delta t_{deteksi}$ ditentukan interval polling, yaitu 2 menit untuk VEN, VONA, dan gempa serta 5–10 menit untuk status dan VAR.

---

## 4. Cara Kerja Seluruh Fitur

Fitur dibagi menjadi tampilan warga yang dioptimalkan untuk ponsel tanpa akun dan tampilan petugas di bawah rute `/ops` yang dioptimalkan untuk komputer dan memerlukan login berperan (`admin`, `bpbd`, `desa`, `posko`, `pengamat`). Kata sandi disimpan sebagai hash Argon2id, akun terkunci 15 menit setelah 10 kali gagal, dan akun desa hanya dapat membuka data wilayahnya sendiri.

### 4.1 Fitur Warga (web ponsel)

**Status gunung api dan kabar resmi (`/`, `/gunung/:code`, `/kabar`, `/kabar/:id`).** Masukannya adalah data `volcano/list/status-date`, VAR, VEN, VONA, gempa, gerakan tanah, dan laporan khusus yang sudah tersimpan di cache. Backend menyajikan level persis seperti teks MAGMA, misalnya `Level III (Siaga)`, sedangkan tanggal dari MAGMA diberi label "Laporan terakhir" karena tanggal tersebut adalah tanggal laporan terbaru, bukan tanggal status mulai berlaku. Keluarannya adalah halaman gunung dan halaman detail kabar berisi teks rekomendasi lengkap, atribusi, waktu pengambilan, dan penanda basi bila MAGMA gagal dihubungi.

**Cek lokasi saya (`/lokasi`).** Warga memberi titik dari GPS atau peta, lalu backend membulatkan koordinat ke 3 desimal (±100 m) dan memanggil `public/geohazard/my-location` dengan cache 24 jam per titik bulat. Keluarannya adalah wilayah administratif dan zona bahaya gunung api, gerakan tanah, gempa, serta tsunami di titik itu, ditambah tombol langganan kecamatan. Koordinat mentah tidak disimpan dan disamarkan di log.

**Peta resmi berlapis.** Peta MapLibre menampilkan lapisan resmi KRB gunung api, zona rekomendasi `ga_rek`, kerentanan gerakan tanah, KRB gempa dan tsunami, serta prakiraan gerakan tanah bulanan. Uji langsung menunjukkan MAGMA menolak permintaan WMS yang datang dari origin peramban, sehingga backend menyediakan proksi `/api/public/peta/wms` dengan daftar lapisan yang diizinkan, cache Valkey, cadangan tile lama bertanda header `X-Data-Basi`, dan sub-anggaran tile 25 per menit serta 1.500 per hari. Lapisan `ga_rek` dianggap segar selama 1 jam, sedangkan lapisan lain 24 jam, dan panel lapisan menampilkan waktu pengambilan tile tertua bila cadangan dipakai.

**Langganan dan notifikasi (`/langganan`, `/langganan/:regionId`).** Warga memilih kecamatan dari data `area/*` MAGMA, lalu berlangganan topik ntfy `gt-kec-<kode>` lewat aplikasi ntfy versi F-Droid tanpa akun. PWA yang sedang terbuka juga menerima kabar lewat Server-Sent Events (SSE). Notifikasi hanya memotong teks di batas kalimat dan selalu menautkan halaman detail berisi teks lengkap.

**Cek Keaslian (`/cek`).** Warga menempelkan teks pesan yang diterima dari grup WhatsApp atau mengetik kode singkat, misalnya `A1F3C2D4`, lalu backend mencocokkannya dengan log transparansi. Keluarannya adalah salah satu dari tiga hasil, yaitu asli, berubah beserta bagian yang berbeda, atau tidak ditemukan. Kata "resmi PVMBG" sengaja tidak dipakai karena tanda tangan Ed25519 milik Gethok Tular, dan siapa pun dapat memeriksa seluruh rantai log dengan `python scripts/verify_log.py https://<server>`.

**Rute evakuasi (`/rute`).** Masukannya adalah titik asal warga, zona aktif (poligon resmi `ga_rek` ditambah zona kerja yang sudah disetujui BPBD), dan jalan putus yang sudah diverifikasi dengan penyangga 50 m. Valhalla menghitung rute dengan `exclude_polygons`, dan bila titik asal berada di dalam zona, rute dibagi menjadi bagian keluar zona menuju batas terdekat dan bagian menuju pengungsian. Keluaran selalu berlabel "Usulan rute. Ikuti arahan petugas di lapangan." Poligon `ga_rek` diambil lewat satu GetFeatureInfo di titik puncak per gunung, dan pada uji langsung permintaan di puncak Merapi mendapat jawaban kosong dari sumber, sehingga pada kondisi itu rute hanya menghindari zona kerja yang disetujui dan jalan putus.

**Edukasi dan latihan (`/belajar`).** Halaman ini menjelaskan arti setiap level, daftar tas siaga, kuis singkat, dan latihan rute pribadi keluar dari zona fiktif di sekitar gunung pilihan. Kunjungan pertama membuka tur interaktif sekitar satu menit, dan beranda demo memuat video 71 detik dengan teks Indonesia.

**Wisatawan dan pendaki (`/wisata/:code`).** Topik per gunung, misalnya `/wisata/MER`, dapat dicetak sebagai kode QR untuk basecamp, loket, dan jip wisata. Pengunjung tanpa internet dapat mendaftar lewat SMS `DAFTAR GUNUNG MERAPI`.

**Cari keluarga (`/keluarga`).** Keluarga yang sudah check-in di pengungsian dapat dicari dengan kode kartu acak, sehingga anggota keluarga yang terpisah mengetahui lokasi pengungsian tanpa membuka data pribadi.

**Dampak publik (`/dampak`).** Halaman ini menampilkan ukuran kinerja dari `/api/public/impact` dan statistik agregat pengungsian yang diberi derau privasi menurut Persamaan (6). Nilai ternoise di bawah ambang ditampilkan sebagai "<k".

**Kentongan Suara Digital (`/dengar`).** Setelah pengumuman suara, pengeras suara memutar rangkaian nada 16-FSK menurut Persamaan (5). Halaman `/dengar` menangkap bunyi lewat mikrofon ponsel, mencari pembuka bingkai, memilih nada terkuat per simbol dengan algoritme Goertzel, dan menolak bingkai yang CRC-nya salah. Keluarannya adalah ringkasan kabar beserta kode cek, tanpa internet, tanpa pulsa, dan tanpa memasang aplikasi, dan kode tersebut dapat dicocokkan di `/cek` setelah sinyal kembali.

**Aksesibilitas (`/akses`).** Warga dapat memilih pola getar yang berbeda untuk kabar penting dan rutin, kedip layar untuk warga tuli, pembacaan kabar dengan suara untuk warga netra, kontras tinggi, dan huruf besar. Pemeriksaan axe-core pada 20 halaman di dua lebar layar tidak menemukan pelanggaran otomatis WCAG 2.1 AA setelah satu temuan diperbaiki, dan pemeriksaan manual mencakup fokus papan ketik, tombol Escape, gerak berkurang, dan target sentuh.

**Perilaku luring dan PWA.** Frontend mendaftarkan *service worker* `sw.js` pada build produksi dan memiliki `manifest.webmanifest`, sehingga aplikasi dapat dipasang di layar utama dan aset statis tetap terbuka tanpa jaringan. *Service worker* hanya menyimpan aset statis pada origin aplikasi dan tidak menyimpan respons API, sehingga data bencana yang sudah kedaluwarsa tidak tampil sebagai data terkini ketika luring. Kebutuhan kabar saat luring dipenuhi kanal lain, yaitu SMS, kentongan LoRa, pengeras suara, dan `/dengar`.

### 4.2 Kanal Penerusan di Luar Aplikasi

**SMS dan WhatsApp.** Warga mendaftar sendiri dengan mengirim SMS atau WhatsApp ke nomor gerbang desa dengan perintah `DAFTAR CANGKRINGAN`, `DAFTAR GUNUNG MERAPI`, `BERHENTI`, `CEK <kode>`, atau `INFO` (`backend/app/kanal/service.py`). Gerbang SMS memakai SMS Gateway for Android (Apache-2.0), yaitu satu ponsel Android dengan kartu SIM biasa di kantor desa atau BPBD yang menyediakan API lokal `POST /message`, sehingga tidak diperlukan kontrak operator. WhatsApp Business Cloud API milik Meta bersifat opsional karena layanan tersebut proprietary, dan pesan pertama wajib memakai templat yang disetujui Meta. Perangkat desa dapat mendaftarkan lansia yang tidak dapat mengetik setelah warga menyetujui secara lisan. Nomor disimpan terenkripsi Fernet, sedangkan pencarian memakai HMAC-SHA256 nomor, dan kabar simulasi hanya dikirim ke nomor uji `KANAL_SIM_NUMBERS`. Halaman petugas `/ops/kanal` menampilkan pelanggan dan riwayat kirim.

**Papan videotron desa (`/papan/:regionId`).** Halaman layar penuh tanpa login ini dirancang untuk TV atau videotron di balai desa. Halaman menampilkan kabar terakhir untuk kecamatan, level gunung dari MAGMA, ringkasan pengungsian, dan teks berjalan, lalu memperbarui diri secara otomatis. Papan cukup dijalankan oleh peramban pada komputer mini yang tersambung ke layar, sehingga tidak diperlukan perangkat lunak khusus pada videotron.

**Kentongan LoRa mesh.** Kabar untuk kecamatan diubah menjadi pesan pendek paling banyak 200 byte dengan format `GT|A1F3|MERAPI L3|Radius 3km dr puncak|10/12 12:00|MAGMA-PVMBG bukan kanal resmi` (`backend/app/mesh/messages.py`). Tidak ada pesan yang dikirim ke node tanpa konfirmasi petugas, dan setelah petugas menekan Umumkan, backend menerbitkan pesan ke topik MQTT `gt/v1/{kec}/down/alert` pada broker Mosquitto yang mewajibkan TLS di port 8883 dan ACL per akun. Gerbang kecamatan meneruskannya ke jaringan Meshtastic pada pita 920–923 MHz, lalu node desa menampilkan pesan di OLED dan berbunyi pola pendek. Pengeras suara atau relai baru aktif setelah perangkat desa menekan tombol UMUMKAN di node atau petugas menekan tombol bunyi di dasbor. Node mengirim ACK ke `up/ack`, status baterai ke `up/node`, dan laporan balik ke `up/report` dengan kode 1 untuk evakuasi selesai, 2 untuk butuh jemput, dan 3 untuk jalan putus. Laporan jalan putus menjadi kandidat berstatus perlu verifikasi dan baru dipakai rute setelah disetujui BPBD. Firmware cadangan `kentongan_wifi` tersedia untuk ESP32 dengan WiFi bila papan LoRa belum ada.

**Pengumuman suara untuk pengeras suara masjid.** Petugas desa membuka naskah pengumuman yang disusun dari kabar, lalu backend mengubahnya menjadi berkas WAV dengan eSpeak NG (GPL-3.0) bersuara Indonesia (`backend/app/dampak/suara.py`). Teks tidak diubah, audio hanya membacakan naskah, dan hasil disimpan per hash teks agar naskah yang sama tidak disintesis ulang. Berkas WAV dapat diputar pada pengeras suara masjid, balai desa, atau radio HT, dan dapat diikuti nada Kentongan Suara Digital. Suara Piper tidak dipasang bawaan karena suara Indonesia resminya dilatih dari dataset berlisensi CC BY-NC-SA.

**Feed terbuka.** Setiap kecamatan memiliki `/api/public/feeds/{id}.rss`, `.geojson`, dan `.cap.xml` dalam format CAP 1.2 yang lolos validasi skema OASIS. CAP keluaran memakai `urgency`, `severity`, dan `certainty` bernilai `Unknown` dan pengirim berupa domain Gethok Tular, sehingga feed tidak menyamar sebagai pesan PVMBG.

### 4.3 Fitur Petugas dan Admin (dasbor komputer)

**Dasbor operator (`/ops`).** Dasbor menampilkan ringkasan kabar, status gunung, kuota API, okupansi pengungsian, dan kartu alur kerja bernomor dari persiapan sampai pemulihan. Data dasbor berasal dari `geohazard-dashboard/rektek` dan `statistics` dengan interval 30 menit.

**Kuota API (`/api/ops/quota`, khusus admin).** Pencatat kuota menyimpan pemakaian per endpoint per hari UTC, karena batas MAGMA di-reset pukul 07.00 WIB. Klien membatasi 50 panggilan per menit, hanya memanggil endpoint prioritas tinggi di atas 4.500 per hari, dan menahan semua panggilan pada 5.000 per hari. Respons 429 menunda panggilan sesuai header `Retry-After`. Token disimpan terenkripsi Fernet di basis data, login ulang hanya dilakukan bila login terakhir minimal 60 menit lalu, dan kunci `SET NX` di Valkey mencegah dua proses login bersamaan.

**Zona (`/ops/zona`).** Zona resmi `ga_rek` tidak pernah diganti. Parser VAR dapat mengusulkan zona kerja berupa radius atau sektor dari teks rekomendasi, dan petugas juga dapat menggambar zona manual. Semua zona kerja berstatus draf sampai akun `bpbd` atau `admin` menyetujuinya dan selalu berlabel "bukan peta resmi".

**Jalan putus (`/ops/jalan`).** Petugas mencatat atau menyetujui laporan jalan putus dari node dan warga. Jalan yang sudah disetujui dikirim ke Valhalla sebagai poligon yang dihindari dengan penyangga 50 m.

**Absen Evakuasi (`/ops/absen`).** Saat zona rekomendasi berubah, sistem mengambil potret zona dan menghitung dusun, kepala keluarga, warga rentan, dan pengungsian yang kini berada di dalam zona. Status setiap rumah tangga diperbarui dari check-in, sehingga petugas melihat persentase warga yang sudah aman per dusun. Laporan agregatnya tidak memuat nama atau kode keluarga.

**Posko dan check-in (`/ops/posko`).** Relawan memindai QR kartu keluarga untuk check-in dan check-out. Okupansi diberi warna hijau di bawah 70%, kuning 70–90%, dan merah di atas 90%, dan pengungsian yang melebihi 90% mendapat saran pengungsian terdekat di bawah 70% yang tidak berada di zona aktif.

**Jemput prioritas (`/ops/jemput`).** Titik jemput adalah rumah dengan warga rentan yang belum dijemput, belum check-in, dan belum mengungsi mandiri. OR-Tools menyelesaikan *capacitated vehicle routing problem* dengan kapasitas kursi dan kemampuan kursi roda tiap kendaraan, memakai matriks waktu Valhalla atau cadangan Persamaan (8). Keluarannya adalah usulan urutan jemput per kendaraan, dan keputusan tetap pada petugas.

**Kentongan (`/ops/kentongan`).** Halaman ini menampilkan node, baterai, kabar yang menunggu konfirmasi, tombol Umumkan dengan dialog konfirmasi, tombol bunyi, ACK, dan laporan balik dari node.

**Logistik (`/ops/logistik`).** Halaman ini menghitung kebutuhan per pengungsian menurut Persamaan (7) dan mengekspornya sebagai CSV berisi dasar perhitungan setiap baris.

**Laporan evaluasi.** Untuk satu kejadian, sistem menyusun linimasa dari kabar terbit, notifikasi terkirim, konfirmasi kentongan, ACK node, laporan balik, check-in pertama dan terakhir per pengungsian, sampai semua warga rentan terjemput, lalu mengekspornya sebagai Markdown (`backend/app/recovery/evaluation.py`).

**Laporan kerusakan (`/ops/kerusakan`).** Petugas mengunggah foto JPEG, PNG, atau WebP berukuran paling besar 5 MB. Backend memeriksa *magic bytes*, membuka dan menyimpan ulang gambar dengan Pillow sehingga EXIF termasuk GPS terbuang, lalu menyimpannya di luar repositori. OpenCLIP opsional memberi saran kategori ringan, sedang, atau berat, tetapi kategori final ditetapkan petugas.

**Gladi Digital (`/ops/gladi`).** Simulasi berbasis agen dengan Mesa menjalankan satu agen per kepala keluarga sintetis di dalam zona aktif. Setiap agen menunggu waktu reaksi berdistribusi lognormal, lalu bergerak ke pengungsian terdekat di luar zona pada graf jalan OSM, dan kecepatannya turun saat ruas padat. Keluarannya adalah waktu 50%, 90%, dan 100% warga tiba, lima ruas terpadat, dan pengungsian yang melebihi kapasitas, dengan label "HASIL SIMULASI, perencanaan, bukan prediksi". Median waktu reaksi diperbarui dari data check-in Absen Evakuasi bila sampelnya cukup.

**Modul estimasi ilmiah (`/ops/sains/*`).** Semua modul berlabel ESTIMASI dan tidak pernah menghasilkan level gunung api. Halaman abu memakai VONA dan angin Open-Meteo menurut Persamaan (3). Halaman lahar memakai sungai OSM dan prakiraan hujan menurut Persamaan (4), dan bila Open-Meteo tidak dapat dihubungi, rute mengembalikan 503 tanpa data karangan. Halaman guncangan memakai Persamaan (2). Halaman rantai bahaya memakai jaringan Bayes delapan simpul (abu, hujan, lahar, jalan, pengungsian, dan lainnya) dengan inferensi eksak, dengan level resmi hanya sebagai bukti dan permintaan posterior level gunung ditolak, sedangkan tabel peluang bersyarat adalah asumsi tim yang wajib dikalibrasi BPBD. Halaman helicorder membaca gambar seismogram dengan binerisasi Otsu, deteksi baris dari autokorelasi, dan pemicu STA/LTA dengan ambang bawaan 2,5, dan keluarannya hanya hitungan sinyal dari gambar. Halaman radar menyajikan deteksi perubahan *log-ratio* Sentinel-1 dengan filter Lee yang diolah luring oleh `scripts/sar_change.py`. Modul paparan bangunan menghitung bangunan OSM per zona dan cincin radius, lalu memperkirakan jiwa dengan asumsi ukuran rumah tangga.

**Mode Simulasi (`/ops/simulasi`, khusus admin).** Admin menyalakan skenario fiktif Merapi Level IV untuk gladi. Data simulasi berada di tabel dan endpoint terpisah `/api/public/sim/*`, selalu bertanda `simulated: true`, hanya dikirim ke topik `gt-sim-*`, dan semua layar diberi watermark "SIMULASI — BUKAN DATA RESMI".

**Mata Kedua (khusus pengamat dan admin).** Fitur ini membaca paling banyak tiga kamera MAGMA setiap 10 menit dan menandai perubahan visual terhadap median frame pada jam yang sama. Fitur ini mati secara bawaan, tidak mengirim notifikasi ke warga, dan tidak memakai kata "erupsi".

---

## 5. Efektivitas

### 5.1 Hasil Uji Langsung terhadap API MAGMA

Uji langsung pada 13 Desember 2026 menjadi bukti utama bahwa integrasi berjalan pada data nyata. Tabel 3 merangkum hasilnya, dan angka di dalamnya adalah hasil pengukuran, bukan simulasi.

**Tabel 3.** Hasil uji langsung API MAGMA, 13 Desember 2026

| Aspek | Hasil |
|---|---|
| Daftar gunung api | 69 gunung; Level I = 42, Level II = 24, Level III = 3 (Awu, Merapi, Semeru) |
| Polling satu putaran | VAR, VEN, VONA, gempa, gerakan tanah, dan laporan khusus seluruhnya berhasil |
| Interval polling | 120–1.800 detik; tidak ada polling di bawah 3 detik |
| Penjaga kuota | 50/menit dan 4.500/hari (batas MAGMA 60/menit dan 5.000/hari); Retry-After dipatuhi |
| Login | Paling banyak sekali per jam; token tersimpan terenkripsi |
| Peta WMS | Ditolak MAGMA bila diminta dari origin peramban, sehingga dilayani lewat proksi backend |
| Waktu tile peta | Tile pertama 5,8 detik; tile dari cache 0,007 detik |
| Sub-anggaran tile | 25/menit dan 1.500/hari; `ga_rek` segar 1 jam, lapisan lain 24 jam |
| Tanggal status | Tanggal MAGMA adalah tanggal laporan terbaru, sehingga diberi label "Laporan terakhir" |
| GetFeatureInfo `ga_rek` di puncak Merapi | Jawaban kosong dari sumber (tidak ada fitur) |

Hasil tile menunjukkan bahwa cache mempercepat penyajian peta sekitar 800 kali sekaligus mengurangi beban server MAGMA, karena tile yang sama tidak diminta ulang selama masa segarnya. Temuan GetFeatureInfo kosong menunjukkan keterbatasan yang perlu ditangani, yaitu rute bergantung pada ketersediaan poligon resmi, sehingga sistem memakai zona kerja yang disetujui BPBD sebagai pengganti dan tidak membuat poligon resmi sendiri. Perkiraan anggaran polling harian pada konfigurasi bawaan adalah sekitar 3.260 panggilan atau 65% dari 5.000, dengan puncak di bawah 10 panggilan per menit (`docs/API_USAGE.md`).

### 5.2 Ukuran Kinerja Bawaan Sistem

Gethok Tular menyediakan `GET /api/public/impact` agar siapa pun dapat memeriksa kinerja penerusan tanpa melihat data pribadi, dengan jendela 30 hari. Tabel 4 menjelaskan definisi setiap ukuran sesuai `backend/app/dampak/metrics.py` dan Persamaan (9).

**Tabel 4.** Definisi ukuran kinerja pada `/api/public/impact`

| Ukuran | Definisi | Status data saat dokumen disusun |
|---|---|---|
| `detect_lag` | Waktu terbit di MAGMA sampai kabar terdeteksi backend (n, median, p90, maks.) | Batas atas = interval polling (2 menit untuk VEN/VONA/gempa, 5–10 menit untuk status/VAR) |
| `send_lag_by_channel` | Kabar terdeteksi sampai pesan pertama terkirim per kanal (ntfy, mesh, SSE, feed) | Simulasi |
| `end_to_end` | Waktu terbit di MAGMA sampai pesan pertama terkirim lewat ntfy atau kentongan | Simulasi |
| `kentongan_ack` | Bagian pesan kentongan yang dibalas ACK node beserta jedanya | Simulasi (gerbang mode `--fake`) |
| `magma_endpoints` | Endpoint MAGMA terdaftar dan yang benar-benar dipanggil, dari pencatat kuota | Terukur pada uji langsung |

Angka jeda kirim, ujung ke ujung, dan konfirmasi kentongan belum dilaporkan sebagai hasil karena selama masa pengembangan kanal tersebut baru dijalankan dalam Mode Simulasi dan dengan gerbang tiruan, sehingga angka yang ada menggambarkan rancangan uji coba dan belum menggambarkan pengukuran lapangan [PERLU DATA: nilai median dan p90 dari kejadian nyata atau gladi bersama desa].

### 5.3 Kualitas Teknis dan Keamanan

Seluruh uji backend pytest lulus, 100 dari 100 uji frontend Vitest lulus, dan CI yang mencakup backend, frontend, integrasi Playwright, dan Gitleaks berstatus lulus pada 13 Desember 2026. Pemindaian pip-audit dan npm audit tidak menemukan kerentanan setelah beberapa dependensi dinaikkan versinya, sedangkan Gitleaks pada seluruh riwayat Git tidak menemukan rahasia setelah satu temuan salah tangkap diperiksa manual. Uji kontrol akses memastikan endpoint `/api/ops/*` tanpa token ditolak 401, peran yang salah ditolak 403, dan akun desa di luar wilayahnya ditolak 403. Uji juga memastikan klien MAGMA tidak pernah meminta path di luar whitelist, teks rekomendasi tersalin byte demi byte, dan data simulasi tidak pernah keluar lewat endpoint data resmi.

### 5.4 Perbandingan dengan Cara Saat Ini

Tabel 5 membandingkan alur penerusan kabar yang umum berjalan saat ini dengan alur Gethok Tular. Perbandingan ini bersifat kualitatif berdasarkan fitur yang ada di kode, karena data jeda penerusan dari kejadian nyata belum dikumpulkan.

**Tabel 5.** Perbandingan status quo dan Gethok Tular

| Aspek | Status quo | Gethok Tular |
|---|---|---|
| Pemicu penerusan | Petugas membaca MAGMA lalu meneruskan manual | Polling otomatis 2–10 menit, kabar dibuat idempoten |
| Sasaran | Grup luas atau seluruh kabupaten | Dicocokkan per kecamatan, gunung, kab/kota, dan zona |
| Keutuhan teks | Berubah saat diteruskan berantai | Teks verbatim, bertanda tangan Ed25519, dapat dicek di `/cek` atau SMS `CEK` |
| Warga tanpa ponsel pintar | Bergantung pada pengumuman lisan | SMS gateway, papan videotron, kentongan LoRa, audio pengeras suara |
| BTS padam | Kanal digital berhenti | LoRa mesh 920–923 MHz dan nada 16-FSK tetap berjalan |
| Bukti penerimaan | Tidak tercatat | ACK node, jeda kirim per kanal, Absen Evakuasi per dusun |
| Sambungan ke evakuasi | Terpisah dari kabar | Zona `ga_rek` dipakai rute, jemput rentan, okupansi, logistik |
| Evaluasi pascakejadian | Disusun manual | Linimasa otomatis dari kabar terbit sampai warga rentan terjemput |

### 5.5 Risiko dan Mitigasi

Risiko terbesar adalah anggapan warga bahwa Gethok Tular adalah kanal resmi, sehingga setiap layar, pesan, feed, dan audio mencantumkan sumber MAGMA Indonesia, PVMBG serta keterangan bukan kanal resmi. Tabel 6 merinci risiko lain beserta mitigasi yang sudah ada di kode.

**Tabel 6.** Risiko dan mitigasi

| Risiko | Dampak | Mitigasi yang sudah ada |
|---|---|---|
| Kuota MAGMA terlampaui | Data berhenti, pelanggaran aturan | Batas lokal 50/menit dan 4.500/hari, prioritas endpoint, Retry-After, cache |
| Token atau kunci bocor | Diskualifikasi, penyalahgunaan | Token hanya di backend, terenkripsi Fernet, Gitleaks di CI |
| MAGMA tidak dapat dihubungi | Data tidak segar | Data terakhir ditandai `stale`, tile basi diberi header `X-Data-Basi` |
| Poligon `ga_rek` kosong | Rute tidak menghindari zona resmi | Zona kerja draf yang disetujui BPBD, label usulan rute |
| Pesan palsu beredar | Kepanikan atau abai | Tanda tangan Ed25519, log hash berantai, `/cek`, SMS `CEK` |
| Pengeras suara berbunyi keliru | Evakuasi yang tidak perlu | Konfirmasi operator dan tombol UMUMKAN manusia di node |
| Data simulasi tertukar dengan data nyata | Kabar palsu ke warga | Tabel, endpoint, dan topik terpisah, watermark simulasi |
| Kebocoran data warga rentan | Pelanggaran UU 27/2022 | Enkripsi Fernet, akses per peran dan wilayah, derau privasi, EXIF dibuang |
| Estimasi dibaca sebagai peringatan | Salah tafsir | Label ESTIMASI, tidak ada keluaran level, ambang perlu kalibrasi BPBD |
| WhatsApp API proprietary | Tidak memenuhi syarat open source | Opsional; SMS gateway open source menjadi kanal utama |

### 5.6 Kepatuhan terhadap Aturan MAGMA

Tabel 7 memetakan aturan wajib MAGMA API Hackathon 2026 terhadap implementasi Gethok Tular, sehingga juri dapat menelusuri bukti setiap butir di repositori.

**Tabel 7.** Kepatuhan terhadap aturan teknis MAGMA API Hackathon 2026

| Aturan | Implementasi | Bukti |
|---|---|---|
| Login maks. sekali per jam, token dipakai ulang | Login ulang hanya bila login terakhir ≥ 60 menit, kunci `SET NX` | `backend/app/magma/token.py`; uji 20 penolakan dalam 10 menit = 1 login |
| Secret dan token hanya di backend | Klien satu pintu, frontend lewat server sendiri | `backend/app/magma/client.py`, `.env.example` |
| 60/menit dan 5.000/hari, Retry-After | Batas lokal 50/menit dan 4.500/hari, penahanan pada 5.000 | `backend/app/magma/quota.py`, `/api/ops/quota` |
| Wajib cache, polling ≥ 3 detik | Cache `magma_cache` + Valkey, interval 120–1.800 detik | `backend/app/magma/poller.py` |
| Hanya endpoint terdokumentasi | Whitelist path dan lapisan WMS | `backend/app/magma/whitelist.py` |
| Atribusi sumber, waktu, dan bukan kanal resmi | Objek `attribution` di setiap respons dan tampilan | `docs/API_USAGE.md` |
| Status persis sama dengan sumber | Teks level dan rekomendasi verbatim, diuji otomatis | Uji salin byte-per-byte |
| Data kedaluwarsa tidak tampil sebagai terkini | Penanda `stale`, `X-Data-Basi`, service worker tidak menyimpan API | `backend/app/api/public.py`, `frontend/src/main.tsx` |
| Tanpa logo PVMBG/Badan Geologi/ESDM | Identitas visual sendiri | `frontend/public/brand` |
| Komponen open source berlisensi jelas | Daftar nama, versi, sumber, lisensi | `docs/DEPENDENCIES.md` |
| HTTPS, validasi input, tanpa unggah tanpa autentikasi | Caddy TLS, validasi foto, endpoint ops berotorisasi | `infra/Caddyfile`, `backend/app/evac/damage.py` |
| Hasil pemindaian kerentanan dan daftar AI | pip-audit, npm audit, Gitleaks; daftar asisten AI | `docs/SECURITY_SCAN.md`, `docs/AI_USAGE.md` |

---

## 6. Keberlanjutan dan Implementasi

Gethok Tular dirancang agar satu server melayani satu kabupaten atau kota, dengan kebutuhan minimum 2 vCPU, RAM 4 GB, dan disk SSD 40 GB, serta konfigurasi yang disarankan 4 vCPU, RAM 8 GB, dan disk 80 GB (`docs/ADOPSI_BPBD.md`). Perkiraan biaya indikatif yang tercantum dalam paket adopsi adalah Rp300.000–700.000 per bulan untuk VPS 4 vCPU dan 8 GB, atau nol bila memakai server Dinas Komunikasi dan Informatika daerah, sedangkan domain `.go.id`, server ntfy, dan peta dasar OpenFreeMap tidak memerlukan biaya lisensi; angka ini adalah asumsi tim yang perlu dicek dengan penawaran harga penyedia setempat. Biaya perangkat kentongan berupa satu papan ESP32 LoRa, antena, dan pengeras suara per desa dibeli sekali [PERLU DATA: harga per node dari penawaran pemasok dalam negeri]. Pemeliharaan rutin diperkirakan sekitar satu jam per bulan untuk pembaruan, ditambah cadangan basis data harian.

Penerapan di BPBD dapat berjalan dalam tiga tahap. Tahap pertama adalah pemasangan server dan data wilayah, yaitu kecamatan dengan kode BPS yang sama dengan API wilayah MAGMA, daftar pengungsian, dan akun per peran, lalu ekstrak OSM untuk Valhalla dan Gladi Digital. Tahap kedua adalah gladi bersama desa dengan Mode Simulasi untuk mengisi ukuran jeda kirim dan konfirmasi kentongan dengan data latihan yang terpisah dari data resmi. Tahap ketiga adalah pemakaian pada kabar nyata setelah daftar periksa terpenuhi, yaitu HTTPS aktif, login MAGMA tercatat sekali, data kecamatan dan pengungsian dicek BPBD dan desa, node kentongan mengirim ACK, dan gladi bersama sudah dilakukan minimal sekali.

Seluruh komponen runtime berlisensi open source dan tercatat di `docs/DEPENDENCIES.md`, sehingga BPBD atau PVMBG dapat memelihara sistem tanpa biaya lisensi. Backend dideklarasikan berlisensi MIT di `backend/pyproject.toml`, gerbang mesh berlisensi GPL-3.0-or-later karena memakai pustaka `meshtastic`, dan firmware node berlisensi MIT [PERLU VERIFIKASI: berkas LICENSE di akar repositori belum ada]. Sesuai peraturan lomba, hak ekonomi karya dialihkan kepada PVMBG, Badan Geologi, Kementerian ESDM, sedangkan hak moral tetap pada pencipta. Pengembangan berikutnya yang paling berdampak adalah uji lapangan node LoRa di satu desa KRB, kalibrasi ambang lahar dan tabel jaringan Bayes bersama BPPTKG dan BPBD, serta penggantian WhatsApp Cloud API dengan gerbang yang sepenuhnya open source bila tersedia.

---

## 7. Kesimpulan

Gethok Tular menjawab ketiga tujuan karya pada tingkat rancang bangun dan uji integrasi. Tujuan pertama tercapai, karena klien satu pintu membaca 69 gunung api dan enam jenis laporan MAGMA dalam batas lokal 50 panggilan per menit dan 4.500 per hari, login paling banyak sekali per jam, dan teks rekomendasi tersalin byte demi byte menurut uji otomatis. Tujuan kedua tercapai pada tingkat perangkat lunak, karena sistem menyediakan tujuh kanal di luar aplikasi web, yaitu ntfy, SMS, WhatsApp, feed terbuka, papan videotron, kentongan LoRa mesh, dan audio pengeras suara dengan nada 16-FSK, dengan tiga kanal yang tidak memerlukan internet pada sisi warga, serta setiap pesan bertanda tangan Ed25519 yang dapat diperiksa di `/cek`. Tujuan ketiga tercapai sebagian, karena ukuran jeda deteksi, jeda kirim per kanal, jeda ujung ke ujung, konfirmasi kentongan, dan Absen Evakuasi sudah tersedia di kode tetapi baru terisi data simulasi. Batas utama karya ini adalah bahwa data warga bersifat sintetis, node LoRa belum dilaporkan teruji di desa, dan poligon zona rekomendasi dapat kosong dari sumber, sehingga keandalan penerusan perlu dibuktikan pada gladi bersama BPBD.

Rekomendasi tindak lanjut ditujukan kepada tiga pelaku, yaitu (1) BPBD kabupaten di sekitar gunung berstatus Siaga dapat menjalankan Gethok Tular dalam Mode Simulasi bersama satu desa KRB untuk mengukur jeda kirim dan tingkat ACK kentongan, (2) PVMBG dapat menimbang penyediaan poligon zona rekomendasi yang dapat diakses mesin untuk setiap gunung berstatus Waspada ke atas agar rute evakuasi selalu memakai zona resmi, dan (3) BPPTKG bersama BPBD dapat mengkalibrasi ambang hujan lahar dan tabel peluang bersyarat yang saat ini masih berupa asumsi tim.

---

## Daftar Pustaka

Allen, T. I., Wald, D. J., & Worden, C. B. (2012). Intensity attenuation for active crustal regions. *Journal of Seismology, 16*(3), 409–433. https://doi.org/10.1007/s10950-012-9278-7

CNN Indonesia. (2025, 20 Desember). *Badan Geologi: 127 gunung berapi di Indonesia berstatus aktif*. https://www.cnnindonesia.com/nasional/20251220091715-20-1308907/badan-geologi-127-gunung-berapi-di-indonesia-berstatus-aktif

detikFinance. (2025, 10 Desember). *Duh! Komdigi ungkap 2.121 desa blankspot belum teraliri internet*. https://finance.detik.com/berita-ekonomi-bisnis/d-8252690/duh-komdigi-ungkap-2-121-desa-blankspot-belum-teraliri-internet

Ghosh, A., Roughgarden, T., & Sundararajan, M. (2009). Universally utility-maximizing privacy mechanisms. Dalam *Proceedings of the 41st Annual ACM Symposium on Theory of Computing* (hlm. 351–360). ACM. [PERLU VERIFIKASI: nomor halaman]

Hevner, A. R., March, S. T., Park, J., & Ram, S. (2004). Design science in information systems research. *MIS Quarterly, 28*(1), 75–105.

Kementerian Energi dan Sumber Daya Mineral. (2017, 20 April). *Aplikasi MAGMA, dari Indonesia untuk dunia*. https://www.esdm.go.id/id/media-center/arsip-berita/aplikasi-magma-dari-indonesia-untuk-dunia

Kementerian Energi dan Sumber Daya Mineral. (2018, 11 September). *Langkah mitigasi, Badan Geologi petakan kawasan rawan bencana gunungapi*. https://www.esdm.go.id/id/media-center/arsip-berita/langkah-mitigasi-badan-geologi-petakan-kawasan-rawan-bencana-gunungapi

Kristianti, L. (2024, 31 Januari). *APJII: Jumlah pengguna internet Indonesia tembus 221 juta orang*. Antara. https://www.antaranews.com/berita/3941181/apjii

Lamb, K., Widianto, S., & Wardoyo, P. (2021, 11 Desember). *'No warning': Indonesian village caught off guard in volcano disaster*. Reuters melalui Euronews. https://www.euronews.com/2021/12/11/us-indonesia-volcano-warning-system

Pertiwi, D. E. C. (2025, 2 Desember). *3 aplikasi resmi BNPB untuk deteksi potensi bencana di sekitarmu*. IDN Times. https://www.idntimes.com/tech/trend/aplikasi-resmi-bnpb-deteksi-potensi-bencana-c1c2-01-qt4jm-585d10

Pusat Vulkanologi dan Mitigasi Bencana Geologi. (2026). *Dokumentasi API MAGMA Indonesia*. https://documenter.getpostman.com/view/8106830/2sBY4Mu1rW

Setiawan, K. (2021, 31 Desember). *Kaleidoskop 2021: Bahu membahu menangani dampak bencana Semeru*. NU Online. https://www.nu.or.id/nasional/kaleidoskop-2021-bahu-membahu-menangani-dampak-bencana-semeru-VoAIf

Surono, Jousset, P., Pallister, J., Boichu, M., Buongiorno, M. F., Budisantoso, A., Costa, F., Andreastuti, S., Prata, F., Schneider, D., Clarisse, L., Humaida, H., Sumarti, S., Bignami, C., Griswold, J., Carn, S., Oppenheimer, C., & Lavigne, F. (2012). The 2010 explosive eruption of Java's Merapi volcano—A '100-year' event. *Journal of Volcanology and Geothermal Research, 241–242*, 121–135. https://doi.org/10.1016/j.jvolgeores.2012.06.018

Syarifuddin, M. (2018). *Development of remote monitoring system of rainfall-induced lahar at Mount Merapi* [Disertasi doktor, Kobe University]. https://hdl.handle.net/20.500.14094/D1007178

United Nations Office for Disaster Risk Reduction. (2015). *Sendai framework for disaster risk reduction 2015–2030*. https://www.undrr.org/publication/sendai-framework-disaster-risk-reduction-2015-2030

World Meteorological Organization. (t.t.). *Early Warnings for All*. Diakses 13 Desember 2026, dari https://wmo.int/activities/early-warnings-all
