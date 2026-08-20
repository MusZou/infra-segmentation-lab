FROM ubuntu:24.04
LABEL role="vpn-client-sim" project="infra-segmentation-lab"

ENV DEBIAN_FRONTEND=noninteractive

# Represents an administrator's workstation that has already authenticated
# over WireGuard and is now on the VPN-issued subnet (net-vpn). See
# ARCHITECTURE.md §7 and docs/limitations.md for exactly what this does and
# does not simulate about the real WireGuard tunnel.
## iproute2: see docker/edge-proxy/Dockerfile for why every zone host needs it.
## sshpass/hydra: this host plays "already past the VPN gate" in the
## brute-force scenario (attacks/scenario_bruteforce.sh) — used to show that
## network segmentation alone (T2) does not stop a credential-stuffing
## attempt launched from a legitimately-reachable zone, and that this is
## exactly what fail2ban (hardened + tuned by Ansible in T3, see
## ansible/roles/bastion-hardening) is for. See ARCHITECTURE.md §5.
RUN apt-get update && apt-get install -y --no-install-recommends \
        openssh-client curl netcat-openbsd iputils-ping iproute2 sshpass hydra \
    && rm -rf /var/lib/apt/lists/*

CMD ["sleep", "infinity"]
