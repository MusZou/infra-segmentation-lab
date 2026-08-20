#!/usr/bin/env python3
"""Patch the stock /etc/suricata/suricata.yaml (installed by apt) instead of
authoring a config from scratch.

Suricata's schema has many interlocking sections (app-layer protocol
parsers, logging, defrag/stream engines, ...); hand-rolling all of it
correctly from a blank file is far riskier than adjusting the two things
that actually need to differ from the package default for this lab:

1. af-packet must observe all 5 zone-facing interfaces on fw-gateway
   (eth0..eth4 — one per Docker network it is attached to, see
   ARCHITECTURE.md §2), not just the default single eth0.
2. rule-files must load our scenario-specific custom.rules alongside the
   stock (mostly empty, no internet access to pull a real feed — see
   docs/limitations.md) suricata.rules.

Run once at image build time (see docker/fw-gateway/Dockerfile); safe to
re-run (checks before it patches).
"""
CONF = "/etc/suricata/suricata.yaml"

with open(CONF) as f:
    content = f.read()

# --- 1) af-packet: one block per zone-facing interface ----------------------
af_marker = "af-packet:\n  - interface: eth0\n"
if af_marker not in content:
    raise SystemExit("af-packet marker not found — suricata.yaml layout changed, patch needs updating")

if "- interface: eth4" not in content:
    idx = content.index(af_marker) + len(af_marker)
    extra_blocks = "".join(
        f"  - interface: eth{i}\n    cluster-id: {cid}\n    cluster-type: cluster_flow\n    defrag: yes\n"
        for i, cid in zip(range(1, 5), [98, 97, 96, 95])
    )
    content = content[:idx] + extra_blocks + content[idx:]
    # NOTE: eth0's own block already sets cluster-id/cluster-type/defrag
    # further down (uncommented in the package default) — we don't
    # re-declare them here to avoid duplicate-key "redefined" notices.
    print("[patch_config] af-packet: added eth1..eth4 (eth0 already present)")
else:
    print("[patch_config] af-packet already patched, skipping")

# --- 2) rule-files: replace the stock (never-populated — no internet access
#        to suricata-update's feed here, see docs/limitations.md) list with
#        just our own scenario-specific rules. -------------------------------
rf_marker = "rule-files:\n  - suricata.rules\n"
if rf_marker in content:
    content = content.replace(rf_marker, "rule-files:\n  - custom.rules\n", 1)
    print("[patch_config] rule-files: replaced stock suricata.rules with custom.rules")
elif "custom.rules" not in content:
    print("[patch_config] WARNING: rule-files marker not found and custom.rules not present — check manually")
else:
    print("[patch_config] rule-files already patched, skipping")

with open(CONF, "w") as f:
    f.write(content)

print("[patch_config] done")
