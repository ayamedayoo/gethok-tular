# Contoh respons API evakuasi dan Kentongan Mesh (issue #17)

Dibuat otomatis dari backend sungguhan, dengan data sintetis (seed demo, mode simulasi "Merapi naik Awas", fixture MAGMA)
dan Valhalla tiruan:

```sh
cd backend && GEN_CONTOH=1 pytest tests/test_contoh_respons.py
```

Semua respons memakai amplop `{data, attribution, simulated}`. Daftar endpoint lengkap ada di `/docs` (OpenAPI) backend.

| File | Endpoint | Catatan untuk frontend |
|---|---|---|
| `public_volcano_LWK.json` | `GET /api/public/volcanoes/{code}` | field baru `official_zone`, `official_zone_geometry`, `official_zone_label`, `zone_mismatch` (tampilkan kedua teks apa adanya) |
| `public_zones.json` | `GET /api/public/zones` | hanya zona `disetujui`; tiap zona punya `label` yang wajib tampil di peta |
| `public_route_dalam_zona.json` | `GET /api/public/route?from=lat,lng&mode=foot` | `origin_in_zone: true` → dua leg, `exit_point`; `note` wajib tampil |
| `public_route_luar_zona.json` | `GET /api/public/route?...&mode=car` | satu leg |
| `public_shelters.json` | `GET /api/public/shelters` | `occupancy_level` hijau/kuning/merah, `alternatives` bila > 90% atau di dalam zona |
| `ops_zones_draf.json`, `ops_zone_approve.json` | `GET /api/ops/zones?status=draf`, `POST /api/ops/zones/{id}/approve` `{confirm:true}` | draf tidak memengaruhi rute sampai disetujui |
| `ops_road_blocks.json` | `GET /api/ops/road-blocks` | laporan node mesh masuk sebagai `perlu_verifikasi` |
| `ops_checkin.json`, `ops_checkins.json`, `ops_household.json` | `POST/GET /api/ops/checkins`, `GET /api/ops/households/{kode}` | `request_id` membuat check-in idempoten (aman diulang saat offline) |
| `ops_vulnerable.json`, `ops_vehicles.json`, `ops_pickups_plan.json` | `GET /api/ops/vulnerable`, `GET /api/ops/vehicles`, `POST /api/ops/pickups/plan` | perhentian dikelompokkan per rumah (`stops[].persons[]`), bukan per orang |
| `ops_announce_preview.json`, `ops_announce.json` | `GET /api/ops/announce/preview`, `POST /api/ops/announce` `{alert_id, confirm:true}` | tampilkan teks preview di dialog konfirmasi |
| `ops_mesh_nodes.json`, `ops_mesh_reports.json` | `GET /api/ops/mesh/nodes`, `GET /api/ops/mesh/reports` | `ack` = node sudah menerima kabar terakhir |
