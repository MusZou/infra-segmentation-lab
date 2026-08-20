#!/bin/bash
# Hand-rolled init entrypoint (we build from a plain ubuntu:24.04 base, not
# the official mariadb image, since this sandbox has no registry access —
# see docs/limitations.md). Initializes the data directory once, applies
# init.sql, then runs mariadbd in the foreground.
set -euo pipefail

DATADIR=/var/lib/mysql
# NOTE: the mariadb-server .deb postinst already initializes a default data
# directory (with system tables) at `apt-get install` time, so
# "$DATADIR/mysql" existing is NOT a reliable signal that OUR init.sql has
# been applied. We track that separately with our own marker file.
MARKER="$DATADIR/.lab_initialized"

if [ ! -f "$MARKER" ]; then
    echo "[app-db] first run: applying lab schema (init.sql)"
    if [ ! -d "$DATADIR/mysql" ]; then
        mariadb-install-db --user=mysql --datadir="$DATADIR" >/tmp/install_db.log 2>&1
    fi

    mysqld_safe --datadir="$DATADIR" --skip-networking --skip-grant-tables &
    for _ in $(seq 1 30); do
        mysqladmin ping >/dev/null 2>&1 && break
        sleep 1
    done

    mysql -u root <<-'EOSQL'
FLUSH PRIVILEGES;
EOSQL
    if [ -f /docker-entrypoint-initdb.d/init.sql ]; then
        echo "[app-db] applying init.sql"
        mysql -u root < /docker-entrypoint-initdb.d/init.sql
    fi
    touch "$MARKER"
    mysqladmin shutdown || true
    wait || true
fi

echo "[app-db] starting mariadbd"
# Debian/Ubuntu's mariadb-server ships bind-address=127.0.0.1 by default,
# which would silently refuse every connection from other containers on the
# Docker network (mysql -h 127.0.0.1 from inside the same container would
# still "work", masking the problem). This is the ONE bind-address in the
# whole lab that must be 0.0.0.0 for the app to function at all — access
# control here is enforced by the fw-gateway firewall + the DB's own GRANTs
# (apiuser scoped to appdb only), not by refusing the network stack.
exec mysqld_safe --datadir="$DATADIR" --bind-address=0.0.0.0
