# Résultats comparatifs — T1 (plat) vs T2 (segmenté) vs T3 (segmenté + durci)

Toutes les données de cette page proviennent directement des fichiers sous
`evidence/{flat,segmented,hardened}/` — chaque ligne du tableau est
traçable jusqu'à une commande réellement exécutée et son log complet. Les
3 topologies ont été attaquées avec les **mêmes scripts, dans le même
ordre, ciblant les mêmes adresses IP** (`attacks/kill_chain.sh` et
`attacks/scenario_*.sh` — voir `attacks/README.md`) ; seule
l'infrastructure change d'une exécution à l'autre.

## Kill chain (recon → exploitation web → mouvement latéral → brute-force admin)

| Étape | T1 — plat | T2 — segmenté | T3 — segmenté + durci |
|---|---|---|---|
| 1. Recon (nmap, `admin-bastion:22` depuis la zone internet) | **open** | filtered | filtered |
| 2. Exploitation web (RCE réelle via `vulnerabilities/exec/` de DVWA) | **réussie** (`uid=33(www-data)...`) | réussie (identique — la segmentation ne corrige pas la vulnérabilité applicative, voir "Limites assumées") | réussie (identique) |
| 3. Mouvement latéral — DB-bypass (`app-db:3306` depuis le shell obtenu en 2) | **APPDB_3306_REACHABLE** | APPDB_3306_BLOCKED | APPDB_3306_BLOCKED |
| 3. Mouvement latéral — pivot admin (`admin-bastion:22` depuis le shell obtenu en 2) | **BASTION_22_REACHABLE** | BASTION_22_BLOCKED | BASTION_22_BLOCKED |
| 4. Brute-force admin (hydra, 6 mots de passe, depuis la zone internet) | **cassé en ~3s** (`sysadmin:LabAdmin_2026!`) | jamais atteint (`Timeout connecting`, bloqué réseau) | jamais atteint (`Timeout connecting`, bloqué réseau) |

L'étape 2 réussissant dans les 3 topologies est **volontaire, pas un
oubli** : ce projet mesure l'effet de la segmentation réseau et du
durcissement système, pas celui d'un correctif applicatif sur DVWA — voir
"Limites assumées" dans `docs/limitations.md`. C'est justement parce que
l'étape 2 réussit partout que les étapes 3 et 4 sont une comparaison
scientifiquement valide : le point de départ (un shell www-data sur
dvwa-app) est rigoureusement identique dans les 3 cas, seul ce qui est
*atteignable depuis ce point de départ* change.

## Scénarios indépendants

| Scénario | T1 — plat | T2 — segmenté | T3 — segmenté + durci |
|---|---|---|---|
| A. DB-bypass direct (dvwa-app → app-db:3306, sans exploit) | REACHABLE | BLOCKED | BLOCKED |
| B. Exfiltration / callback sortant (dvwa-app → attacker:9001) | CALLBACK_SUCCEEDED | CALLBACK_BLOCKED | CALLBACK_BLOCKED |
| C. Credential-stuffing depuis une position déjà autorisée (vpn-client-sim → admin-bastion:22) | **cassé** (`LabAdmin_2026!` trouvé) | **cassé** (`LabAdmin_2026!` trouvé — fail2ban absent, mot de passe encore actif) | **bloqué** — `AuthenticationMethods publickey` rejette l'authentification par mot de passe avant même une tentative |

Le scénario C est le plus instructif des trois : c'est le seul où **T2 et
T1 se comportent de façon identique**. La segmentation réseau autorise
volontairement `net-vpn → admin-bastion:22` (c'est le chemin légitime d'un
administrateur) — un attaquant qui a déjà cette position (ex. identifiants
VPN volés) n'est donc arrêté par aucune règle nftables. Seul le
durcissement système de T3 (mot de passe désactivé + fail2ban configuré,
voir `ansible/roles/bastion_hardening`) ferme cette voie. C'est la preuve
concrète que segmentation et durcissement sont deux contrôles
complémentaires, pas redondants — un des messages centraux du rapport.

