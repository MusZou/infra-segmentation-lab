# Architecture — Infra Segmentation & Hardening Lab

Ce document fixe les décisions de conception avant l'implémentation : zones, adressage,
rôles, politique de filtrage et méthodologie de preuve. Il sert de référence unique pour
tous les composants du repo (firewall, Ansible, Suricata, scripts d'attaque).

## 1. Objectif

Démontrer, par la mesure et pas par la théorie, la valeur d'une architecture réseau
segmentée et durcie face à un déroulé d'attaque réaliste. Le même déroulé d'attaque est
rejoué à l'identique sur **trois topologies** de rigueur croissante, construites à partir
des mêmes images et applications (seules la segmentation, les règles de filtrage,
l'IDS et le hardening varient) :

| Topologie | Réseaux | Firewall inter-zones | IDS | Hardening CIS | Accès admin |
|---|---|---|---|---|---|
| **T1 — Plate** | 1 réseau Docker unique, tout le monde ensemble | Aucun (ACCEPT tout) | Aucun | Aucun (images de base) | SSH exposé directement, mot de passe faible |
| **T2 — Segmentée seule** | 5 réseaux isolés (cf. §2) | nftables default-deny + règles explicites | Aucun | Aucun | SSH accessible uniquement depuis le sous-réseau VPN, mais mot de passe |
| **T3 — Segmentée + durcie** | Identique à T2 | Identique à T2 | Suricata sur le fw-gateway | Playbooks Ansible CIS sur les 4 rôles hôtes | Identique à T2 + clé SSH uniquement, fail2ban |

Ce découpage en 3 (et pas 2) permet de montrer **quel contrôle arrête quelle étape de
l'attaque** : la segmentation seule bloque déjà le mouvement latéral et le brute-force
direct ; le hardening et l'IDS ajoutent la détection et réduisent le rayon d'explosion
en cas de compromission initiale. C'est cette nuance — pas juste "sécurisé vs pas
sécurisé" — qui est la valeur ajoutée d'un ingénieur infra sécurité.

L'application publique volontairement vulnérable (DVWA, voir §6) **n'est jamais
patchée** entre les topologies : on ne triche pas en corrigeant la vulnérabilité
applicative. Le message du projet est "on part du principe que le premier tenant
sera compromis un jour (assume breach) — la vraie question est ce qui se passe après."

## 2. Zones réseau et adressage

Chaque zone = un réseau Docker bridge isolé. Par construction Docker (deux conteneurs
sur des réseaux différents ne peuvent PAS communiquer sans passer par un conteneur
multi-homed), le seul chemin entre deux zones est le conteneur `fw-gateway`, qui est
rattaché aux 5 réseaux et fait office de routeur/pare-feu — exactement comme un
firewall physique au carrefour de VLANs.

| Zone | Réseau Docker | Subnet | Rôle |
|---|---|---|---|
| `net-internet` | `net-internet` | 172.20.0.0/24 | Segment "externe" : attaquant, client VPN simulé |
| `net-public` | `net-public` | 172.20.1.0/24 | DMZ : reverse proxy + application publique vulnérable |
| `net-app` | `net-app` | 172.20.2.0/24 | Zone applicative interne : API + base de données |
| `net-admin` | `net-admin` | 172.20.3.0/24 | Zone d'administration : bastion SSH |
| `net-vpn` | `net-vpn` | 172.20.4.0/24 | Sous-réseau représentant les clients authentifiés via WireGuard |

`fw-gateway` détient l'adresse `.254` sur chacun des 5 subnets et fait l'IP forwarding
+ le filtrage entre elles (voir `firewall/nftables/`).

## 3. Rôles des conteneurs

| Conteneur | Zone | IP fixe | Base | Fonction | Exposition prévue |
|---|---|---|---|---|---|
| `fw-gateway` | toutes (multi-homed) | `.254` sur chaque subnet | ubuntu:24.04 | Routage + nftables + Suricata | Aucune (pas de service applicatif) |
| `edge-proxy` | net-public | 172.20.1.10 | ubuntu:24.04 + nginx | Reverse proxy devant l'app publique | 80 depuis internet |
| `dvwa-app` | net-public | 172.20.1.11 | ubuntu:24.04 + apache/php | Application publique volontairement vulnérable (DVWA) | Depuis edge-proxy uniquement |
| `dvwa-db` | net-public | 172.20.1.12 | ubuntu:24.04 + mariadb | Base de données propre à DVWA | Depuis dvwa-app uniquement |
| `app-api` | net-app | 172.20.2.11 | ubuntu:24.04 + python/flask | API interne légitime consommée par l'app publique | Depuis net-public, port 8080 uniquement |
| `app-db` | net-app | 172.20.2.12 | ubuntu:24.04 + mariadb | Base de données de l'API interne | Depuis app-api uniquement (jamais depuis net-public) |
| `admin-bastion` | net-admin | 172.20.3.10 | ubuntu:24.04 + sshd | Hôte d'administration / saut | Depuis net-vpn uniquement, port 22 |
| `attacker` | net-internet | 172.20.0.10 | ubuntu:24.04 + toolbox (nmap, hydra, curl, python) | Simule l'attaquant externe | — |
| `vpn-client-sim` | net-vpn | 172.20.4.10 | ubuntu:24.04 | Représente un poste admin authentifié WireGuard | — |

Ces adresses sont fixées statiquement dans les fichiers `docker/compose/*.yml` (plus
simple et plus explicite pour des règles nftables lisibles que de dépendre de la
résolution DNS interne à Docker, qui n'est de toute façon pas exploitable par un
firewall qui filtre des paquets IP).

## 4. Matrice de politique de filtrage (fw-gateway)

Politique par défaut : **DROP** sur `FORWARD`, avec log (limité en débit) de chaque
paquet rejeté pour corrélation IDS/forensique. Chaque ligne ci-dessous est une règle
`ACCEPT` explicite ; tout ce qui n'est pas listé est refusé.

| Source | Destination | Port/Service | Justification |
|---|---|---|---|
| net-internet | edge-proxy (net-public) | tcp/80, 443 | Seul service réellement exposé au public |
| net-public (edge-proxy, dvwa-app) | app-api (net-app) | tcp/8080 | Appel légitime front → API applicative |
| net-vpn | admin-bastion (net-admin) | tcp/22 | Seul chemin autorisé vers l'admin : uniquement depuis le VPN |
| net-admin | net-public, net-app | tcp/22 | Le bastion peut initier de la maintenance vers les autres zones (pattern jump host) |
| * | fw-gateway lui-même | — | Aucune (pas de service de gestion exposé sur les interfaces de zone) |
| net-public → net-app (app-db direct) | — | — | **Refusé explicitement** : seule l'API a le droit de parler à sa base |
| net-public, net-app → net-admin | — | — | **Refusé explicitement** : c'est la règle qui bloque le mouvement latéral testé au scénario 3 |
| net-internet → net-app, net-admin | — | — | **Refusé explicitement** : aucun chemin direct depuis l'extérieur |
| net-public, net-app → net-internet (egress) | — | — | **Refusé par défaut** (sauf DNS + miroirs de paquets en phase de build) : bloque l'exfiltration/C2 (scénario 5) |

Cette matrice est identique en T2 et T3 (c'est la segmentation, pas le hardening, qui
la fait respecter) ; en T1 elle n'existe pas (politique ACCEPT partout).

## 5. Scénarios d'attaque

Détail complet dans `attacks/README.md`. Résumé :

1. **Kill chain complet (scénario principal)** : reconnaissance → exploitation web
   (command injection DVWA, accès initial en zone publique) → tentative de mouvement
   latéral vers net-app/net-admin → brute-force SSH sur le bastion admin.
2. **Accès direct base de données** : depuis le conteneur DVWA compromis, tentative
   d'atteindre `app-db` en contournant `app-api`.
3. **Exfiltration / callback C2** : tentative d'exfiltration de données vers un hôte
   "externe" contrôlé par l'attaquant.
4. **Reconnaissance réseau / scan de ports** : scan depuis un hôte compromis, pensé
   spécifiquement pour vérifier la détection Suricata (pas seulement le blocage).

Chaque scénario est rejoué à l'identique (mêmes commandes, mêmes payloads) sur T1, T2
et T3 ; seuls les résultats changent. Les preuves brutes sont dans `evidence/<T1|T2|T3>/`.

## 6. Cible d'entrée publique

Application volontairement vulnérable installée en zone publique : voir décision et
justification dans `docs/target-app-choice.md`.

## 7. Accès admin par VPN (WireGuard)

Le sous-réseau `net-vpn` représente, dans ce lab exécuté en sandbox, la frontière que
crée en production une interface WireGuard `wg0` : dans les deux cas, nftables filtre
sur une source réseau donnée pour n'autoriser que les clients VPN à atteindre le
bastion admin. Les configurations WireGuard livrées dans `wireguard/` sont complètes et
directement déployables ; la limite technique spécifique de ce sandbox d'exécution
(pas de module noyau WireGuard, dépendances de compilation userspace bloquées) est
documentée en toute transparence dans `docs/limitations.md` et n'affecte que la
capture live du handshake chiffré — pas la logique de contrôle d'accès, qui est
testée et prouvée ici.

## 8. Méthodologie de preuve

Chaque script sous `attacks/` (voir `attacks/README.md`) capture sa propre
preuve directement au moment de l'exécution, via `attacks/lib/common.sh` :
- résultat fonctionnel de l'attaque tel qu'observé par le script lui-même
  (succès/échec/contenu de la réponse — jamais interprété a posteriori)
- compteurs nftables du `fw-gateway` juste avant et juste après
  (`nft list chain inet filter forward`, absent en T1 qui n'a pas de
  `fw-gateway` — c'est précisément le point de comparaison)
- `suricata/fast.log` juste avant et juste après (T3 uniquement, IDS
  absent en T1/T2 par construction)

Tout est écrit sous `evidence/<flat|segmented|hardened>/<scénario>/` avec
un `run.log` complet. `results/metrics-summary.md` est la synthèse
comparative rédigée à partir de ces fichiers — chaque ligne du tableau s'y
retrouve tracée jusqu'à la commande et au fichier de preuve qui l'a
produite.

## 9. Limites assumées

Voir `docs/limitations.md` pour la liste complète et honnête des simplifications
(WireGuard live, échelle du lab, réalisme du trafic de fond, etc.).
