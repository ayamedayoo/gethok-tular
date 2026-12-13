#!/bin/sh
# Uji TLS dan izin topik dengan broker Docker dan kredensial sementara.
set -eu
repo=$(pwd)
stage=$(mktemp -d)
broker=
cleanup() {
  if [ -n "$broker" ]; then
    docker rm -f "$broker" > /dev/null
  fi
  sudo find "$stage/secrets/mosquitto" -maxdepth 1 -type f -delete
  sudo rm -f "$stage/secrets/mqtt-ca.crt"
  sudo rmdir "$stage/secrets/mosquitto" "$stage/secrets"
  rm -f "$stage/infra/mosquitto/"*
  rmdir "$stage/infra/mosquitto" "$stage/infra" "$stage"
}
trap cleanup EXIT
mkdir -p "$stage/infra/mosquitto" "$stage/secrets"
chmod 755 "$stage/secrets"
cp infra/mosquitto/acl infra/mosquitto/provision-user.sh infra/mosquitto/gen-secrets.sh \
  infra/mosquitto/mosquitto.conf "$stage/infra/mosquitto/"
cd "$stage"

export MQTT_TEST_BACKEND=$(openssl rand -hex 24)
export MQTT_TEST_GATEWAY=$(openssl rand -hex 24)
export MQTT_TEST_NODE=$(openssl rand -hex 24)
sudo env DOMAIN=localhost MQTT_PASSWORD="$MQTT_TEST_BACKEND" sh infra/mosquitto/gen-secrets.sh
printf '%s\n' "$MQTT_TEST_GATEWAY" | sudo sh infra/mosquitto/provision-user.sh gateway 3404170
printf '%s\n' "$MQTT_TEST_NODE" | sudo sh infra/mosquitto/provision-user.sh node 3404180 wifi-tes
broker=$(docker run -d -p 127.0.0.1::8883 \
  -v "$stage/infra/mosquitto/mosquitto.conf:/mosquitto/config/mosquitto.conf:ro" \
  -v "$stage/secrets/mosquitto:/mosquitto/secrets:ro" eclipse-mosquitto:2.0.20)
port=$(docker port "$broker" 8883/tcp | cut -d: -f2)
if ! python "$repo/scripts/test_mqtt_acl.py" "$port" "$stage/secrets/mqtt-ca.crt"; then
  docker logs "$broker"
  exit 1
fi
