# infra-segmentation-lab

Labo d'infrastructure segmentée avec pare-feu, VPN, IDS et durcissement
système CIS — démonstration mesurée (avant/après) de l'effet de la
segmentation réseau et du durcissement hôte face à un kill chain complet
et 3 scénarios d'attaque indépendants, rejoués à l'identique sur 3
topologies : plate, segmentée, et segmentée + durcie.

Troisième projet d'un portfolio de cybersécurité, après un test
d'intrusion applicatif ([juiceshop-pentest](https://github.com/MusZou/juiceshop-pentest))
et un labo de détection SOC ([soc-detection-engineering-lab](https://github.com/MusZou/soc-detection-engineering-lab)).
Celui-ci change d'angle : au lieu d'auditer une application ou de détecter
des attaques après coup, il construit et mesure une infrastructure —
segmentation réseau, pare-feu, VPN, IDS, durcissement système automatisé —
puis prouve son effet avec les mêmes attaques rejouées avant et après.

## Résultat en une image

![Topologie segmentée et durcie](docs/diagrams/topology-after-segmented-hardened.svg)

*(topologie "avant" : [docs/diagrams/topology-before-flat.svg](docs/diagrams/topology-before-flat.svg))*

## Ce que ce projet démontre, avec preuves

| | T1 — plat | T2 — segmenté | T3 — segmenté + durci |
|---|---|---|---|
| Recon externe (`admin-bastion:22`) | ouvert | filtré | filtré |
| RCE réelle sur DVWA (injection de commande) | réussie | réussie | réussie *(volontaire, voir plus bas)* |
| Mouvement latéral depuis ce RCE (DB-bypass + pivot admin) | réussi | **bloqué** | **bloqué** |
| Brute-force admin, position externe | cassé en ~3s | **bloqué réseau** | **bloqué réseau** |
| Credential-stuffing, position VPN déjà autorisée | cassé | **cassé aussi** (pas de durcissement hôte) | **bloqué** (auth par clé seule + fail2ban) |
| Détection (IDS) | aucune | aucune | alertes Suricata taguées MITRE ATT&CK |

Table complète, avec chaque ligne reliée à un fichier de preuve réel
(logs de commandes, compteurs nftables avant/après, alertes Suricata) :
[`results/metrics-summary.md`](results/metrics-summary.md).

La ligne "RCE réelle sur DVWA" réussit dans les 3 topologies **volontairement** :
ce projet mesure l'effet de la segmentation et du durcissement, pas celui
d'un correctif applicatif — voir la section Limites plus bas.

## Architecture

5 zones réseau (`internet`, `public`, `app`, `admin`, `vpn`), chacune un
réseau Docker isolé, reliées uniquement par `fw-gateway` — le seul
conteneur multi-homed du labo, avec une règle nftables explicite et
justifiée par lien autorisé (voir [`ARCHITECTURE.md`](ARCHITECTURE.md) §2-4
et [`firewall/nftables/ruleset.nft`](firewall/nftables/ruleset.nft)).
En mode durci (T3), le même `fw-gateway` fait aussi tourner Suricata en
IDS passif sur ses 5 interfaces, et `ansible/site.yml` applique un
durcissement CIS Ubuntu 24.04 sur les 6 hôtes non-routeurs — voir
[`docs/cis-mapping.md`](docs/cis-mapping.md) pour le détail contrôle par
contrôle.

Contrainte de conception assumée dès le départ (après un échec en
environnement sandbox sur une architecture précédente basée sur un
hyperviseur/appliance virtuelle lourde) : tout tourne en conteneurs Docker
avec des réseaux isolés simulant les zones/VLANs et nftables comme
pare-feu — un mécanisme réel et vérifiable (espaces de noms réseau Linux,
vraies règles de filtrage avec compteurs) plutôt qu'une simulation, au prix
d'une différence d'échelle avec un déploiement matériel — voir
[`docs/limitations.md`](docs/limitations.md) §6.

## Trois trouvailles techniques, documentées avec leur diagnostic complet

Construire ce labo a fait remonter trois comportements réels, chacun
diagnostiqué par test plutôt que supposé, et corrigé :

1. **`net.bridge.bridge-nf-call-iptables`** doit être désactivé sur l'hôte
   Docker pour qu'un conteneur multi-homed puisse router entre plusieurs
   réseaux Docker — sinon les règles iptables automatiques de Docker
   lui-même interceptent silencieusement le trafic inter-zones avant qu'il
   n'atteigne le pare-feu du labo. → [`scripts/host-setup.sh`](scripts/host-setup.sh)
2. **`/proc/sys` est monté en lecture seule** dans un conteneur Docker sauf
   déclaration explicite au moment de la création (`sysctls:` en
   docker-compose) — un module Ansible classique rapporte "changed" sans
   que la valeur change réellement. → paramètres réseau appliqués via
   `docker-compose.hardened.yml`, pas via Ansible.
3. **`UsePAM no` + mot de passe verrouillé = authentification par clé
   rejetée**, pas seulement par mot de passe — trouvé en testant une vraie
   connexion SSH après durcissement.

Détail complet des trois : [`docs/limitations.md`](docs/limitations.md).

## Reproduire

```bash
git clone <ce dépôt> && cd infra-segmentation-lab
scripts/build-images.sh                                    # construit les 9 images

# T1 — plat (baseline)
docker compose -f docker/compose/docker-compose.flat.yml up -d --build

# T2 — segmenté (nécessite le prérequis hôte une fois) :
sudo scripts/host-setup.sh
docker compose -f docker/compose/docker-compose.segmented.yml up -d --build

# T3 — segmenté + durci :
sudo scripts/host-setup.sh
docker compose -f docker/compose/docker-compose.hardened.yml up -d --build
cd ansible && ansible-playbook site.yml && cd ..

# Rejouer les attaques (n'importe quelle topologie active) :
cd attacks && ./kill_chain.sh t3 && ./scenario_db_bypass.sh t3 && \
  ./scenario_egress.sh t3 && ./scenario_bruteforce_fail2ban.sh t3
```

Le site public de chaque topologie est exposé sur `http://localhost:8081`
(T1), `:8082` (T2), `:8083` (T3). Accès VPN admin : voir
[`wireguard/generate-keys.sh`](wireguard/generate-keys.sh) et
[`ARCHITECTURE.md`](ARCHITECTURE.md) §7.

## Structure du dépôt

`ARCHITECTURE.md` — document de conception de référence (zones, adressage,
matrice de filtrage, scénarios, méthodologie de preuve). `docker/` — une
image par rôle (9 au total). `docker/compose/` — les 3 topologies.
`firewall/nftables/` — le ruleset unique partagé par T2 et T3.
`suricata/` — config patchée + règles custom taguées MITRE ATT&CK.
`wireguard/` — génération de clés + templates de configuration.
`ansible/` — playbook et rôles de durcissement CIS. `attacks/` — kill
chain + scénarios indépendants, rejouables à l'identique sur les 3
topologies. `evidence/` — sorties brutes de chaque exécution d'attaque,
par topologie. `results/metrics-summary.md` — synthèse comparative.
`docs/` — diagrammes, choix de la cible, mapping CIS, limites assumées.
`report/` — rapport PDF professionnel.

## Périmètre et légalité

Labo entièrement auto-hébergé et isolé, aucune cible tierce, aucun système
en dehors des conteneurs listés ci-dessus. Identifiants publiés
volontairement faibles à des fins de démonstration — voir
[`SECURITY-NOTE.md`](SECURITY-NOTE.md) pour le détail et ce qui n'est
délibérément pas publié (clés privées réelles).
