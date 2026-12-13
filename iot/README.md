# Kentongan Mesh (IoT)

Kentongan Mesh meneruskan kabar MAGMA ke desa lewat jaringan radio LoRa Meshtastic. Jaringan ini tetap jalan saat
internet dan sinyal seluler padam di lereng gunung. Node menampilkan kabar di layar dan berbunyi pendek. Pengeras
suara baru berbunyi setelah perangkat desa menekan tombol **UMUMKAN**. Kontrak teknisnya ada di PRD F13, F14 dan
Bagian 12.

```
Dashboard ──(konfirmasi)──► Backend ──MQTT/TLS──► Mosquitto ──► gateway.py ──USB──► papan LoRa gateway
                                ▲                                     │                    │  LoRa 920–923 MHz
                                └──────── gt/v1/{kec}/up/* ◄──────────┘          node desa ◄┘  (OLED, buzzer, relay, tombol)
```

| Folder | Isi | Lisensi |
|---|---|---|
| `mesh-gateway/` | `gateway.py` MQTT ↔ Meshtastic, mode `--fake` untuk demo tanpa radio, uji parser | GPL-3.0-or-later (pustaka `meshtastic` GPL-3.0) |
| `node-firmware/meshtastic/` | konfigurasi node Meshtastic (jalur utama) | MIT |
| `node-firmware/kentongan_wifi/` | firmware cadangan ESP32 + WiFi + MQTT, bila papan LoRa belum ada | MIT |

## Topik MQTT

| Arah | Topik | Isi |
|---|---|---|
| turun | `gt/v1/{kec}/down/alert` | `{alert_id, short_code, mesh_text, node_group, simulated}`. Dikirim hanya setelah operator menekan Umumkan dan mengonfirmasi. |
| turun | `gt/v1/{kec}/down/sound` | `{alert_id, short_code, node_id, pattern, simulated}`. Perintah terkonfirmasi untuk kabar operasi. `node_id: null` untuk grup atau ID node untuk tujuan tunggal. |
| naik | `gt/v1/{kec}/up/ack` | `{node_id, alert_id}` |
| naik | `gt/v1/{kec}/up/report` | `{node_id, message_id, code 1–3, people, lat, lng, raw}`. Kode 3 dengan koordinat membuat kandidat jalan putus untuk diverifikasi BPBD. Untuk laporan latihan, gateway menyertakan `simulated: true` dan `simulation_run` dari pengumuman sesi. |
| naik | `gt/v1/{kec}/up/node` | `{node_id, battery}` |

Tabel untuk pesan naik berlaku pada gateway LoRa. Node WiFi selalu menambahkan `/{node_id}` ke topik naik,
misalnya `gt/v1/3404170/up/report/wifi-kalitengah`.

Satu pengiriman laporan memiliki satu `message_id`. Pertahankan ID saat MQTT mengirim ulang. Gateway
mempertahankan ID laporan untuk pengiriman ulang paket radio yang sama selama lima menit. Node WiFi dan
laporan tiruan membuat ID baru untuk setiap laporan.
Gateway lama yang masih mengirim `rx_at` dilindungi dari pengiriman ulang dengan waktu penerimaan yang sama.
Payload lama tanpa ID dan waktu penerimaan tetap diterima selama masa transisi.

Broker mewajibkan TLS (port 8883) dan memakai ACL per akun. Gateway memakai akun `gateway-<kec>` dan
`MQTT_GATEWAY_PASSWORD` dari penyimpanan rahasia saat menjalankan `gateway.py`. Node WiFi memakai akun
`node-<kec>-<node_id>` dan password perangkatnya di `secrets.h`. Ikuti
[panduan pembuatan akun](../infra/README.md#akun-perangkat-mqtt-per-kecamatan). `{kec}` adalah id kecamatan,
misalnya `3404170` untuk Cangkringan. Teks kabar selalu diakhiri `MAGMA-PVMBG bukan kanal resmi`. Pesan simulasi
diawali `[SIMULASI]`. Kabar latihan masih bisa ditampilkan dan memicu buzzer pendek. Relay pengeras suara hanya
dipakai untuk kabar operasi. Pada ESP32 WiFi, timer satu kali mematikan relay walaupun loop sambung ulang sedang
menunggu. Perbarui backend, gateway, dan firmware WiFi bersama agar protokol bunyi cocok.

Jalankan satu gateway radio per kecamatan. Gunakan channel primer privat yang sama di semua papan pada jaringan itu.
Untuk langkah pemrograman ulang dan tombol laporan, lihat [konfigurasi Meshtastic](node-firmware/meshtastic/README.md).

## Demo tanpa papan LoRa

```sh
docker run --rm -d -p 1883:1883 eclipse-mosquitto:2 mosquitto -c /mosquitto-no-auth.conf   # broker lokal tanpa TLS, hanya pengembangan
cd iot/mesh-gateway && pip install paho-mqtt
python gateway.py --host localhost --port 1883 --no-tls --fake --region 3404170
# backend: MQTT_ENABLED=true MQTT_TLS=false MQTT_HOST=localhost MQTT_PORT=1883
```

Langkah demo:

1. Di dashboard Desa, aktifkan simulasi, lalu tekan **Umumkan ke Kentongan** dan konfirmasi.
2. Teks kabar muncul di terminal sebagai layar node.
3. Ketik `GTR|!node-a|3|0|-7.640,110.450` di terminal. Gateway tiruan mengaitkan laporan ke sesi latihan yang diumumkan di langkah 1.

## Perangkat per node (perkiraan, PRD 14.3)

| Komponen | Jumlah | Catatan |
|---|---|---|
| Papan LoRa ESP32 920–923 MHz (mis. Heltec V3 / LilyGO T-Beam) | 1 | pilih varian 915/923 MHz, bukan 433/868 |
| Antena 923 MHz + kabel | 1 | dipasang setinggi mungkin |
| OLED 0,96" SSD1306 | 1 | sudah ada di Heltec V3 |
| Buzzer aktif 5 V | 1 | |
| Modul relay 1 kanal + kabel ke amplifier toa masjid/balai | 1 | relay hanya memicu, tidak membawa arus speaker |
| Tombol tekan (UMUMKAN, LAPOR) | 2 | |
| Panel surya 10 Wp + controller + baterai 18650/aki kecil | 1 set | untuk lokasi tanpa listrik stabil |
| Kotak tahan air IP65 | 1 | |

## Pengkabelan (firmware cadangan WiFi)

| ESP32 | Ke |
|---|---|
| GPIO21 / GPIO22 | OLED SDA / SCL |
| GPIO25 | buzzer (+) |
| GPIO26 | IN relay |
| GPIO32 | tombol UMUMKAN ke GND |
| GPIO33 | tombol LAPOR ke GND (tekan 1×/2×/3× = aman / butuh jemput / jalan putus) |

## Catatan regulasi

Perangkat LoRa di Indonesia memakai pita 920–923 MHz dan wajib bersertifikat. Daya pancar mengikuti batas yang berlaku.
Pastikan nama region di firmware Meshtastic sesuai pita ini; namanya berbeda antar versi firmware. Kentongan Mesh
bukan kanal peringatan resmi. Perintah evakuasi tetap dari PVMBG, BPBD dan pemerintah daerah.
