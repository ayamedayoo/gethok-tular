# Konfigurasi node Meshtastic (jalur utama)

Node desa memakai firmware Meshtastic resmi (GPL-3.0) tanpa modifikasi. Semua pengaturan lewat CLI `meshtastic`
(`pip install meshtastic`) atau aplikasi Meshtastic. Jalankan `setup_node.sh` untuk papan gateway dan node di
kecamatan yang sama, dengan PSK yang sama. Tentukan `LORA_REGION` berdasarkan pilihan pada versi firmware dan
izin perangkat setempat. Isi `REPORT_PIN` jika papan memakai tombol eksternal dalam mode *scan and select*.
Tanpa pin eksternal, pakai menu yang didukung papan atau aplikasi Meshtastic.

| Pengaturan | Nilai | Alasan |
|---|---|---|
| Region LoRa | sesuai firmware dan izin perangkat | Periksa dengan CLI atau aplikasi sebelum mengaktifkan radio. |
| Channel 0 `kentongan` | primer privat, PSK acak 256-bit per kecamatan | Preset tombol dikirim ke channel primer. Gateway memakai `--channel 0` (default). |
| Peran gateway | `CLIENT` | Terhubung USB ke komputer gateway. |
| Peran node desa | `CLIENT` (atau `ROUTER` untuk titik tinggi yang hanya meneruskan) | |
| External Notification | aktif, pin buzzer, `alert_bell: true` | Pesan berawalan BEL (`\a`) dari perintah bunyi menyalakan output. Pesan kabar biasa hanya bunyi pendek. |
| Canned Message | `GT1 Evakuasi selesai`, `GT2 Butuh jemput`, `GT3 Jalan putus` dan varian berawalan `Latihan ` | Tiap judul adalah satu preset. Gateway mengambil identitas pengirim dari paket radio. |

Format pesan (≤ 200 byte, PRD Bagian 12):

```
GT|A1F3|MERAPI L3|Dalam radius 7km dr puncak G. Merapi|13/12 02:45|MAGMA-PVMBG bukan kanal resmi
GTR|!a1b2c3|2|5|-7.601,110.452      (laporan: kode, jumlah orang, lokasi opsional)
GTA|!a1b2c3|A1F3                    (tanda terima kabar A1F3)
```


Bila perangkat masih memakai channel sekunder dari konfigurasi lama, program ulang seluruh papan di kecamatan
bersamaan agar tombol laporan menuju channel privat. Preset `Latihan` memerlukan pengumuman untuk sesi aktif pada
gateway yang sama. Preset tombol hanya membawa jenis laporan. Kirim format `GTR` lengkap jika ingin menyertakan
lokasi jalan putus untuk diverifikasi.
