# Hasil Pemindaian Kerentanan Dependensi

CI menjalankan pemindaian ulang untuk push ke `main` dan pull request. Pada 13 Desember 2026, CI untuk `8946bc7`
mencatat 0 kerentanan npm, 0 kerentanan Python pada lingkungan backend, dan 0 temuan Gitleaks. Uji PostGIS,
gateway, lint/build frontend, dan integrasi peramban juga lulus. [Log CI lengkap](https://github.com/ayamedayoo/gethok-tular/actions/runs/49113447062)

## Backend — `pip-audit` (12–13 Des 2026)

```
$ cd backend && pip-audit --skip-editable
No known vulnerabilities found
```

Catatan: pemindaian pertama (versi awal yang dikunci) menemukan CVE pada `starlette 0.41.3`, `PyJWT 2.10.1`, dan
`PyNaCl 1.5.0`. Semua dependensi dinaikkan ke versi terbaru (`backend/pyproject.toml`), 68 test lulus ulang, dan
pemindaian ulang bersih. Setelah modul evakuasi menambah `ortools` dan `paho-mqtt`, pemindaian diulang 13 Des 2026
dan tetap bersih. Paket `qrcode` diganti `segno` (BSD-3) karena metadata `qrcode` mencantumkan klasifier
lisensi "Other/Proprietary".

## Rahasia — `gitleaks` v8.21.2, seluruh riwayat Git

```
$ docker run --rm -v "$PWD:/repo" ghcr.io/gitleaks/gitleaks:v8.21.2 detect --source /repo --config /repo/.gitleaks.toml --redact
INF no leaks found
```

Satu temuan diperiksa manual dan dinyatakan salah tangkap, dicatat di `.gitleaksignore`: baris `MAGMA_SECRET_KEY=`
**kosong** di `.env.example` commit `73d9078`. Aturan generik membaca baris berikutnya (`MAGMA_DAILY_SOFT_LIMIT=4500`)
sebagai nilai. Aturan khusus `magma-secret-key` sudah diperbaiki supaya tidak melewati baris baru, dan diuji tetap
menangkap nilai rahasia sungguhan.

## Kontrol lain yang diuji otomatis
- Endpoint `/api/ops/*` tanpa token → 401, peran salah → 403, akun desa di luar wilayahnya → 403.
- Password hanya tersimpan sebagai hash Argon2id; akun terkunci 15 menit setelah 10 gagal; login 5/menit/IP.
- Koordinat warga tidak muncul di log (disamarkan) dan hanya tersimpan sebagai titik bulat 3 desimal di cache.
- Klien MAGMA tidak pernah mengirim permintaan ke path di luar whitelist atau layer WMS di luar daftar resmi.
- Data simulasi tidak pernah keluar lewat endpoint data resmi dan tidak pernah dikirim ke topik `gt-kec-*`.

## Frontend — 13 Desember 2026

Pemeriksaan integrasi tambahan: 57 tes frontend, sepuluh tes F27, dan tiga tes gateway.
Uji browser terhadap build live dan backend fixture memakai CSP deployment: 28 tangkapan layar,
tanpa luapan horizontal atau error JavaScript pada halaman yang diperiksa.
Audit aksesibilitas ulang pada 18 halaman × dua lebar menghasilkan nol temuan otomatis.
Catatan check-in, jemput, zona dan laporan mandiri dipisahkan per sesi latihan.
Replay request_id dari wilayah lain ditolak; laporan agregat tidak memuat nama/kode keluarga.
Pip lingkungan uji diperbarui ke 26.3.1; npm audit dan pip-audit tidak menemukan kerentanan
pada pemeriksaan ini. Pemindaian direktori backend/IoT dengan gitleaks tidak menemukan rahasia.

npm audit terhadap package-lock.json menghasilkan 0 kerentanan setelah Vitest diperbarui ke 4.1.12. Pembaruan mengatasi temuan pada versi Vitest lama dan dependensi pengujian. Tidak ada temuan kritis pada dependensi frontend dalam hasil ini. Pemindaian direktori frontend menggunakan gitleaks v8.30.1 dengan redaksi menghasilkan “no leaks found”. Build produksi, ESLint dan 54 pengujian unit lulus, termasuk penyegaran token setelah 401, respons login/profil backend, pesan kesalahan FastAPI dan kontrak simulasi. Service worker hanya menyimpan aset statis pada origin aplikasi; endpoint API serta domain eksternal tidak masuk cache. Audit backend/IoT dikerjakan pemilik modul masing-masing.

### Pemeriksaan antarmuka

axe-core 4.14.1 dijalankan pada 20 halaman di lebar 360 dan 1440 px (40 pemeriksaan), dengan aturan WCAG 2 A/AA dan WCAG 2.1 AA. Satu temuan area gulir tabel logistik yang belum dapat difokuskan diperbaiki; pemeriksaan ulang tidak menemukan pelanggaran otomatis pada cakupan tersebut. Ini dilengkapi pemeriksaan manual fokus panel lapisan, Escape, reduced motion, hover, target sentuh dan hasil cetak. Pengujian keadaan kosong/gagal/kedaluwarsa memakai respons uji lokal, bukan jaringan MAGMA.

## IoT — `pip-audit` mesh-gateway (13 Des 2026)

```
$ cd iot/mesh-gateway && pip-audit -r requirements.txt
No known vulnerabilities found
```

Kontrol Kentongan Mesh yang diuji otomatis (`backend/tests/test_evac.py`, `iot/mesh-gateway/test_gateway.py`):
- `POST /api/ops/announce` tanpa `confirm: true` → 422, tidak ada pesan yang terbit ke MQTT.
- Hanya kecamatan dalam cakupan akun yang menerima pesan. Topik naik dengan id kecamatan atau node tidak sah ditolak.
- Teks mesh ≤ 200 byte dan selalu memuat `MAGMA-PVMBG bukan kanal resmi`. Gateway menolak pesan tanpa atribusi itu.
- Laporan "jalan putus" dari node berstatus *perlu verifikasi* dan tidak memengaruhi rute sebelum disetujui BPBD.
- Broker: TLS 8883, tanpa anonim, ACL per pengguna (`infra/mosquitto/`).
