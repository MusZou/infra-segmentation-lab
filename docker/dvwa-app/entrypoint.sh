#!/bin/bash
# Brings up Apache/PHP and fully automates DVWA's "Create / Reset Database"
# step (normally a manual browser click on setup.php) via curl, so the whole
# lab is reproducible with `docker compose up` and no human interaction.
set -uo pipefail

if [ ! -f /var/www/html/config/config.inc.php ]; then
    cp /var/www/html/config/config.inc.php.dist /var/www/html/config/config.inc.php
fi

# DVWA's file-inclusion module needs allow_url_include. This app is
# intentionally vulnerable everywhere, on purpose (ARCHITECTURE.md §1) — we
# are not quietly making it safer between topologies.
for ini in /etc/php/*/apache2/php.ini /etc/php/*/cli/php.ini; do
    [ -f "$ini" ] || continue
    sed -i 's/^allow_url_include.*/allow_url_include = On/' "$ini"
    sed -i 's/^allow_url_fopen.*/allow_url_fopen = On/' "$ini"
done

mkdir -p /var/www/html/hackable/uploads
chown -R www-data:www-data /var/www/html/hackable/uploads \
    /var/www/html/external/phpids/0.6/lib/IDS/tmp 2>/dev/null

# `service apache2 start` goes through init.d/start-stop-daemon, which does
# not reliably propagate this container's DB_* environment variables down to
# mod_php's getenv() — DVWA silently fell back to its 127.0.0.1 default and
# every DB call failed. Exporting them into /etc/apache2/envvars (which
# apache2ctl explicitly sources) guarantees mod_php actually sees them.
{
    echo "export DB_SERVER=${DB_SERVER:-dvwa-db}"
    echo "export DB_DATABASE=${DB_DATABASE:-dvwa}"
    echo "export DB_USER=${DB_USER:-dvwa}"
    echo "export DB_PASSWORD=${DB_PASSWORD:-p@ssw0rd}"
    echo "export DB_PORT=${DB_PORT:-3306}"
    echo "export DEFAULT_SECURITY_LEVEL=${DEFAULT_SECURITY_LEVEL:-low}"
} >> /etc/apache2/envvars

apache2ctl start

echo "[dvwa-app] waiting for dvwa-db:3306..."
for i in $(seq 1 60); do
    (exec 3<>"/dev/tcp/dvwa-db/3306") >/dev/null 2>&1 && { exec 3>&- 3<&-; break; }
    sleep 1
done
sleep 2

echo "[dvwa-app] initializing DVWA schema via setup.php (automated, CSRF-aware)"
COOKIES=$(mktemp)
PAGE=$(curl -s -c "$COOKIES" http://localhost/setup.php)
TOKEN=$(printf '%s' "$PAGE" | grep -oP "user_token['\"]\s+value=['\"]\K[^'\"]+" | head -n1)
if [ -n "${TOKEN:-}" ]; then
    curl -s -b "$COOKIES" -c "$COOKIES" \
        --data-urlencode "create_db=Create / Reset Database" \
        --data-urlencode "user_token=$TOKEN" \
        http://localhost/setup.php -o /tmp/setup_response.html
    echo "[dvwa-app] setup.php submitted (token=${TOKEN:0:8}...)"
else
    echo "[dvwa-app] WARNING: could not extract CSRF token from setup.php — schema may be incomplete"
fi
rm -f "$COOKIES"

echo "[dvwa-app] ready."
exec tail -F /var/log/apache2/access.log /var/log/apache2/error.log
