# Fixture

Dipakai saat `MAGMA_MODE=fixture` (default pengembangan lokal). Klien MAGMA membaca file di sini, bukan memanggil API.

## `magma/` — dari dokumentasi resmi
Isi file berikut disalin dari **contoh respons di dokumentasi Postman MAGMA API** (publik), tanpa diubah:
`volcano_list`, `volcano_status_date`, `volcano_status`, `home_esdm`, `var_*`, `ven_*`, `vona_*`, `visual_*`, `gm_*`, `eq_*`,
`rektek`, `statistics`, `press_release*`, `provinces`, `cities.json`, `districts.json`, `wms_layers`, `cap_*`,
dan `my_location/-7.542_110.446.json` (titik Magelang).

Pengecualian: `login.json` memakai token palsu `fixture-token`.

## `magma/` — SINTETIS untuk wilayah demo
- `cities/{province_id}.json`, `districts/{city_id}.json`: wilayah demo (Sleman, Magelang, Lumajang).
- `my_location/{lat}_{lng}.json` selain titik Magelang: disusun dari bentuk respons asli untuk titik referensi kecamatan demo,
  diberi field `_fixture`. Teks yang tidak berasal dari dokumentasi ditandai `[FIXTURE SINTETIS]`.
- `my_location.json`: respons kosong untuk titik tanpa fixture.

Data sintetis **tidak pernah** dipakai di mode `live`.

## `simulation/`
Skenario Mode Simulasi (F12). Semua kejadian di sini fiktif dan selalu ditampilkan dengan tanda `simulated: true`.
