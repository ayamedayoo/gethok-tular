# Kanal SMS, WhatsApp, videotron, dan pengeras suara

Tidak semua warga desa punya HP pintar, paket data, atau WhatsApp. Gethok Tular meneruskan kabar yang sama
(teks verbatim, sumber, kode cek, keterangan bukan kanal resmi) lewat beberapa kanal sekaligus:

| Kanal | Perangkat warga | Butuh internet di sisi warga? | Biaya | Lisensi |
|---|---|---|---|---|
| Push ntfy | HP Android/iOS | ya | gratis | Apache-2.0 / GPL-2.0 |
| **SMS** | HP apa pun, termasuk HP jadul | tidak | pulsa SMS gerbang desa | SMS Gateway for Android, Apache-2.0 |
| **WhatsApp** | WhatsApp | ya | tarif percakapan Meta | WhatsApp Business Cloud API (proprietary, opsional) |
| Kentongan Mesh | node LoRa + pengeras suara | tidak | perangkat sekali beli | Meshtastic GPL-3.0 |
| **Kentongan Suara Digital** | HP apa pun yang punya peramban dan mikrofon | tidak | gratis | kode sendiri |
| **Papan videotron/TV desa** | layar publik | tidak | listrik | kode sendiri |

## 1. SMS lewat HP Android di kantor desa
1. Pasang **SMS Gateway for Android** (https://github.com/capcom6/android-sms-gateway, Apache-2.0) di HP Android
   dengan kartu SIM biasa. Pakai paket SMS operator; tidak perlu kontrak dengan operator.
2. Aktifkan *Local server* (HP dan server di jaringan yang sama) atau *Cloud/Private server*.
3. Isi `.env` server:
   ```
   SMS_GATEWAY_URL=http://<ip-hp>:8080        # atau https://api.sms-gate.app/3rdparty/v1
   SMS_GATEWAY_USER=...
   SMS_GATEWAY_PASSWORD=...
   KANAL_WEBHOOK_TOKEN=<acak panjang>
   KANAL_SMS_NUMBER_DISPLAY=0812xxxxxxx         # nomor HP gerbang yang diumumkan ke warga
   ```
4. Daftarkan webhook SMS masuk di aplikasi gateway: event `sms:received`, URL
   `https://<domain>/api/kanal/sms/<KANAL_WEBHOOK_TOKEN>`.
5. Warga mengirim SMS ke nomor gerbang:
   - `DAFTAR CANGKRINGAN` → kabar untuk kecamatan itu
   - `DAFTAR GUNUNG MERAPI` → kabar satu gunung (wisatawan, pendaki, sopir jip)
   - `BERHENTI` → berhenti semua langganan
   - `CEK A1F3C2D4` → cek keaslian pesan
6. Perangkat desa bisa mendaftarkan warga yang tidak bisa mengetik (lansia, disabilitas) di dasbor petugas
   **setelah warga setuju**. Kotak persetujuan wajib dicentang.

Pesan SMS dipotong rapi di batas kalimat sampai 306 karakter (2 SMS GSM-7). Karakter yang memaksa UCS-2 diganti
supaya satu SMS tetap 153 karakter. Kode cek selalu ada, sehingga isi lengkap bisa dicek di `/cek`.

## 2. WhatsApp (opsional)
WhatsApp Business Cloud API adalah layanan Meta yang berbayar dan bukan open source, jadi sifatnya opsional.
- Buat templat pesan `gethok_kabar` (bahasa `id`) dengan 3 parameter: `{{1}}` judul, `{{2}}` isi, `{{3}}` kode cek.
  Kirim templat untuk ditinjau Meta.
- Isi `WA_PHONE_NUMBER_ID`, `WA_ACCESS_TOKEN`, `WA_APP_SECRET`, `WA_VERIFY_TOKEN`.
- Webhook Meta mengarah ke `https://<domain>/api/kanal/wa`. Tanda tangan `X-Hub-Signature-256` diperiksa.
- Warga membalas `DAFTAR ...` / `BERHENTI` di WhatsApp, sama seperti SMS.

## 3. Privasi
- Nomor HP disimpan terenkripsi (Fernet). Pencarian memakai HMAC-SHA256, bukan nomor asli.
  Dasbor hanya menampilkan 4 digit terakhir.
- Kabar **simulasi** tidak pernah dikirim ke pelanggan, hanya ke nomor uji tim di `KANAL_SIM_NUMBERS`.
- Setiap pengiriman dicatat di `alert_deliveries` (kanal `sms`/`wa`, jumlah nomor, berhasil/gagal) dan ikut
  dihitung di ukuran keberhasilan `/api/public/impact`.

## 4. Papan videotron atau TV desa
- Buka `https://<domain>/papan/<kode kecamatan 7 digit>` di mini-PC atau Android TV box yang tersambung ke
  videotron/TV lewat HDMI. Pakai mode layar penuh/kiosk (mis. `chromium --kiosk`).
- Isi papan: kabar terakhir, level gunung **diteruskan apa adanya dari MAGMA**, pengungsian dan titik kumpul,
  cara daftar SMS, dan teks berjalan berisi sumber serta keterangan bukan kanal resmi.
  Papan diperbarui lewat SSE dan memuat ulang data tiap 30 detik.
- Pengendali videotron yang hanya menerima gambar bisa mengambil tangkapan layar halaman ini secara berkala.

## 5. Kentongan Suara Digital (pengeras suara masjid/balai desa)
- Di dasbor petugas, unduh `GET /api/ops/kentongan-data?alert_id=...&region_id=...&dengan_suara=true`.
  Isinya WAV: pengumuman suara (eSpeak NG) diikuti sinyal data ±10 detik.
- Putar lewat pengeras suara. Warga membuka `/dengar`, menekan *Mulai mendengar*, dan HP menampilkan gunung,
  waktu terbit, wilayah, dan kode cek, tanpa internet.
- Modulasi: 16-FSK 1875–3750 Hz, simbol 100 ms, CRC-16. Pesan rusak ditolak, tidak pernah ditampilkan.
  Suara diolah di HP, tidak direkam dan tidak dikirim.
