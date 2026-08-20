#!/usr/bin/env bash
# One-time Docker HOST prerequisite for T2/T3 (segmented/hardened). Run this
# once on whatever machine runs `docker compose` for this lab, before
# bringing up docker-compose.segmented.yml or docker-compose.hardened.yml.
# Not needed for T1 (flat) — it has no cross-network routing to break.
#
# --- Why this exists -------------------------------------------------------
# T2/T3 use a multi-homed fw-gateway container attached to all 5 Docker
# networks (zones) as the *sole* L3 path between them: every other container
# has an explicit `ip route ... via <fw-gateway's zone IP>` (see the compose
# files), so cross-zone traffic is genuinely routed through fw-gateway's own
# kernel and filtered by firewall/nftables/ruleset.nft — not just segmented
# by Docker's own network isolation.
#
# On a Linux host with net.bridge.bridge-nf-call-iptables=1 (the common
# default whenever the br_netfilter kernel module is loaded), every frame a
# Linux bridge switches between two of its ports is *also* run through the
# host's iptables FORWARD hook, in addition to normal L2 switching. Docker
# itself relies on that hook: it installs its own per-network iptables rules
# (chains DOCKER / DOCKER-FORWARD / DOCKER-ISOLATION-* depending on Docker
# version) that assume a container only ever (a) talks to peers on its own
# subnet, or (b) reaches the outside world via NAT/masquerade, or (c) is
# reached from outside via a published port. Docker's rule generator has no
# notion of "container C is deliberately multi-homed and is meant to route
# real, non-NATed traffic from one of its networks to another" — so traffic
# fitting that description simply has no matching ACCEPT rule at the host
# level and falls through to the FORWARD chain's default DROP, silently,
# before the packet ever reaches fw-gateway's own network namespace (and
# therefore before our own nftables ruleset — the intended, documented
# enforcement point — ever gets a chance to allow or deny it).
#
# This was diagnosed on this project empirically: ARP resolved correctly,
# bridge FDB entries were correct, routes inside every container were
# correct, and `tcpdump` on the attacker's own host-side veth showed the
# packet leaving — but `tcpdump` run *inside* fw-gateway's network namespace
# showed the packet never arriving. Disabling bridge-nf-call-iptables (this
# script) made it arrive immediately, with no other change. See
# docs/limitations.md for the full writeup.
#
# The fix is to tell the host's bridges to stop handing bridged frames to
# iptables at all, so that Docker's per-network rules (designed for a
# different traffic pattern) are simply not in this path. This does NOT
# disable filtering — fw-gateway's own nftables ruleset, running inside its
# own network namespace once the frame legitimately arrives there, remains
# fully in force and is the only firewall this lab relies on for policy.
# -----------------------------------------------------------------------

set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    echo "Must run as root (sysctl -w on a shared host namespace)." >&2
    exit 1
fi

for f in /proc/sys/net/bridge/bridge-nf-call-iptables /proc/sys/net/bridge/bridge-nf-call-ip6tables; do
    if [[ -e "$f" ]]; then
        echo "0" > "$f"
        echo "set $f = $(cat "$f")"
    else
        # br_netfilter not loaded at all -> bridged frames were never being
        # handed to iptables in the first place, nothing to do.
        echo "$f does not exist (br_netfilter not loaded) — nothing to disable, host is already in the required state."
    fi
done

echo
echo "Host is ready for T2/T3. This setting is NOT persisted across a host"
echo "reboot by this script on purpose (it only touches the live /proc"
echo "knob) — re-run this script after any reboot of the Docker host,"
echo "before bringing a segmented/hardened topology up."
