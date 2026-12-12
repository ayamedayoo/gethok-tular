# frontend

React + Vite + TypeScript + Tailwind CSS + MapLibre GL JS. Pemilik: **William**.

## Menjalankan

```bash
cd frontend
cp .env.example .env      # default VITE_API_MODE=mock, tidak butuh backend
npm install
npm run dev               # http://localhost:5173
```

| Perintah | Fungsi |
|---|---|
| `npm run dev` | Server pengembangan |
| `npm run build` | Cek tipe + build produksi ke `dist/` |
| `npm test` | Unit test (Vitest) |
| `npm run lint` | ESLint |

## Aturan yang dijaga di frontend

- Browser **tidak pernah** memanggil API MAGMA. Semua data lewat backend Gethok Tular (`VITE_API_BASE_URL`). Pengecualian: tile layer WMS resmi untuk render peta, sesuai izin panitia, dengan batas zoom 8–15.
- Setiap tampilan data bencana memakai `SourceBadge`.
- Saat mode simulasi aktif, `SimulationWatermark` tampil di seluruh layar.
- Tidak ada logo PVMBG, Badan Geologi, atau Kementerian ESDM.

Desain dan alasannya: [DESIGN.md](DESIGN.md). Kontrak API: PRD Bagian 11.
