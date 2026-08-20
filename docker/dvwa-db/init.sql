-- DVWA's own database. The 'dvwa' user needs DDL rights (CREATE TABLE) on
-- this database only, because DVWA's setup.php builds its schema at runtime
-- — it is still scoped to a single database, never a global/root account.
-- NOTE: published lab-only credential, see SECURITY-NOTE.md.
CREATE DATABASE IF NOT EXISTS dvwa;
CREATE USER IF NOT EXISTS 'dvwa'@'%' IDENTIFIED BY 'DvwaLab_2026!';
GRANT ALL PRIVILEGES ON dvwa.* TO 'dvwa'@'%';
FLUSH PRIVILEGES;
