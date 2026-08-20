#!/usr/bin/env bash
# Shared helpers for every script in attacks/. Sourced, not executed.
#
# Design: these scripts run on the DOCKER HOST (this repo's dev/CI
# machine), driving the lab purely via `docker exec` into the relevant
# containers — never anything installed on the host itself needs to reach
# into the lab network directly. This mirrors reality: the "attacker" is a
# process running *inside* the attacker container on net-internet, the
# same way it would be if that container were a real box on a real
# internet-facing network segment. Every attack script is topology-
# agnostic — it takes a topology prefix (t1/t2/t3) and targets the exact
# same 172.20.x.x addresses every time (see ARCHITECTURE.md §2) — so a
# diff between two topologies' evidence/ output is a diff in what the
# infrastructure did, never in what the attacker tried.

set -euo pipefail

TOPO="${1:-}"
if [[ -z "$TOPO" || ! "$TOPO" =~ ^t[123]$ ]]; then
    echo "usage: $0 <t1|t2|t3> [...]" >&2
    exit 2
fi

case "$TOPO" in
    t1) TOPO_NAME="flat" ;;
    t2) TOPO_NAME="segmented" ;;
    t3) TOPO_NAME="hardened" ;;
esac

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EVIDENCE_ROOT="$REPO_ROOT/evidence/$TOPO_NAME"
FW_CONTAINER="${TOPO}-fw-gateway"          # does not exist in T1 — callers must check
ATTACKER="${TOPO}-attacker"
VPN_CLIENT="${TOPO}-vpn-client-sim"
DVWA_APP="${TOPO}-dvwa-app"
ADMIN_BASTION="${TOPO}-admin-bastion"

banner() {
    echo
    echo "==================================================================="
    echo "  $*"
    echo "==================================================================="
}

fw_present() {
    docker inspect "$FW_CONTAINER" >/dev/null 2>&1
}

# Snapshot nftables counters (only meaningful for T2/T3 — T1 has no
# fw-gateway at all, which is itself the point: there is nothing to
# snapshot because there is nothing enforcing anything).
snapshot_fw_counters() {
    local label="$1" outfile="$2"
    if fw_present; then
        {
            echo "# nftables forward-chain counters — $label ($(date -u +%Y-%m-%dT%H:%M:%SZ))"
            docker exec "$FW_CONTAINER" nft list chain inet filter forward
        } > "$outfile" 2>&1
    else
        echo "# no fw-gateway in this topology ($TOPO_NAME) — nothing to snapshot, by design" > "$outfile"
    fi
}

snapshot_suricata_alerts() {
    local outfile="$1"
    if fw_present && docker exec "$FW_CONTAINER" test -f /var/log/suricata/fast.log 2>/dev/null; then
        docker exec "$FW_CONTAINER" cat /var/log/suricata/fast.log > "$outfile" 2>&1
    else
        echo "# Suricata not running in this topology/host (only FW_MODE=hardened, i.e. T3, runs it — see ARCHITECTURE.md §1)" > "$outfile"
    fi
}

ensure_evidence_dir() {
    mkdir -p "$EVIDENCE_ROOT/$1"
    echo "$EVIDENCE_ROOT/$1"
}
