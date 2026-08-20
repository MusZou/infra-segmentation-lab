# Mapping CIS Ubuntu 24.04 LTS Benchmark

Référentiel de référence : CIS Ubuntu Linux 24.04 LTS Benchmark, avec les
numéros de contrôle croisés contre l'implémentation open-source
[ansible-lockdown/UBUNTU24-CIS](https://github.com/ansible-lockdown/UBUNTU24-CIS)
pour éviter d'inventer des identifiants. Champ d'application : les 6 hôtes
non-routeurs de T3 (`edge-proxy`, `dvwa-app`, `dvwa-db`, `app-api`,
`app-db`, `admin-bastion`) — voir `ansible/inventory.ini`. `fw-gateway`
est traité à part (dernière section) car il applique son propre
sous-ensemble dans `docker/fw-gateway/entrypoint.sh`, pour la raison
expliquée là-bas.

Colonne **Statut** :
- **Effectif** — vérifié en relisant la valeur réellement appliquée après
  exécution (pas seulement le résultat "changed" d'Ansible).
- **Config seule** — le fichier de configuration est correct et le
  paquet/service tourne, mais le mécanisme sous-jacent n'a pas d'effet
  complet dans un conteneur (voir `docs/limitations.md` pour le détail).
- **N/A (documenté)** — non applicable à ce contexte de labo, expliqué
  plutôt que silencieusement omis.

| # CIS | Titre | Où | Statut | Preuve |
|---|---|---|---|---|
| 1.1.x | Permissions `/tmp` (sticky bit) | `common_cis` | Effectif | `ansible/roles/common_cis/tasks/main.yml` |
| 1.5.x | `UMASK` par défaut = 027 | `common_cis` | Effectif | `/etc/login.defs` sur chaque hôte |
| 1.8.1.x | Bannière légale `/etc/issue`, `/etc/issue.net` | `common_cis` | Effectif | contenu déployé, vérifié via SSH banner à la connexion |
| 1.8.1.x | `/etc/motd` sans identification OS | `common_cis` | Effectif | fichier vidé |
| 3.3.1 | `net.ipv4.ip_forward=0` (hôtes non-routeurs) | compose `sysctls:` | Effectif | `evidence/hardened/ansible/cis_sysctl_*.txt` — voir aussi `docs/limitations.md` §2 pour pourquoi ce n'est pas une tâche Ansible |
| 3.3.2 | `accept_source_route=0` | compose `sysctls:` | Effectif | idem |
| 3.3.4/3.3.5 | `accept_redirects=0`, `send_redirects=0` | compose `sysctls:` | Effectif | idem |
| 3.3.6 | `log_martians=1` | compose `sysctls:` | Effectif | idem |
| 3.3.9 | `rp_filter=1` (strict) | compose `sysctls:` | Effectif | idem — voir le commentaire dans `docker-compose.hardened.yml` sur pourquoi le mode strict est sûr dans cette topologie précise |
| 3.3.x | `tcp_syncookies=1` | compose `sysctls:` | Effectif | idem |
| 4.1.x | `auditd` installé et configuré | `common_cis` | Config seule | paquet installé ; le sous-système d'audit noyau n'est pas namespacé par conteneur — voir `docs/limitations.md` §5 |
| 4.2.1.x | `rsyslog` installé, `$FileCreateMode 0640` | `common_cis` | Effectif | service démarré, fichier de conf vérifié |
| 5.1.2/5.1.3 | Clés d'hôte SSH présentes | `bastion_hardening` | Effectif | `ssh-keygen -A`, idempotent |
| 5.1.5 | `PermitRootLogin no` | `bastion_hardening` | Effectif | `sshd -T` post-durcissement, `evidence/hardened/ansible/cis_sshd_effective_t3-admin-bastion.txt` |
| 5.1.7 | Ciphers/MACs/KexAlgorithms modernes uniquement | `bastion_hardening` | Effectif | idem |
| 5.1.8/5.1.10 | Pas de mot de passe vide, `PasswordAuthentication no` | `bastion_hardening` | Effectif | testé en direct : connexion par mot de passe rejetée, connexion par clé acceptée — voir `results/metrics-summary.md` scénario C |
| 5.1.11/5.1.12 | `X11Forwarding no`, `AllowAgentForwarding no` | `bastion_hardening` | Effectif | idem sshd -T |
| 5.1.20 | `LoginGraceTime`, `MaxAuthTries`, `ClientAlive*` | `bastion_hardening` | Effectif | idem sshd -T |
| 5.1.x | fail2ban installé, démarré, jail `sshd` réglé (`maxretry=3`, `bantime=1h`) | `bastion_hardening` | Effectif | `evidence/hardened/ansible/cis_fail2ban_status_t3-admin-bastion.txt` — service explicitement démarré car aucun init système ne le fait automatiquement en conteneur |
| 5.4.1.x | `libpam-pwquality` présent (hôte à compte interactif) | `common_cis` | Effectif | admin-bastion uniquement — seul hôte du labo avec un compte interactif |
| 5.4.x | Mot de passe local verrouillé (auth par clé uniquement) | `bastion_hardening` | Effectif | `passwd_lock`, combiné à `UsePAM yes` — voir `docs/limitations.md` §3 pour le piège rencontré et corrigé |
| 6.1.2-6.1.5 | Propriétaire/permissions `/etc/passwd`, `/etc/shadow`, `/etc/group`, `/etc/gshadow` | `common_cis` | Effectif | déjà correct sur l'image Ubuntu 24.04 de base — vérifié et forcé plutôt que supposé |
| 6.2.x | Audit fichiers world-writable sous `/etc`, `/usr`, `/var` | `common_cis` | Effectif (constat) | `evidence/hardened/ansible/cis_world_writable_*.txt` — contrôle de type audit : 0 fichier trouvé sur chaque hôte, enregistré comme preuve plutôt que corrigé aveuglément |

## fw-gateway (traitement séparé)

fw-gateway n'est pas dans l'inventaire Ansible : c'est le premier
conteneur à démarrer dans T2/T3 et il doit être fonctionnel (routage actif,
règles chargées) avant qu'aucun outil d'orchestration ne puisse
"atteindre" quoi que ce soit — un routeur doit pouvoir router avant qu'on
puisse s'y connecter pour le configurer. Son sous-ensemble de durcissement
est donc appliqué directement dans
`docker/fw-gateway/entrypoint.sh` (paramètres réseau CIS 3.3.x adaptés à
un rôle de routeur — `ip_forward=1` au lieu de `0`, tout le reste
identique) et via `sysctls:` dans les deux fichiers compose T2/T3, pour la
même raison de lecture-seule de `/proc/sys` décrite dans
`docs/limitations.md` §2. Ce n'est pas un contrôle CIS distinct, c'est le
même sous-ensemble 3.3.x que les autres hôtes, avec une seule valeur
différente et justifiée.

## Contrôles délibérément hors périmètre

Certains chapitres du benchmark CIS (mises à jour automatiques, disques
chiffrés, politiques de complexité de mot de passe *pour des comptes qui
n'existent pas*, configuration GRUB/bootloader, `systemd` unit hardening)
ne s'appliquent pas à des conteneurs éphémères sans état persistant ni
processus d'amorçage — les inclure aurait ajouté des lignes sans ajouter
de garantie réelle. Ce choix est documenté ici plutôt que laissé
implicite.
