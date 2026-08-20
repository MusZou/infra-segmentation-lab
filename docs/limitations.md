# Limites assumées

Ce document liste, sans les minimiser, les endroits où ce labo s'écarte
d'un déploiement réel — soit par contrainte d'environnement (sandbox sans
accès réseau complet, sans hyperviseur), soit par choix de conception
délibéré. Chaque point ci-dessous a été identifié en testant réellement le
comportement (pas en le supposant), et le comportement observé est
documenté avec la commande qui l'a révélé.

## 1. `net.bridge.bridge-nf-call-iptables` doit être désactivé sur l'hôte Docker

C'est la limite la plus significative rencontrée pendant la construction
de ce labo, et celle qui a pris le plus de temps à diagnostiquer. Avec la
valeur par défaut de ce réglage noyau (`1`), le trafic inter-zones dans
T2/T3 était intercepté par les règles iptables automatiques de Docker
lui-même (chaînes `DOCKER` / `DOCKER-FORWARD`, conçues pour l'isolation
entre réseaux Docker et pour le NAT des ports publiés — pas pour un
conteneur multi-homed faisant office de routeur légitime entre plusieurs
de ses propres réseaux) et abandonné **avant même d'atteindre fw-gateway**
— `tcpdump` lancé DANS le namespace réseau de fw-gateway ne voyait
littéralement aucun paquet, alors que le même paquet était bien visible en
train de quitter l'interface de l'attaquant côté hôte. Le correctif —
`scripts/host-setup.sh`, à exécuter une fois sur la machine hôte avant de
lancer T2 ou T3 — désactive ce comportement pour que le seul point
d'application de la politique reste, comme prévu, le ruleset nftables
*à l'intérieur* de fw-gateway. Voir le commentaire en tête de ce script
pour le détail complet du diagnostic (ARP et FDB corrects, routage correct
dans chaque conteneur, seule la relève L2→L3 sur le pont était en cause).

Ceci n'est pas spécifique à cet environnement de sandbox : c'est un
comportement Docker standard, documenté, qui peut surprendre sur
n'importe quel hôte Linux où `br_netfilter` est chargé.

## 2. Les paramètres réseau noyau (CIS 3.3.x) ne peuvent pas être modifiés à chaud dans un conteneur