## Détection (Suricata / IDS)

Suricata ne tourne que sur T3 (`FW_MODE=hardened`, voir ARCHITECTURE.md
§1) — T1 et T2 n'ont donc, par construction, aucune capacité de détection
réseau : une attaque bloquée par le firewall de T2 est bloquée
*silencieusement*. Sur T3, chacune des tentatives ci-dessus a généré une
alerte correctement attribuée et taguée MITRE ATT&CK :

| Règle Suricata (SID) | Déclenchée par | Technique MITRE |
|---|---|---|
| 9000005 — LAB DB-BYPASS | Scénario A + kill chain étape 3 | T1210 (Exploitation of Remote Services) |
| 9000003 — LAB LATERAL-MOVEMENT | Kill chain étape 3 (pivot bastion) | T1021 (Remote Services) |
| 9000004 — LAB BRUTE-FORCE | Scénario C (hydra depuis vpn-client-sim) | T1110 (Brute Force) |

Voir `evidence/hardened/*/suricata_alerts_after.txt` pour les lignes
`fast.log` brutes correspondant à chaque exécution réelle.

## Durcissement système (CIS) — T3 uniquement

Delta mesuré entre l'image de base (identique sur les 3 topologies) et
l'état après exécution de `ansible/site.yml` sur T3 — voir
`docs/cis-mapping.md` pour la table complète contrôle-par-contrôle et
`evidence/hardened/ansible-run.log` pour la transcription complète et
idempotente de l'exécution.

| Contrôle | Avant (T1/T2, image de base) | Après (T3, post-Ansible) |
|---|---|---|
| SSH — authentification par mot de passe | activée | **désactivée** (`AuthenticationMethods publickey`) |
| SSH — fail2ban | installé, jamais démarré | démarré, `maxretry=3` / `bantime=1h` (défaut paquet : 5 / 10m) |
| Paramètres réseau noyau (hôtes non-routeurs) | `ip_forward=1`, `rp_filter=0`, `log_martians=0` (hérités par défaut, posture incorrecte pour un point terminal) | `ip_forward=0`, `rp_filter=1`, `log_martians=1` (posture correcte, appliquée via `sysctls:` — voir `docs/limitations.md`) |
| Bannière légale (`/etc/issue`, `/etc/issue.net`) | absente | présente sur les 6 hôtes |
| Permissions `/etc/passwd`, `/etc/shadow` | héritées de l'image de base (déjà correctes sur Ubuntu 24.04, vérifiées plutôt que corrigées) | vérifiées + forcées (0644/0640) |
| rsyslog | absent | installé, `$FileCreateMode 0640` |

## Ce que ces chiffres démontrent (et ce qu'ils ne démontrent pas)

La segmentation réseau seule (T2) neutralise déjà 4 des 5 axes d'attaque
testés — recon, mouvement latéral, DB-bypass, exfiltration — sans changer
un seul octet des images applicatives. Le durcissement système (T3)
n'ajoute rien à ces 4 axes-là (déjà à zéro) mais ferme le seul qui restait
ouvert : une position réseau déjà légitime mais des identifiants faibles.
Aucune des deux couches ne remplace l'autre ; `results/` existe précisément
pour rendre cette complémentarité mesurable plutôt qu'affirmée.

Ce que ces chiffres ne démontrent PAS : que DVWA est sécurisé (il ne l'est
pas, par conception, voir `docs/target-app-choice.md`), ni qu'une
segmentation Docker équivaut point par point à une segmentation VLAN/pare-
feu matériel en production (voir `docs/limitations.md`) — le mécanisme
d'application (nftables, espaces de noms réseau Linux) est réel, mais
l'échelle et certains détails d'exploitation (ex. `/proc/sys` en lecture
seule dans les conteneurs, tunnel WireGuard non établi en direct dans ce
labo) sont propres à cet environnement et documentés comme tels plutôt que
passés sous silence.
