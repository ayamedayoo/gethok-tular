#!/bin/sh
# Jalankan sebagai root dari folder repo. Baca satu baris password dari stdin.
set -eu
umask 077
export LC_ALL=C
D=secrets/mosquitto

usage() {
  echo "Pemakaian: $0 backend | gateway KECAMATAN | node KECAMATAN NODE_ID" >&2
  exit 2
}

case "${1:-}" in
  backend) [ "$#" -eq 1 ] || usage; account=backend ;;
  gateway | node)
    role="$1"
    region="${2:-}"
    case "$region" in '' | *[!0-9]*) usage ;; esac
    if [ "$role" = gateway ]; then
      [ "$#" -eq 2 ] || usage
      account="gateway-$region"
    else
      [ "$#" -eq 3 ] || usage
      node="$3"
      case "$node" in '' | *[!A-Za-z0-9_-]*) usage ;; esac
      case "$node" in *[A-Za-z0-9]*) ;; *) usage ;; esac
      [ "${#node}" -le 20 ] || usage
      account="node-$region-$node"
    fi
    ;;
  *) usage ;;
esac

if [ "$(id -u)" -ne 0 ]; then
  echo "Jalankan sebagai root agar berkas dapat dibaca broker Docker (UID 1883)." >&2
  exit 1
fi
if [ -t 0 ]; then
  echo "Berikan password melalui stdin dari berkas dengan akses terbatas." >&2
  exit 2
fi
password=
IFS= read -r password || :
case "$password" in
  '' | *[![:graph:][:blank:]]*) echo "Masukkan password satu baris tanpa karakter kontrol." >&2; exit 2 ;;
esac

mkdir -p "$D"
chown 0:1883 "$D"
chmod 750 "$D"
stage="$D/.provision"
if ! mkdir "$stage"; then
  echo "Proses provisioning lain mungkin sedang berjalan ($stage)." >&2
  exit 1
fi
cleanup() {
  rm -f "$stage/passwd" "$stage/acl"
  rmdir "$stage"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

if [ -f "$D/passwd" ]; then
  awk -F: '$1 != "gateway" && $1 != "node"' "$D/passwd" > "$stage/passwd"
else
  touch "$stage/passwd"
fi
printf '%s\n%s\n' "$password" "$password" |
  docker run --rm -i --user 0:0 -v "$PWD/$stage:/s" --entrypoint mosquitto_passwd \
    eclipse-mosquitto:2.0.20 /s/passwd "$account" > /dev/null
unset password

cp infra/mosquitto/acl "$stage/acl"
awk -F: '/^(gateway-[0-9]+:|node-[0-9]+-[A-Za-z0-9_-]+:)/ {print $1}' "$stage/passwd" |
  while IFS= read -r user; do
    suffix=
    case "$user" in
      gateway-*) region="${user#gateway-}" ;;
      node-*) scope="${user#node-}"; region="${scope%%-*}"; suffix="/${scope#*-}" ;;
    esac
    base="gt/v1/$region"
    printf '\nuser %s\n' "$user"
    printf 'topic read %s/down/alert\ntopic read %s/down/sound\n' "$base" "$base"
    printf 'topic write %s/up/ack%s\ntopic write %s/up/report%s\ntopic write %s/up/node%s\n' \
      "$base" "$suffix" "$base" "$suffix" "$base" "$suffix"
  done >> "$stage/acl"

chown 1883:1883 "$stage/passwd" "$stage/acl"
chmod 600 "$stage/passwd" "$stage/acl"
mv "$stage/acl" "$D/acl"
mv "$stage/passwd" "$D/passwd"
printf 'Akun MQTT %s siap. Muat ulang broker jika sudah berjalan.\n' "$account"
