#!/bin/sh
# Jalankan sebagai root dari folder repo. CA lama tetap dipakai saat upgrade.
set -eu
umask 077
D=secrets/mosquitto
: "${DOMAIN:?set DOMAIN}"
: "${MQTT_PASSWORD:?set MQTT_PASSWORD}"

printf '%s\n' "$MQTT_PASSWORD" | sh infra/mosquitto/provision-user.sh backend
if [ ! -e "$D/ca.crt" ] && [ ! -e "$D/ca.key" ] && [ ! -e "$D/server.crt" ]; then
  openssl req -x509 -newkey rsa:3072 -nodes -days 825 -subj "/CN=Gethok Tular MQTT CA" \
    -keyout "$D/ca.key" -out "$D/ca.crt"
fi
if [ ! -s "$D/ca.crt" ] || [ ! -s "$D/ca.key" ]; then
  echo "Berkas CA MQTT belum lengkap. Pulihkan CA sebelum memperbarui sertifikat." >&2
  exit 1
fi
if [ ! -s "$D/server.key" ] ||
   ! openssl verify -CAfile "$D/ca.crt" -verify_hostname "$DOMAIN" "$D/server.crt" > /dev/null 2>&1 ||
   ! openssl verify -CAfile "$D/ca.crt" -verify_hostname mosquitto "$D/server.crt" > /dev/null 2>&1; then
  stage=$(mktemp -d "$D/.tls.XXXXXXXX")
  trap 'rm -f "$stage/server.key" "$stage/server.crt" "$stage/server.csr" "$stage/ext.cnf"; rmdir "$stage"' EXIT
  openssl req -newkey rsa:3072 -nodes -subj "/CN=$DOMAIN" -keyout "$stage/server.key" -out "$stage/server.csr"
  printf 'subjectAltName=DNS:%s,DNS:mosquitto\n' "$DOMAIN" > "$stage/ext.cnf"
  openssl x509 -req -in "$stage/server.csr" -CA "$D/ca.crt" -CAkey "$D/ca.key" \
    -days 825 -extfile "$stage/ext.cnf" -out "$stage/server.crt"
  mv "$stage/server.key" "$D/server.key"
  mv "$stage/server.crt" "$D/server.crt"
fi
chown 0:0 "$D/ca.key"
chmod 600 "$D/ca.key"
chown 1883:1883 "$D/ca.crt" "$D/server.crt" "$D/server.key"
chmod 644 "$D/ca.crt" "$D/server.crt"
chmod 600 "$D/server.key"
install -m 644 "$D/ca.crt" secrets/mqtt-ca.crt
echo "Salin $D/ca.crt ke perangkat dan gateway."
