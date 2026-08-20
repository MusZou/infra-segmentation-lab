#!/usr/bin/env bash
# Generates a real WireGuard keypair for the admin-bastion server and for one
# admin client, then renders wg0.conf files from the templates in
# templates/. Run this on any machine with wireguard-tools installed (`apt
# install wireguard-tools` / `brew install wireguard-tools`) — it does not
# need to run inside this sandbox (see docs/limitations.md for why the live
# encrypted tunnel is validated on a normal machine rather than in-session).
#
# Usage: ./generate-keys.sh <bastion-public-ip-or-dns> [vpn-subnet-cidr]
set -euo pipefail

command -v wg >/dev/null 2>&1 || { echo "wireguard-tools not found (apt install wireguard-tools)"; exit 1; }

ENDPOINT="${1:?usage: generate-keys.sh <bastion-public-ip-or-dns> [vpn-subnet-cidr]}"
VPN_SUBNET="${2:-172.20.4.0/24}"
SERVER_VPN_IP="${VPN_SUBNET%.*}.1"
CLIENT_VPN_IP="${VPN_SUBNET%.*}.10"

OUT="$(dirname "${BASH_SOURCE[0]}")/generated"
mkdir -p "$OUT"
umask 077

wg genkey | tee "$OUT/server_private.key" | wg pubkey > "$OUT/server_public.key"
wg genkey | tee "$OUT/client_private.key" | wg pubkey > "$OUT/client_public.key"

SERVER_PRIVATE=$(cat "$OUT/server_private.key")
SERVER_PUBLIC=$(cat "$OUT/server_public.key")
CLIENT_PRIVATE=$(cat "$OUT/client_private.key")
CLIENT_PUBLIC=$(cat "$OUT/client_public.key")

sed -e "s#{{SERVER_PRIVATE_KEY}}#${SERVER_PRIVATE}#" \
    -e "s#{{CLIENT_PUBLIC_KEY}}#${CLIENT_PUBLIC}#" \
    -e "s#{{SERVER_VPN_IP}}#${SERVER_VPN_IP}#" \
    -e "s#{{CLIENT_VPN_IP}}#${CLIENT_VPN_IP}#" \
    -e "s#{{VPN_SUBNET}}#${VPN_SUBNET}#" \
    "$(dirname "${BASH_SOURCE[0]}")/templates/server.conf.template" > "$OUT/wg0-server.conf"

sed -e "s#{{CLIENT_PRIVATE_KEY}}#${CLIENT_PRIVATE}#" \
    -e "s#{{SERVER_PUBLIC_KEY}}#${SERVER_PUBLIC}#" \
    -e "s#{{SERVER_ENDPOINT}}#${ENDPOINT}#" \
    -e "s#{{CLIENT_VPN_IP}}#${CLIENT_VPN_IP}#" \
    -e "s#{{VPN_SUBNET}}#${VPN_SUBNET}#" \
    "$(dirname "${BASH_SOURCE[0]}")/templates/client.conf.template" > "$OUT/wg0-client.conf"

echo "Generated:"
echo "  $OUT/wg0-server.conf  -> deploy as /etc/wireguard/wg0.conf on admin-bastion"
echo "  $OUT/wg0-client.conf  -> deploy as /etc/wireguard/wg0.conf on the admin's machine"
echo ""
echo "generated/ is gitignored on purpose: these are real key material once you"
echo "run this script, never commit them (see SECURITY-NOTE.md)."
