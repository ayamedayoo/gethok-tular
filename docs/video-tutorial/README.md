# Video tutorial Gethok Tular (HyperFrames)

Sumber video demo yang diputar dari beranda (`frontend/public/demo/tutorial-gethok-tular.mp4`, 71 detik, 1920×1080, tanpa suara, teks Indonesia di `tutorial-gethok-tular.vtt`).

Cara membuat ulang:

1. Jalankan frontend mode contoh (`VITE_API_MODE=mock`), lalu `node tangkap.mjs` untuk memotret layar aplikasi ke `assets/` (ubah `BASE` dan path keluaran bila perlu).
2. Salin `frontend/public/visual/*.jpg` ke `assets/`.
3. `python buat_adegan.py` menulis `index.html` dan `compositions/*.html` (ubah path `P`).
4. `npx hyperframes check` lalu `npx hyperframes render --crf 27 -o tutorial-gethok-tular.mp4`.

Visual pihak ketiga: lukisan Raden Saleh *Merapi* (1865, domain publik) dan foto AusAID/Jeong Park (CC BY 2.0). Lihat `frontend/public/visual/KREDIT.md`.
