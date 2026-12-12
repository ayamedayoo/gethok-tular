#!/bin/sh
# Jalankan SEKALI di server dari folder repo: sh infra/mosquitto/gen-secrets.sh
# Membuat CA + sertifikat server MQTT dan file password (backend, gateway) di secrets/mosquitto/.
set -eu
D=secrets/mosquitto
mkdir -p "$D"
: "${DOMAIN:?set DOMAIN}"; : "${MQTT_PASSWORD:?set MQTT_PASSWORD}"; : "${MQTT_GATEWAY_PASSWORD:?set MQTT_GATEWAY_PASSWORD}"
openssl req -x509 -newkey rsa:3072 -nodes -days 825 -subj "/CN=Gethok Tular MQTT CA" -keyout "$D/ca.key" -out "$D/ca.crt"
openssl req -newkey rsa:3072 -nodes -subj "/CN=$DOMAIN" -keyout "$D/server.key" -out "$D/server.csr"
printf "subjectAltName=DNS:%s\n" "$DOMAIN" > "$D/ext.cnf"
openssl x509 -req -in "$D/server.csr" -CA "$D/ca.crt" -CAkey "$D/ca.key" -CAcreateserial -days 825 -extfile "$D/ext.cnf" -out "$D/server.crt"
docker run --rm -v "$PWD/$D:/s" eclipse-mosquitto:2.0.20 sh -c \
  "touch /s/passwd && mosquitto_passwd -b /s/passwd backend '$MQTT_PASSWORD' && mosquitto_passwd -b /s/passwd gateway '$MQTT_GATEWAY_PASSWORD'"
chmod 600 "$D"/*.key "$D/passwd"
chown -R 1883:1883 "$D" 2>/dev/null || echo "Jalankan: sudo chown -R 1883:1883 $D (user mosquitto di kontainer)"
echo "Selesai. Salin $D/ca.crt ke komputer gateway (bukan kunci privatnya)."
