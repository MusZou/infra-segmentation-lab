# Note de sécurité — identifiants publiés dans ce dépôt

Ce dépôt contient des identifiants en clair, **intentionnellement**. Ils
n'ont de valeur que dans ce labo, sur ce labo, et ne protègent rien de
réel :

| Identifiant | Valeur | Portée |
|---|---|---|
| `sysadmin` (admin-bastion, T1/T2 baseline) | `LabAdmin_2026!` | Compte Linux local à un conteneur jetable. Volontairement faible et devinable : c'est la cible de `attacks/kill_chain.sh` étape 4 et de `attacks/scenario_bruteforce_fail2ban.sh` — voir `results/metrics-summary.md`. En T3, ce mot de passe est verrouillé et l'authentification par mot de passe désactivée (voir `docs/cis-mapping.md`) : il ne fonctionne plus, mais reste documenté ici pour que la démonstration avant/après soit lisible. |
| `dvwa` (dvwa-db) | `DvwaLab_2026!` | Utilisateur MariaDB local à un conteneur jetable, `ALL PRIVILEGES` sur la base `dvwa` uniquement. |
| `apiuser` (app-db) | `ChangeMe_ApiUser_2026!` | Utilisateur MariaDB local à un conteneur jetable, droits `SELECT/INSERT/UPDATE` uniquement sur `appdb.users` — moindre privilège volontaire, voir `docker/app-db/init.sql`. |
| `admin` / `password` (application DVWA elle-même) | — | Identifiant par défaut publié par les mainteneurs de DVWA, pas par ce projet — voir `docs/target-app-choice.md`. |

Aucun de ces identifiants n'est réutilisé où que ce soit en dehors de ce
labo. Ils sont recréés à zéro à chaque `docker compose up --build` (bases
de données, comptes systèmes) et n'ont aucune portée au-delà de la durée
de vie des conteneurs.

## Ce qui N'EST PAS publié

Les clés privées réelles générées pendant l'utilisation de ce labo (paire
WireGuard via `wireguard/generate-keys.sh`, paire SSH ed25519 pour
`sysadmin` en T3 via `ansible/generated/`) sont exclues du dépôt par
`.gitignore` (`wireguard/generated/`, `ansible/generated/`) — ce sont de
vraies clés cryptographiques, générées localement à chaque exécution, et
elles ne doivent jamais être commitées, même dans un labo. Si vous
reproduisez ce projet, ces répertoires seront recréés localement par les
scripts correspondants et resteront hors de tout commit.
