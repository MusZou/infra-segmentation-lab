FROM ubuntu:24.04
LABEL role="edge-proxy" project="infra-segmentation-lab"

ENV DEBIAN_FRONTEND=noninteractive

# Reverse proxy at the edge of net-public. Identical image/config across all
# 3 topologies on purpose: only network placement, firewall rules, IDS and
# host hardening change between T1/T2/T3 — never the application layer. That
# is what makes the before/after comparison scientifically fair.
## iproute2 (the `ip` binary) is needed at container start to add the
## explicit inter-zone routes described in docker/compose/*.yml — Docker
## does not route between bridge networks on its own (see the comment at
## the top of docker-compose.segmented.yml). Not a base-image default.
## python3: see docker/admin-bastion/Dockerfile — needed only for Ansible.
RUN apt-get update && apt-get install -y --no-install-recommends \
        nginx curl iproute2 python3 \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/nginx/sites-enabled/default

COPY docker/edge-proxy/nginx.conf /etc/nginx/nginx.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
