# Konfigurasi node Meshtastic (jalur utama)

Node desa memakai firmware Meshtastic resmi (GPL-3.0) tanpa modifikasi. Semua pengaturan lewat CLI `meshtastic`
(`pip install meshtastic`) atau aplikasi Meshtastic. Jalankan `setup_node.sh` sekali per papan.

| Pengaturan | Nilai | Alasan |
|---|---|---|
| Region LoRa | pita Indonesia 920–923 MHz | Sesuai alokasi Kominfo/Komdigi untuk LoRa. Pada firmware terbaru pilihannya bernama `ID_923` (periksa `meshtastic --info`; nama bisa berbeda antar versi). |
| Channel 0 | bawaan (publik) | Tidak dipakai untuk kabar. |
| Channel 1 `kentongan` | PSK acak 256-bit per kecamatan | Pesan kabar dan laporan hanya terbaca node satu kecamatan. |
| Peran gateway | `CLIENT` | Terhubung USB ke komputer gateway. |
| Peran node desa | `CLIENT` (atau `ROUTER` untuk titik tinggi yang hanya meneruskan) | |
| External Notification | aktif, pin buzzer, `alert_bell: true` | Pesan berawalan BEL (`\a`) dari perintah bunyi menyalakan output. Pesan kabar biasa hanya bunyi pendek. |
| Canned Message | `GTR\|-\|1\|` `GTR\|-\|2\|` `GTR\|-\|3\|` | Tombol lapor: aman / butuh jemput / jalan putus. Gateway memakai id radio pengirim sebagai node_id (tanda `-`). |

Format pesan (≤ 200 byte, PRD Bagian 12):

```
GT|A1F3|MERAPI L3|Dalam radius 7km dr puncak G. Merapi|13/12 02:45|MAGMA-PVMBG bukan kanal resmi
GTR|!a1b2c3|2|5|-7.601,110.452      (laporan: kode, jumlah orang, lokasi opsional)
GTA|!a1b2c3|A1F3                    (tanda terima kabar A1F3)
```
