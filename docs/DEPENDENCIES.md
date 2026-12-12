# Daftar Komponen dan Dependensi

Wajib: nama, versi, sumber, lisensi (Peraturan Bagian 6.5, Ketentuan Teknis Bagian 10). Versi diisi dari lockfile sebelum submit. Rencana awal ada di PRD Bagian 14.

## Backend (Python)
| Nama | Versi | Sumber | Lisensi |
|---|---|---|---|

## Frontend (npm)

Versi berikut dibaca dari paket terpasang dan dikunci oleh frontend/package-lock.json.

| Nama | Versi | Sumber | Lisensi |
|---|---|---|---|
| @fontsource-variable/figtree | 5.3.1 | https://www.npmjs.com/package/@fontsource-variable/figtree | OFL-1.1 |
| @fontsource-variable/jetbrains-mono | 5.3.1 | https://www.npmjs.com/package/@fontsource-variable/jetbrains-mono | OFL-1.1 |
| @tanstack/react-query | 5.108.7 | https://www.npmjs.com/package/@tanstack/react-query | MIT |
| @zxing/browser | 0.2.1 | https://www.npmjs.com/package/@zxing/browser | MIT |
| lucide-react | 0.577.0 | https://www.npmjs.com/package/lucide-react | ISC |
| maplibre-gl | 5.24.1 | https://www.npmjs.com/package/maplibre-gl | BSD-3-Clause |
| qrcode | 1.5.4 | https://www.npmjs.com/package/qrcode | MIT |
| react | 19.3.1 | https://www.npmjs.com/package/react | MIT |
| react-dom | 19.3.1 | https://www.npmjs.com/package/react-dom | MIT |
| react-router | 7.18.7 | https://www.npmjs.com/package/react-router | MIT |
| @eslint/js | 10.0.1 | https://www.npmjs.com/package/@eslint/js | MIT |
| @tailwindcss/vite | 4.3.5 | https://www.npmjs.com/package/@tailwindcss/vite | MIT |
| @testing-library/jest-dom | 6.10.0 | https://www.npmjs.com/package/@testing-library/jest-dom | MIT |
| @testing-library/react | 16.3.3 | https://www.npmjs.com/package/@testing-library/react | MIT |
| @testing-library/user-event | 14.6.15 | https://www.npmjs.com/package/@testing-library/user-event | MIT |
| @types/geojson | 7946.0.16 | https://www.npmjs.com/package/@types/geojson | MIT |
| @types/qrcode | 1.5.6 | https://www.npmjs.com/package/@types/qrcode | MIT |
| @types/react | 19.3.3 | https://www.npmjs.com/package/@types/react | MIT |
| @types/react-dom | 19.3.0 | https://www.npmjs.com/package/@types/react-dom | MIT |
| @vitejs/plugin-react | 5.2.0 | https://www.npmjs.com/package/@vitejs/plugin-react | MIT |
| eslint | 10.17.0 | https://www.npmjs.com/package/eslint | MIT |
| eslint-plugin-react-hooks | 7.1.1 | https://www.npmjs.com/package/eslint-plugin-react-hooks | MIT |
| eslint-plugin-react-refresh | 0.5.8 | https://www.npmjs.com/package/eslint-plugin-react-refresh | MIT |
| globals | 17.15.0 | https://www.npmjs.com/package/globals | MIT |
| jsdom | 26.1.0 | https://www.npmjs.com/package/jsdom | MIT |
| tailwindcss | 4.3.5 | https://www.npmjs.com/package/tailwindcss | MIT |
| typescript | 5.9.3 | https://www.npmjs.com/package/typescript | Apache-2.0 |
| typescript-eslint | 8.75.0 | https://www.npmjs.com/package/typescript-eslint | MIT |
| vite | 7.3.8 | https://www.npmjs.com/package/vite | MIT |
| vitest | 4.1.12 | https://www.npmjs.com/package/vitest | MIT |

### Sumber peta dan fixture frontend

| Sumber | Pemakaian | Lisensi dan atribusi |
|---|---|---|
| OpenFreeMap / OpenMapTiles | Peta vektor dan label jalan | Gaya BSD-3-Clause, data OpenStreetMap ODbL. Atribusi pada kontrol peta. https://openfreemap.org/ |
| NASA Blue Marble / GIBS | Citra historis pada pilihan Satelit | Data NASA terbuka, ucapan terima kasih NASA Blue Marble / GIBS pada peta. https://nasa-gibs.github.io/gibs-api-docs/access-basics/ |
| AWS Terrain Tiles | Relief terrarium | Data terbuka dengan atribusi Terrain Tiles / AWS Open Data dan sumber asal. https://registry.opendata.aws/terrain-tiles/ |
| OpenStreetMap / Overpass | Titik referensi dusun dalam contoh Merapi | ODbL 1.0. Kalitengah Lor node 10980585803, Kalitengah Kidul 10980585802, Srunen 10980585796, Petung 10980601905. Nama Kinahrejo/Pangukrejo mengikuti brief, dengan titik referensi Kanarejo 10979143110/Pangunrejo 10980601910. Titik referensi bukan koordinat rumah warga. |
| OpenStreetMap / OSRM demo | Fixture geometri rute dari Kalitengah Lor ke Wukirsari dan Argomulyo | Data OSM ODbL, perangkat OSRM BSD-2-Clause. Permintaan satu kali per tujuan/moda pada 13 Desember 2026, tidak dipanggil selama demo. https://routing.openstreetmap.de/ |
| Figtree, JetBrains Mono | Font yang disajikan lokal melalui Fontsource | SIL OFL 1.1 untuk font. |

Angka pengungsian dan seluruh keluarga merupakan data sintetis latihan. Lingkaran 5/7 km merupakan geometri contoh skenario. Data zona resmi pada mode live harus berasal dari backend melalui official_zone_geometry. Citra satelit merupakan latar historis dengan resolusi terbatas, sehingga pembacaan jalan rinci menggunakan peta vektor.

## Infrastruktur / runtime
| Nama | Versi | Sumber | Lisensi |
|---|---|---|---|

## IoT (firmware & perangkat lunak)
| Nama | Versi | Sumber | Lisensi |
|---|---|---|---|

## Data & API eksternal
| Nama | Sumber | Lisensi / ketentuan |
|---|---|---|
| API MAGMA Indonesia | PVMBG, https://magma.esdm.go.id | Sesuai ketentuan MAGMA API Hackathon 2026 & NDA |
| OpenStreetMap | https://www.openstreetmap.org | ODbL 1.0, atribusi "© OpenStreetMap contributors" |
