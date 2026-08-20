#!/usr/bin/env bash
# Builds every role image for the lab. Run from the repo root (or this
# script cds there itself). All Dockerfiles use the repo root as build
# context (see docker/*/Dockerfile COPY paths) so fw-gateway can pull in
# suricata/patch_config.py alongside its own files.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

ROLES=(fw-gateway edge-proxy dvwa-app dvwa-db app-api app-db admin-bastion attacker vpn-client-sim)

for role in "${ROLES[@]}"; do
    echo "=== building lab/${role}:latest ==="
    docker build -t "lab/${role}:latest" -f "docker/${role}/Dockerfile" .
done

echo "=== done ==="
docker images --format '{{.Repository}}:{{.Tag}}\t{{.Size}}' | grep '^lab/'
