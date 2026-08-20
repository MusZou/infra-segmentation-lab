"""Minimal internal API, deliberately unremarkable.

Its only purpose in the lab is to be the ONE legitimate destination the
public zone is allowed to reach in net-app (see ARCHITECTURE.md §4). It is
not the attack target: DVWA is. It matters for scenario 2 ("direct DB
access"), which proves the firewall lets the public zone reach this API but
not the database this API itself talks to.
"""
import os
import logging
from flask import Flask, jsonify

import pymysql

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

DB_HOST = os.environ.get("DB_HOST", "app-db")
DB_USER = os.environ.get("DB_USER", "apiuser")
DB_PASS = os.environ.get("DB_PASS", "ChangeMe_ApiUser_2026!")
DB_NAME = os.environ.get("DB_NAME", "appdb")


def get_conn():
    # Least-privilege service account: 'apiuser' only has SELECT/INSERT/
    # UPDATE on appdb, never a DB admin account (see docker/app-db/init.sql).
    return pymysql.connect(
        host=DB_HOST, user=DB_USER, password=DB_PASS,
        database=DB_NAME, connect_timeout=3,
    )


@app.route("/api/health")
def health():
    return jsonify(status="ok", service="app-api")


@app.route("/api/users")
def list_users():
    try:
        conn = get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id, username, role FROM users")
                rows = cur.fetchall()
        finally:
            conn.close()
        return jsonify(users=[{"id": r[0], "username": r[1], "role": r[2]} for r in rows])
    except Exception as exc:  # noqa: BLE001 - lab API, keep it simple/visible
        app.logger.error("db error: %s", exc)
        return jsonify(error="internal error"), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
