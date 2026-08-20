#!/bin/bash
# Entrypoint for the fw-gateway container: brings up routing, loads the
# nftables ruleset, and (in "hardened" mode only) starts Suricata.
#
# FW_MODE (env var, set per topology in docker-compose):
#   "flat"      -> not used (T1 has no fw-gateway at all, single flat network)
#   "segmented" -> routing + nftables only (T2)
#   "hardened"  -> routing + nftables + Suricata (T3)
set -euo pipefail

echo "[fw-gateway] starting, FW_MODE=${FW_MODE:-segmented}"

# --- Routing: this host's entire job is to forward between zones, so
# ip_forward=1 here is correct and justified (contrast: every other host in
# the lab has it explicitly disabled, see ansible/roles/common-cis).
sysctl -w net.ipv4.ip_forward=1 >/dev/null

# --- CIS-aligned network parameters (CIS Ubuntu 24.04 LTS Benchmark §3.3,
# "Network Kernel Parameters") applied even on the router itself, where they
# don't conflict with its routing function:
sysctl -w net.ipv4.conf.all.accept_source_route=0 >/dev/null 2>&1 || true
sysctl -w net.ipv4.conf.default.accept_source_route=0 >/dev/null 2>&1 || true
sysctl -w net.ipv4.conf.all.accept_redirects=0 >/dev/null 2>&1 || true
sysctl -w net.ipv4.conf.default.accept_redirects=0 >/dev/null 2>&1 || true
sysctl -w net.ipv4.conf.all.send_redirects=0 >/dev/null 2>&1 || true
sysctl -w net.ipv4.conf.default.send_redirects=0 >/dev/null 2>&1 || true
sysctl -w net.ipv4.conf.all.log_martians=1 >/dev/null 2>&1 || true
sysctl -w net.ipv4.icmp_echo_ignore_broadcasts=1 >/dev/null 2>&1 || true
sysctl -w net.ipv4.conf.all.rp_filter=1 >/dev/null 2>&1 || true
sysctl -w net.ipv4.conf.default.rp_filter=1 >/dev/null 2>&1 || true
sysctl -w net.ipv4.tcp_syncookies=1 >/dev/null 2>&1 || true

RULESET="/etc/nftables/ruleset.nft"
if [ -f "$RULESET" ]; then
    echo "[fw-gateway] loading nftables ruleset from $RULESET"
    nft -f "$RULESET"
else
    echo "[fw-gateway] WARNING: $RULESET not found — no filtering will be applied"
fi

mkdir -p /var/log/suricata
if [ "${FW_MODE:-segmented}" = "hardened" ]; then
    echo "[fw-gateway] FW_MODE=hardened -> starting Suricata IDS"
    suricata -c /etc/suricata/suricata.yaml --af-packet -D --pidfile /var/run/suricata.pid
    sleep 3
    if [ -f /var/run/suricata.pid ] && kill -0 "$(cat /var/run/suricata.pid)" 2>/dev/null; then
        echo "[fw-gateway] suricata running (pid $(cat /var/run/suricata.pid))"
    else
        echo "[fw-gateway] WARNING: suricata did not start cleanly, check /var/log/suricata/suricata.log"
    fi
else
    echo "[fw-gateway] FW_MODE=${FW_MODE:-segmented} -> Suricata not started"
fi

echo "[fw-gateway] active ruleset:"
nft list ruleset || true

echo "[fw-gateway] ready."
exec sleep infinity
