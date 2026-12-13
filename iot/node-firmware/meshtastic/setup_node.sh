#!/usr/bin/env sh
# Konfigurasi satu papan Meshtastic sebagai node Kentongan Mesh.
# Pakai: PSK=base64:... NODE_NAME="Kalitengah Lor" ./setup_node.sh /dev/ttyUSB0
# PSK dibuat sekali per kecamatan: python -c "import os,base64;print('base64:'+base64.b64encode(os.urandom(32)).decode())"
set -eu
PORT="${1:?port serial}"
: "${PSK:?isi PSK channel kecamatan}"
: "${LORA_REGION:?isi nama region yang telah diperiksa pada firmware dan izin perangkat lokal}"
m() { meshtastic --port "$PORT" "$@"; sleep 2; }
m --set lora.region "$LORA_REGION"
m --set-owner "${NODE_NAME:-Kentongan}" --set-owner-short "${NODE_SHORT:-KTG}"
m --ch-index 0 --ch-set name kentongan --ch-set psk "$PSK" \
  --ch-set uplink_enabled false --ch-set downlink_enabled false
m --set external_notification.enabled true --set external_notification.alert_bell true \
  --set external_notification.output "${BUZZER_PIN:-25}" --set external_notification.output_ms 1000
m --set canned_message.enabled true --set canned_message.send_bell false
if [ -n "${REPORT_PIN:-}" ]; then
  m --set canned_message.allow_input_source scanAndSelect --set canned_message.inputbroker_pin_press "$REPORT_PIN"
fi
m --set-canned-message "GT1 Evakuasi selesai|GT2 Butuh jemput|GT3 Jalan putus|Latihan GT1 Evakuasi selesai|Latihan GT2 Butuh jemput|Latihan GT3 Jalan putus"
m --set telemetry.device_update_interval 900
echo "Selesai. Uji: kirim kabar simulasi dari dashboard, lalu tekan tombol lapor di node."
