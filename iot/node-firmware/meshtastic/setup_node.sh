#!/usr/bin/env sh
# Konfigurasi satu papan Meshtastic sebagai node Kentongan Mesh.
# Pakai: PSK=base64:... NODE_NAME="Kalitengah Lor" ./setup_node.sh /dev/ttyUSB0
# PSK dibuat sekali per kecamatan: python -c "import os,base64;print('base64:'+base64.b64encode(os.urandom(32)).decode())"
set -eu
PORT="${1:?port serial}"
: "${PSK:?isi PSK channel kecamatan}"
REGION_NAME="${LORA_REGION:-ID_923}"   # periksa nama region pita 920-923 MHz di versi firmware Anda
m() { meshtastic --port "$PORT" "$@"; sleep 2; }
m --set lora.region "$REGION_NAME"
m --set-owner "${NODE_NAME:-Kentongan}" --set-owner-short "${NODE_SHORT:-KTG}"
m --ch-add kentongan
m --ch-index 1 --ch-set psk "$PSK"
m --set external_notification.enabled true --set external_notification.alert_bell true \
  --set external_notification.output "${BUZZER_PIN:-25}" --set external_notification.output_ms 1000
m --set canned_message.enabled true --set canned_message.allow_input_source rotEnc1
m --set-canned-message "GTR|-|1||GTR|-|2||GTR|-|3|"
m --set telemetry.device_update_interval 900
echo "Selesai. Uji: kirim kabar simulasi dari dashboard, lalu tekan tombol lapor di node."
