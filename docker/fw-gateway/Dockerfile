FROM ubuntu:24.04
LABEL role="fw-gateway" project="infra-segmentation-lab"

ENV DEBIAN_FRONTEND=noninteractive

# This is the only container attached to all 5 zone networks. It routes and
# filters between them (nftables) and, in the T3/hardened topology, runs
# Suricata as a network IDS observing every inter-zone flow. Nothing else in
# the topology can reach another zone without transiting this host — that is
# the whole point of the design (see ARCHITECTURE.md §2-4).
RUN apt-get update && apt-get install -y --no-install-recommends \
        nftables \
        iproute2 \
        iptables \
        suricata \
        tcpdump \
        python3 \
        jq \
        curl \
        procps \
        iputils-ping \
        dnsutils \
        net-tools \
    && rm -rf /var/lib/apt/lists/*

COPY docker/fw-gateway/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# suricata.yaml wiring (which interfaces to observe, which rule files to
# load) is a build-time concern, not something that varies per topology run,
# so we patch it into the image once here. See suricata/patch_config.py for
# why we patch the package default instead of writing a config from scratch.
COPY suricata/patch_config.py /tmp/patch_config.py
RUN python3 /tmp/patch_config.py && rm /tmp/patch_config.py

# The nftables ruleset and the *content* of custom.rules ARE bind-mounted at
# runtime from firewall/nftables/ and suricata/rules/ (see
# docker/compose/*.yml) so the same image serves every topology unmodified;
# only what's mounted and FW_MODE differ between T1/T2/T3.
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
