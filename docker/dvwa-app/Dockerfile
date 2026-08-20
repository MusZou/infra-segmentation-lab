FROM ubuntu:24.04
LABEL role="dvwa-app" project="infra-segmentation-lab"

ENV DEBIAN_FRONTEND=noninteractive

# Deliberately vulnerable public application (upstream digininja/DVWA) —
# the initial-foothold target for every attack scenario in this lab. It is
# NEVER patched between T1/T2/T3: only what surrounds it changes between
# topologies. See ARCHITECTURE.md §1/§6 and docs/target-app-choice.md.
## iproute2: see docker/edge-proxy/Dockerfile for why every zone host needs it.
## python3: see docker/admin-bastion/Dockerfile — needed only for Ansible.
RUN apt-get update && apt-get install -y --no-install-recommends \
        apache2 php php-mysqli php-gd php-cli php-xml php-mbstring \
        git ca-certificates curl iproute2 python3 \
    && rm -rf /var/lib/apt/lists/*

RUN rm -rf /var/www/html \
    && git clone --depth 1 https://github.com/digininja/DVWA.git /var/www/html \
    && rm -rf /var/www/html/.git \
    && chown -R www-data:www-data /var/www/html

COPY docker/dvwa-app/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# DVWA's config.inc.php.dist reads all of these directly via getenv() —
# no manual config file editing needed (see docs/target-app-choice.md).
ENV DB_SERVER=dvwa-db \
    DB_DATABASE=dvwa \
    DB_USER=dvwa \
    DB_PASSWORD=DvwaLab_2026! \
    DB_PORT=3306 \
    DEFAULT_SECURITY_LEVEL=low

EXPOSE 80
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
