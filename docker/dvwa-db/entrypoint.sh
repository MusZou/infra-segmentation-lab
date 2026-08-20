#!/bin/bash
set -euo pipefail
DATADIR=/var/lib/mysql
# See docker/app-db/entrypoint.sh for why this can't just check for
# "$DATADIR/mysql" (the .deb postinst already creates it at build time).
MARKER="$DATADIR/.lab_initialized"

if [ ! -f "$MARKER" ]; then
    echo "[dvwa-db] first run: applying lab schema (init.sql)"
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
        echo "[dvwa-db] applying init.sql"
        mysql -u root < /docker-entrypoint-initdb.d/init.sql
    fi
    touch "$MARKER"
    mysqladmin shutdown || true
    wait || true
fi

echo "[dvwa-db] starting mariadbd"
# See docker/app-db/entrypoint.sh: Debian/Ubuntu's default bind-address
# (127.0.0.1) would silently refuse connections from dvwa-app on the Docker
# network. Access control is enforced by the fw-gateway firewall + this DB's
# own GRANTs, not by refusing the interface.
exec mysqld_safe --datadir="$DATADIR" --bind-address=0.0.0.0