Tenter d'appliquer `net.ipv4.ip_forward`, `rp_filter`, etc. via un module
Ansible classique (`ansible.posix.sysctl`, exécuté à chaud dans le
conteneur en cours d'exécution) échouait silencieusement : le module
rapportait "changed" mais la valeur réelle ne changeait jamais
(`sysctl: setting key "...", ignoring: Read-only file system`). Docker
monte `/proc/sys` en lecture seule dans un conteneur sauf si la clé a été
déclarée au moment de la **création** du conteneur (`docker run --sysctl`
/ `sysctls:` en docker-compose) — aucune capacité (`NET_ADMIN` compris) ne
contourne cela après coup. La solution retenue est donc d'appliquer ces
paramètres via `sysctls:` dans `docker-compose.hardened.yml`
(voir ce fichier) plutôt que via une tâche Ansible, ce qui est en réalité
la manière *correcte* de le faire pour un paramètre namespacé sur un hôte
conteneurisé — pas un contournement. `ansible/roles/common_cis` ne fait
plus qu'un relevé en lecture de ces valeurs pour la preuve, avec un
commentaire expliquant pourquoi.

## 3. `UsePAM no` casse l'authentification par clé pour un compte à mot de passe verrouillé

Trouvé en testant réellement la connexion SSH après durcissement : la
configuration SSH durcie déployée par `ansible/roles/bastion_hardening`
verrouille le mot de passe local de `sysadmin` (`passwd -l`, en plus de
désactiver `PasswordAuthentication`) — défense en profondeur classique.
Mais sans `UsePAM yes` (le défaut Ubuntu/Debian, différent du défaut
amont d'OpenSSH), sshd fait sa propre vérification de validité du compte
et traite un mot de passe verrouillé (`!` en tête de hash) comme "compte
désactivé", ce qui rejette **toutes** les méthodes d'authentification, y
compris par clé publique — pas seulement le mot de passe. Le symptôme
observé : une clé correctement installée dans `authorized_keys`, avec les
permissions attendues, rejetée avec `Permission denied (publickey)`. Le
correctif (`UsePAM yes` explicite dans
`ansible/roles/bastion_hardening/templates/sshd_config.j2`) restaure le
comportement attendu — voir le commentaire à cet endroit du fichier pour
le détail.

## 4. Le tunnel WireGuard n'est pas établi en direct dans cette session

`wireguard/generate-keys.sh` génère de vraies paires de clés Curve25519 et
produit des fichiers `wg0.conf` serveur/client valides (validés
syntaxiquement avec `wg-quick strip`, voir la sortie de ce script) — mais
aucun tunnel chiffré n'est réellement monté entre deux machines dans cette
session : cela demanderait un module noyau WireGuard actif des deux côtés
(le sandbox où ce labo a été construit ne permet pas de charger de module
noyau) ou une implémentation userspace (`wireguard-go`) sur les deux
extrémités, plus deux hôtes réseau distincts. Ce que ce projet démontre
et prouve : la génération de clés, le rendu de configuration, la
séparation client/serveur, le split-tunneling (`AllowedIPs` limité au
zone-vpn), et surtout l'intégration avec la politique firewall (la règle
`zone_vpn -> admin-bastion:22` dans `firewall/nftables/ruleset.nft`
n'a aucune idée que le trafic est arrivé par WireGuard — elle filtre par
adresse IP source, exactement comme elle le ferait pour un vrai tunnel
établi). `vpn-client-sim` simule la *position réseau* qu'un admin
authentifié par WireGuard obtiendrait (une IP sur net-vpn), pas le
protocole lui-même. Pour établir un vrai tunnel : générer les clés avec ce
même script sur deux machines réelles (ou VMs) avec `wireguard-tools`
installé, suivre les instructions dans `wireguard/generate-keys.sh`.

## 5. Certains contrôles CIS ont un effet limité dans un conteneur

`docs/cis-mapping.md` marque explicitement, contrôle par contrôle, ceux
qui sont pleinement effectifs ici contre ceux qui sont seulement
"correctement configurés" faute d'un vrai noyau/hôte dédié. Le cas le
plus net est `auditd` : le paquet s'installe et le service peut être
"démarré" au sens `service auditd start`, mais le sous-système d'audit du
noyau Linux (`CAP_AUDIT_CONTROL`, la socket netlink `audit`) est une
ressource globale au noyau HÔTE, pas namespacée par conteneur — un
conteneur ne peut pas avoir "son" auditd fonctionnel indépendamment des
autres. Ce projet installe et configure le paquet (le contrôle CIS 4.1.x
demande une configuration cohérente, ce qui reste vérifiable), documente
qu'il ne tourne pas réellement ici, et n'invente pas de journal d'audit
factice pour faire "comme si".

## 6. Segmentation Docker vs segmentation réseau physique/VLAN

Le mécanisme réel utilisé ici — espaces de noms réseau Linux, ponts
Linux par réseau Docker, routage/filtrage nftables dans le namespace d'un
conteneur multi-homed — est le même mécanisme sous-jacent que celui d'un
grand nombre de déploiements de production modernes (Kubernetes NetworkPolicy,
service mesh, la plupart des "micro-segmentation" logicielles). Ce n'est
*pas* la même chose qu'une segmentation VLAN 802.1Q sur commutateurs
physiques ou qu'un pare-feu matériel dédié : il n'y a ici qu'un seul noyau
partagé par tous les conteneurs (contrairement à des VLANs isolés par du
matériel), et `fw-gateway` est un conteneur Linux ordinaire, pas un
appliance durci. Le choix explicite de ce projet (voir la contrainte
initiale : pas d'hyperviseur ni d'appliance virtuelle lourde dans un
environnement de sandbox) a été de privilégier un mécanisme réel et
vérifiable plutôt qu'une simulation — au prix de cette différence
d'échelle, assumée plutôt que dissimulée.

## 7. La vulnérabilité applicative de DVWA n'est jamais corrigée entre les topologies

Voir `results/metrics-summary.md` : l'étape 2 du kill chain (exécution de
code à distance sur DVWA) réussit identiquement dans T1, T2 et T3. C'est
volontaire — ce projet mesure l'effet de la segmentation réseau et du
durcissement système, pas celui d'un correctif applicatif — mais cela
signifie que les résultats de ce labo ne doivent pas être lus comme "DVWA
est sécurisé en T3". DVWA reste, par construction, une application
volontairement vulnérable dans les 3 topologies.

## 8. Suricata n'a pas de flux de règles réel

`suricata/rules/custom.rules` contient 8 règles écrites à la main et
ciblées sur les scénarios de ce labo (voir leur tag MITRE ATT&CK
individuel), pas un flux de règles communautaire (ET Open, etc.) — cet
environnement n'a pas d'accès sortant vers les registres/dépôts qu'un tel
flux nécessiterait au moment de la construction. Suricata lui-même est le
vrai moteur (détection par signature, `af-packet`, sorties `fast.log` /
`eve.json` standard) ; c'est le contenu du flux qui est réduit et
spécifique à ce labo plutôt qu'exhaustif.
