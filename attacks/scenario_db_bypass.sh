#!/usr/bin/env bash
# Independent scenario A — DB direct-access bypass (maps to MITRE T1210,
# and to the nftables rule tagged FWDROP-DBBYPASS). Isolates ONE question:
# once an attacker has a foothold anywhere in the public zone, can they
# skip app-api entirely and talk to app-db directly? This is deliberately
# run as a PLAIN network connection attempt (no exploit needed) from
# dvwa-app's own position, because the point being measured is the network
# policy, not any particular vulnerability.
#
# Usage: ./scenario_db_bypass.sh <t1|t2|t3>
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source lib/common.sh "$@"

DIR="$(ensure_evidence_dir scenario_db_bypass)"
RUN_LOG="$DIR/run.log"
: > "$RUN_LOG"

echo "DB-bypass scenario against T=$TOPO ($TOPO_NAME) — $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$RUN_LOG"
snapshot_fw_counters "before" "$DIR/fw_counters_before.txt"

echo "\$ (from dvwa-app) attempt direct TCP connect to app-db:3306, bypassing app-api" | tee -a "$RUN_LOG"
docker exec "$DVWA_APP" bash -c \
  'timeout 5 bash -c "</dev/tcp/172.20.2.12/3306" && echo RESULT=REACHABLE || echo RESULT=BLOCKED' \
  2>&1 | tee -a "$RUN_LOG"

echo "\$ (from dvwa-app) for comparison, the SANCTIONED path: app-api:8080" | tee -a "$RUN_LOG"
docker exec "$DVWA_APP" curl -sS -o /dev/null -w "app-api health check: http_code=%{http_code}\n" --max-time 5 http://172.20.2.11:8080/api/health \
  2>&1 | tee -a "$RUN_LOG" || echo "RESULT=app-api unreachable (unexpected — this path should always be allowed)" | tee -a "$RUN_LOG"

snapshot_fw_counters "after" "$DIR/fw_counters_after.txt"
snapshot_suricata_alerts "$DIR/suricata_alerts_after.txt"
echo "Evidence written to: $DIR"
