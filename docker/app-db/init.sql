-- Internal application database. Deliberately not the DVWA database — this
-- is the DB that must stay unreachable from net-public even though app-api
-- (which does need to reach it) is reachable (see ARCHITECTURE.md §4,
-- scenario 2 in attacks/README.md).

CREATE DATABASE IF NOT EXISTS appdb;
USE appdb;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(64) NOT NULL,
    role VARCHAR(32) NOT NULL
);

INSERT INTO users (username, role) VALUES
    ('alice', 'admin'),
    ('bob', 'operator'),
    ('carol', 'viewer');

-- Least-privilege service account for the API: SELECT/INSERT/UPDATE on
-- appdb only, never a DB admin/root account. This is itself a hardening
-- control worth calling out in the report (least privilege applied to
-- *service* accounts, not just human ones).
-- NOTE: this is a published lab-only credential. See SECURITY-NOTE.md —
-- never reuse lab credentials from this repo anywhere real.
CREATE USER IF NOT EXISTS 'apiuser'@'%' IDENTIFIED BY 'ChangeMe_ApiUser_2026!';
GRANT SELECT, INSERT, UPDATE ON appdb.* TO 'apiuser'@'%';
FLUSH PRIVILEGES;
