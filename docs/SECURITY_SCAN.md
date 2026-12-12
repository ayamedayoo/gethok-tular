# Hasil Pemindaian Kerentanan Dependensi

Diisi pada Minggu 13 Des 2026 (PRD Bagian 16) dengan keluaran:
- `pip-audit` (backend, iot/mesh-gateway)
- `npm audit` (frontend)
- `gitleaks detect` (seluruh riwayat Git)


## Frontend — 13 Desember 2026

npm audit terhadap package-lock.json menghasilkan 0 kerentanan setelah Vitest diperbarui ke 4.1.12. Pembaruan mengatasi temuan pada versi Vitest lama dan dependensi pengujian. Tidak ada temuan kritis pada dependensi frontend dalam hasil ini. Audit backend/IoT dikerjakan pemilik modul masing-masing.


Gitleaks 8.30.1 memindai 26 commit yang tersedia saat pemeriksaan. Dua temuan pada .env.example di commit awal berasal dari assignment MAGMA_SECRET_KEY kosong: pola regex melintasi baris ke nama variabel berikutnya. Nilai di baris tersebut diperiksa kosong. Pemindaian direktori frontend menghasilkan 0 temuan. Konfigurasi pemindai root belum diubah.
