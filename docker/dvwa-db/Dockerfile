FROM ubuntu:24.04
LABEL role="dvwa-db" project="infra-segmentation-lab"

ENV DEBIAN_FRONTEND=noninteractive

## iproute2: see docker/edge-proxy/Dockerfile for why every zone host needs it.
## python3: see docker/admin-bastion/Dockerfile — needed only for Ansible.
RUN apt-get update && apt-get install -y --no-install-recommends \
        mariadb-server iproute2 python3 \
    && rm -rf /var/lib/apt/lists/*

COPY docker/dvwa-db/init.sql /docker-entrypoint-initdb.d/init.sql
COPY docker/dvwa-db/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh \
    && mkdir -p /var/run/mysqld && chown mysql:mysql /var/run/mysqld

EXPOSE 3306
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
