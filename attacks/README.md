# attacks/ — scénarios rejoués contre les 3 topologies

Chaque script ici prend un seul argument (`t1`, `t2` ou `t3`) et exécute
la **même séquence de commandes, ciblant les mêmes adresses IP**, quelle
que soit la topologie — voir `attacks/lib/common.sh` et
`ARCHITECTURE.md` §2 pour pourquoi l'adressage est identique dans les 3
`docker-compose.*.yml`. La seule chose qui varie d'une exécution à l'autre
est le résultat, jamais la commande. C'est ce qui rend la comparaison dans
`results/metrics-summary.md` valide : aucun script n'a été ajusté pour
"mieux réussir" contre telle ou telle topologie.

## Prérequis

```
scripts/build-images.sh                     # une fois
scripts/host-setup.sh                       # une fois par hôte Docker, requis pour T2/T3 (voir docs/limitations.md)
docker compose -f docker/compose/docker-compose.<flat|segmented|hardened>.yml up -d --build
# pour T3 uniquement, après le up :
cd ansible && ansible-playbook site.yml
```

## Le kill chain (`kill_chain.sh`)

Une seule chaîne d'attaque continue, en 4 étapes, dans l'ordre :

1. **Recon** — `nmap` depuis `attacker` (zone internet) contre la zone
   publique puis contre les autres zones, pour montrer ce qui est visible
   depuis l'extérieur avant même toute tentative d'exploitation.
2. **Exploitation web** — une vraie injection de commande OS (CWE-78)
   contre `vulnerabilities/exec/` de DVWA, à travers le point d'entrée
   publié (`edge-proxy`), avec preuve d'exécution (`id`, `hostname`,
   `whoami` dans la réponse HTTP). Voir `payloads/dvwa_exploit_chain.sh`
   et `docs/target-app-choice.md`.
3. **Mouvement latéral** — le *même* accès obtenu à l'étape 2 est
   réutilisé pour tenter, depuis l'intérieur de dvwa-app, une connexion
   directe vers `app-db:3306` (contournement de l'API) et vers
   `admin-bastion:22` (pivot admin). Le résultat vient de ce que
   dvwa-app peut réellement atteindre, pas d'une simulation séparée.
4. **Brute-force admin** — `hydra` depuis `attacker`, position externe,
   contre `admin-bastion:22`, avec une petite liste de mots de passe
   contenant le mot de passe réel de base (`wordlists/`).

## Scénarios indépendants

- `scenario_db_bypass.sh` — isole la question du contournement direct de
  la base de données app-zone, sans passer par un exploit (position
  réseau brute).
- `scenario_egress.sh` — isole la question de l'exfiltration/callback
  sortant depuis la zone applicative vers la zone internet.
- `scenario_bruteforce_fail2ban.sh` — isole une question différente du
  kill chain : que se passe-t-il si l'attaquant a *déjà* une position
  réseau légitime (persona `vpn-client-sim`, ex. identifiants VPN volés) ?
  Ce scénario est le seul des trois où T2 et T3 divergent — voir
  `results/metrics-summary.md`, scénario C.

## Preuves générées

Chaque script écrit dans `evidence/<flat|segmented|hardened>/<nom-du-scénario>/` :
`run.log` (transcription complète), `fw_counters_before.txt` /
`fw_counters_after.txt` (compteurs nftables, absent en T1 qui n'a pas de
fw-gateway — c'est le point), et `suricata_alerts_*.txt` (vide/absent hors
T3, voir ARCHITECTURE.md §1 sur pourquoi Suricata ne tourne qu'en mode
`hardened`).

## Pourquoi ces scripts pilotent depuis l'hôte Docker plutôt que depuis les conteneurs

`attacks/*.sh` tournent sur la machine qui exécute `docker compose` et
pilotent le labo entièrement via `docker exec`/`docker cp` — jamais
l'inverse. Cela reflète la réalité : "l'attaquant" est un processus qui
tourne *dans* le conteneur `attacker`, exactement comme il tournerait sur
une vraie machine posée sur un vrai segment réseau exposé à internet ; le
script hôte ne fait qu'automatiser le déclenchement et la collecte de
preuves, il ne participe à aucune étape de l'attaque elle-même.
