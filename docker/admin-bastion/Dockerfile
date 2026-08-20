FROM ubuntu:24.04
LABEL role="admin-bastion" project="infra-segmentation-lab"

ENV DEBIAN_FRONTEND=noninteractive

## iproute2: see docker/edge-proxy/Dockerfile for why every zone host needs it.
## python3: not needed by this host's own role — installed solely so
## ansible/ (community.docker.docker connection, no SSH needed for the
## connection itself) can execute standard modules here. Real hardened
## fleets normally carry a Python interpreter for exactly this reason.
RUN apt-get update && apt-get install -y --no-install-recommends \
        openssh-server sudo fail2ban iproute2 python3 \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /var/run/sshd

# Deliberately weak baseline account for T1/T2 — password auth allowed,
# realistic "nobody hardened this yet" default rather than an artificially
# broken strawman (Ubuntu's own sshd default is PasswordAuthentication yes).
# T3's Ansible hardening (ansible/roles/admin-bastion-hardening) disables
# password auth entirely and switches to an injected authorized_keys.
# NOTE: published lab-only credential, see SECURITY-NOTE.md.
RUN useradd -m -s /bin/bash sysadmin \
    && echo 'sysadmin:LabAdmin_2026!' | chpasswd \
    && usermod -aG sudo sysadmin

COPY docker/admin-bastion/sshd_config.baseline /etc/ssh/sshd_config

EXPOSE 22
CMD ["/usr/sbin/sshd", "-D"]
