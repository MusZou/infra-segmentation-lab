FROM ubuntu:24.04
LABEL role="attacker" project="infra-segmentation-lab"

ENV DEBIAN_FRONTEND=noninteractive

# Toolbox representing the external attacker, placed on net-internet. Same
# image used against all 3 topologies so the attack scripts in attacks/ run
# byte-for-byte identically each time — only the outcome differs.
RUN apt-get update && apt-get install -y --no-install-recommends \
        nmap \
        hydra \
        curl \
        wget \
        python3 \
        python3-pip \
        netcat-openbsd \
        dnsutils \
        iputils-ping \
        openssh-client \
        sshpass \
        jq \
        git \
        iproute2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /attacks
CMD ["sleep", "infinity"]
