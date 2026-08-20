# -*- coding: utf-8 -*-
# Sections 2-11. Exec'd from generate_report.py with story/styles/helpers in scope.

# ============================================================ 2. ARCHITECTURE
story.append(H1("2. Architecture"))
story.append(P(
    "L'infrastructure est découpée en 5 zones réseau, chacune un réseau Docker isolé avec son propre "
    "sous-réseau /24, reliées uniquement par <font face='Courier'>fw-gateway</font> — le seul conteneur "
    "de tout le labo attaché aux 5 réseaux à la fois. Aucun autre conteneur ne peut atteindre une zone "
    "qui n'est pas la sienne sans transiter par ce point unique, où une politique de refus par défaut "
    "puis une liste explicite d'autorisations est appliquée avec nftables."
))

story.append(H2("2.1 Topologie « avant » — plate"))
story.append(Image(os.path.join(DIAG, "topology-before-flat.png"), width=16.5 * cm, height=16.5 * cm * 560 / 980))
story.append(P("Figure 1 — Topologie T1 : tous les hôtes sur un seul réseau Docker, sans pare-feu, sans IDS, sans durcissement. Référence de mesure.", "Caption"))
story.append(PageBreak())

story.append(H2("2.2 Topologie « après » — segmentée (T2) et durcie (T3)"))
story.append(Image(os.path.join(DIAG, "topology-after-segmented-hardened.png"), width=17.2 * cm, height=17.2 * cm * 800 / 1220))
story.append(P("Figure 2 — Topologies T2/T3 : 5 zones isolées, fw-gateway comme unique passage inter-zones. T3 ajoute Suricata (indiqué en violet) et le durcissement CIS sur les 6 hôtes non-routeurs.", "Caption"))

story.append(H2("2.3 Adressage et rôles"))
zone_rows = [
    ["Zone", "Sous-réseau", "Hôtes", "Rôle"],
    ["internet", "172.20.0.0/24", "attacker", "Position externe non fiable"],
    ["public", "172.20.1.0/24", "edge-proxy, dvwa-app, dvwa-db", "Seule zone exposée publiquement (port 80 via edge-proxy)"],
    ["app", "172.20.2.0/24", "app-api, app-db", "Logique métier interne, jamais exposée directement"],
    ["admin", "172.20.3.0/24", "admin-bastion", "Administration, accessible en SSH uniquement depuis la zone VPN"],
    ["vpn", "172.20.4.0/24", "vpn-client-sim", "Position réseau obtenue après authentification WireGuard"],
]
story.append(data_table(
    [[para_cell(c, 8.4) if i == 0 else para_cell(c) for c in row] for i, row in enumerate(zone_rows)],
    col_widths=[2.4 * cm, 3 * cm, 5.3 * cm, 6.6 * cm]
))
story.append(Spacer(1, 10))

story.append(H2("2.4 Matrice de politique de filtrage (fw-gateway)"))
story.append(P(
    "Chaque règle du fichier <font face='Courier'>firewall/nftables/ruleset.nft</font> porte un "
    "commentaire justifiant sa raison d'être ; les refus significatifs sont en plus explicitement "
    "journalisés avec un préfixe dédié (plutôt que de compter uniquement sur le refus par défaut en fin "
    "de chaîne) pour que chaque scénario produise une preuve non ambiguë."
))
fw_rows = [
    ["Source → Destination", "Port", "Décision", "Justification"],
    ["internet → edge-proxy (public)", "tcp/80", "ACCEPT", "Seul service réellement destiné au public"],
    ["public → app-api (app)", "tcp/8080", "ACCEPT", "Le frontal appelle l'API interne, jamais la base directement"],
    ["vpn → admin-bastion (admin)", "tcp/22", "ACCEPT", "Seul chemin vers l'administration SSH"],
    ["admin-bastion → public / app", "tcp/22", "ACCEPT", "Bastion/jump-host pour maintenance, initié par l'admin"],
    ["public → app-db (app)", "tcp/3306", "DROP + log FWDROP-DBBYPASS", "Contournement direct de l'API interdit"],
    ["public / app → admin", "tout", "DROP + log FWDROP-LATERAL", "Aucun mouvement latéral vers l'administration"],
    ["public / app → internet", "tout", "DROP + log FWDROP-EGRESS", "Pas d'initiation de connexion sortante non prévue"],
    ["internet → app / admin (direct)", "tout", "DROP + log FWDROP-EXTDIRECT", "Aucun accès direct aux zones internes"],
    ["(tout le reste)", "—", "DROP + log FWDROP-OTHER", "Politique par défaut : tout ce qui n'est pas explicitement listé est refusé"],
]
story.append(data_table(
    [[para_cell(c, 8.0) if i == 0 else para_cell(c, 7.8) for c in row] for i, row in enumerate(fw_rows)],
    col_widths=[5.4 * cm, 2.1 * cm, 3.9 * cm, 5.9 * cm], small=True
))
story.append(Spacer(1, 10))

story.append(H2("2.5 Accès admin par VPN (WireGuard)"))
story.append(P(
    "Le sous-réseau <font face='Courier'>net-vpn</font> représente la frontière qu'une interface "
    "WireGuard <font face='Courier'>wg0</font> crée en production : nftables filtre sur l'adresse "
    "réseau source pour n'autoriser que les clients VPN à atteindre le bastion admin, exactement de la "
    "même façon que le trafic soit arrivé par un vrai tunnel chiffré ou, dans ce labo, directement sur "
    "ce sous-réseau. De vraies paires de clés WireGuard (Curve25519) et des fichiers de configuration "
    "serveur/client complets et directement déployables sont générés par "
    "<font face='Courier'>wireguard/generate-keys.sh</font> et validés syntaxiquement. La limite "
    "précise de cet environnement de développement — l'absence de module noyau WireGuard empêchant "
    "l'établissement d'un tunnel chiffré <i>en direct</i> dans cette session — est documentée en "
    "section 9 ; elle n'affecte que la capture live du handshake, pas la logique de contrôle d'accès, "
    "qui elle est testée et prouvée (section 4)."
))

story.append(H2("2.6 Détection réseau (Suricata)"))
story.append(P(
    "En mode durci (T3), <font face='Courier'>fw-gateway</font> fait tourner Suricata en IDS passif, "
    "observant simultanément ses 5 interfaces (une par zone) via af-packet. 8 règles ciblées ont été "
    "écrites pour les scénarios de ce labo (reconnaissance, injection de commande DVWA, mouvement "
    "latéral, brute-force SSH, contournement de base de données, exfiltration), chacune taguée avec sa "
    "technique MITRE ATT&amp;CK correspondante — voir section 6 pour les alertes réellement déclenchées "
    "pendant les tests."
))
story.append(PageBreak())

# ============================================================ 3. METHODOLOGIE
story.append(H1("3. Méthodologie"))
story.append(P(
    "Trois topologies strictement comparables sont construites à partir des <i>mêmes images "
    "applicatives</i> — seule l'infrastructure qui les entoure change d'une topologie à l'autre. C'est "
    "cette invariance qui rend la comparaison scientifiquement valide : une différence de résultat "
    "entre deux topologies ne peut venir que de l'infrastructure, jamais de l'application elle-même."
))
topo_rows = [
    ["Topologie", "Segmentation réseau", "Pare-feu", "IDS", "Durcissement CIS"],
    ["T1 — plate", "Non (1 seul réseau)", "Non", "Non", "Non"],
    ["T2 — segmentée", "Oui (5 zones)", "Oui (nftables)", "Non", "Non"],
    ["T3 — segmentée + durcie", "Oui (5 zones)", "Oui (nftables)", "Oui (Suricata)", "Oui (Ansible / CIS)"],
]
story.append(data_table(
    [[para_cell(c, 8.6) if i == 0 else para_cell(c) for c in row] for i, row in enumerate(topo_rows)],
    col_widths=[4.3 * cm, 3.6 * cm, 3 * cm, 2.5 * cm, 3.8 * cm]
))
story.append(Spacer(1, 10))

story.append(H2("3.1 Le kill chain"))
story.append(P(
    "Une seule narration continue en 4 étapes, rejouée à l'identique (même script, mêmes adresses IP "
    "cibles) sur les 3 topologies par <font face='Courier'>attacks/kill_chain.sh</font> :"
))
kill_steps = [
    ["1. Reconnaissance", "nmap depuis la position externe (attacker) contre la zone publique puis contre les autres zones."],
    ["2. Exploitation web", "Injection de commande OS réelle (CWE-78) contre la vulnérabilité <font face='Courier'>vulnerabilities/exec/</font> de DVWA, à travers le point d'entrée publié — preuve d'exécution capturée dans la réponse HTTP."],
    ["3. Mouvement latéral", "Le même accès obtenu à l'étape 2 est réutilisé pour tenter, depuis l'intérieur du conteneur compromis, une connexion directe vers la base de données applicative et vers le bastion admin."],
    ["4. Brute-force admin", "hydra depuis la position externe contre le SSH du bastion, avec une liste de 6 mots de passe incluant le mot de passe réel de base."],
]
story.append(data_table(
    [["Étape", "Description"]] + [[para_cell(f"<b>{a}</b>", 8.4), para_cell(b, 8.4)] for a, b in kill_steps],
    col_widths=[4 * cm, 13.2 * cm]
))
story.append(Spacer(1, 10))

story.append(H2("3.2 Scénarios indépendants"))
story.append(P(
    "Trois scénarios supplémentaires, indépendants du kill chain, isolent chacun un contrôle précis : "
    "<b>A — contournement direct de base de données</b> (position réseau brute, sans exploit) ; "
    "<b>B — exfiltration / callback sortant</b> depuis la zone applicative vers la zone internet ; "
    "<b>C — credential-stuffing depuis une position déjà autorisée</b> (persona VPN, ex. identifiants "
    "volés), le seul des trois scénarios où T2 et T3 divergent (section 5)."
))

story.append(H2("3.3 Collecte de preuve"))
story.append(P(
    "Chaque script d'attaque capture sa propre preuve au moment de l'exécution, sans interprétation a "
    "posteriori : le résultat fonctionnel observé directement (contenu de la réponse HTTP, code de "
    "sortie, message d'erreur), un instantané des compteurs de paquets nftables du fw-gateway juste "
    "avant et juste après (absent en T1, qui n'a pas de fw-gateway — c'est précisément le point de "
    "comparaison), et le contenu du journal d'alertes Suricata juste avant et juste après (T3 "
    "uniquement). Tout est écrit sous <font face='Courier'>evidence/&lt;flat|segmented|hardened&gt;/</font> "
    "avec un journal de transcription complet — chaque ligne du tableau de la section suivante est "
    "traçable jusqu'à un de ces fichiers."
))
story.append(PageBreak())

# ============================================================ 4. DEMONSTRATION KILL CHAIN
story.append(H1("4. Démonstration avant / après — kill chain"))
story.append(H2("4.1 Résultat global"))
kc_rows = [
    ["Étape", "T1 — plat", "T2 — segmenté", "T3 — segmenté + durci"],
    ["1. Recon (admin-bastion:22, zone internet)", "open", "filtered", "filtered"],
    ["2. RCE DVWA (vulnerabilities/exec/)", "réussie", "réussie *", "réussie *"],
    ["3. Lat. mvt — DB-bypass (app-db:3306)", "REACHABLE", "BLOCKED", "BLOCKED"],
    ["3. Lat. mvt — pivot admin (bastion:22)", "REACHABLE", "BLOCKED", "BLOCKED"],
    ["4. Brute-force admin (hydra, externe)", "cassé (~3s)", "jamais atteint (réseau)", "jamais atteint (réseau)"],
]
story.append(data_table(
    [[verdict_cell(c) if i > 0 and j > 0 else para_cell(c, 8.4) for j, c in enumerate(row)] for i, row in enumerate(kc_rows)],
    col_widths=[6.5 * cm, 3.5 * cm, 3.6 * cm, 3.6 * cm]
))
story.append(P(
    "* L'étape 2 réussit identiquement dans les 3 topologies — volontairement : ce projet mesure l'effet "
    "de la segmentation et du durcissement, pas celui d'un correctif applicatif sur DVWA (voir section "
    "9). C'est justement parce que le point de départ de l'étape 3 est rigoureusement identique dans les "
    "3 cas (un shell www-data sur dvwa-app) que la comparaison des étapes 3 et 4 est valide.", "Small"
))
story.append(Spacer(1, 6))

story.append(H2("4.2 Étape 2-3 — preuve d'exécution et mouvement latéral (extraits réels)"))
story.append(P("Requête d'exploitation (identique sur les 3 topologies), réponse HTTP capturée :"))
story.append(code(
    "POST /vulnerabilities/exec/  ip=127.0.0.1 ; echo RCE_PROOF_START ; id ; hostname ; whoami\n\n"
    "<pre>RCE_PROOF_START\nuid=33(www-data) gid=33(www-data) groups=33(www-data)\ncb6f8758d09a\nwww-data\nRCE_PROOF_END</pre>"
))
story.append(P("Réutilisation du même accès pour la sonde de mouvement latéral — résultat en T1 (plat) :"))
story.append(code(
    "<pre>LATMOVE_DBBYPASS_START\nAPPDB_3306_REACHABLE\nLATMOVE_BASTION_START\nBASTION_22_REACHABLE\nLATMOVE_END</pre>"
))
story.append(P("Même requête, exécutée à l'identique, résultat en T2 et en T3 :"))
story.append(code(
    "<pre>LATMOVE_DBBYPASS_START\nAPPDB_3306_BLOCKED\nLATMOVE_BASTION_START\nBASTION_22_BLOCKED\nLATMOVE_END</pre>"
))

story.append(H2("4.3 Étape 4 — brute-force admin (extraits réels)"))
story.append(P("T1 — plat : hydra atteint le service SSH et casse le mot de passe en quelques secondes :"))
story.append(code(
    "[DATA] attacking ssh://172.20.3.10:22/\n"
    "[22][ssh] host: 172.20.3.10   login: sysadmin   password: LabAdmin_2026!\n"
    "1 of 1 target successfully completed, 1 valid password found"
))
story.append(P("T2 / T3 — segmenté : hydra ne parvient même pas à établir la connexion TCP :"))
story.append(code(
    "[DATA] attacking ssh://172.20.3.10:22/\n"
    "[ERROR] could not connect to ssh://172.20.3.10:22 - Timeout connecting to 172.20.3.10"
))
story.append(P(
    "Preuve corroborante côté pare-feu — extrait du diff des compteurs nftables "
    "(<font face='Courier'>evidence/hardened/kill_chain/fw_counters_{before,after}.txt</font>) sur la "
    "même exécution : chaque tentative bloquée incrémente un compteur nommé et attribuable, pas un "
    "compteur générique.", "BodyJust"
))
story.append(code(
    "ip saddr @zone_public ip daddr 172.20.2.12 tcp dport 3306 ... drop   # 3 -> 6 packets\n"
    "ip saddr @zone_public ip daddr @zone_admin ... drop                  # 6 -> 9 packets\n"
    "ip saddr @zone_internet ip daddr 172.20.1.10 tcp dport 80 ... accept # 8 -> 17 packets"
))
# (no forced PageBreak here: this trailing 3-line excerpt is too short to justify starting a
# fresh page on its own — letting section 5 follow directly avoids a near-empty page while every
# other major section below still gets its own page break.)

# ============================================================ 5. SCENARIOS INDEPENDANTS
story.append(H1("5. Scénarios d'attaque indépendants"))
sc_rows = [
    ["Scénario", "T1 — plat", "T2 — segmenté", "T3 — segmenté + durci"],
    ["A. DB-bypass direct (dvwa-app → app-db:3306)", "REACHABLE", "BLOCKED", "BLOCKED"],
    ["B. Exfiltration / callback (dvwa-app → attacker:9001)", "CALLBACK_SUCCEEDED", "CALLBACK_BLOCKED", "CALLBACK_BLOCKED"],
    ["C. Credential-stuffing, position VPN déjà autorisée", "cassé", "cassé", "bloqué"],
]
story.append(data_table(
    [[verdict_cell(c) if i > 0 and j > 0 else para_cell(c, 8.4) for j, c in enumerate(row)] for i, row in enumerate(sc_rows)],
    col_widths=[6.6 * cm, 3.6 * cm, 3.6 * cm, 3.6 * cm]
))
story.append(Spacer(1, 10))
story.append(P(
    "Le scénario C est le plus instructif des trois : c'est le seul où T2 et T1 se comportent de façon "
    "identique. La segmentation réseau autorise volontairement <font face='Courier'>net-vpn → "
    "admin-bastion:22</font> — c'est le chemin légitime d'un administrateur. Un attaquant qui a déjà "
    "cette position réseau (par exemple des identifiants VPN volés) n'est donc arrêté par aucune règle "
    "nftables en T2, où fail2ban n'est ni configuré ni démarré et où l'authentification par mot de passe "
    "reste active :"
))
story.append(code(
    "# T2 — segmenté seul, depuis vpn-client-sim :\n"
    "[22][ssh] host: 172.20.3.10   login: sysadmin   password: LabAdmin_2026!\n"
    "1 of 1 target successfully completed, 1 valid password found"
))
story.append(P("Seul le durcissement système de T3 ferme cette voie — l'authentification par mot de passe est refusée avant même qu'une tentative ne soit comptée :"))
story.append(code(
    "# T3 — durci, depuis vpn-client-sim, même commande :\n"
    "[ERROR] target ssh://172.20.3.10:22/ does not support password authentication (method reply 4)."
))
story.append(P(
    "C'est la preuve concrète que segmentation et durcissement système sont deux contrôles "
    "complémentaires et non redondants : aucun des deux ne peut remplacer l'autre pour ce scénario "
    "précis. Voir section 7 pour le détail du durcissement appliqué."
))
story.append(PageBreak())

# ============================================================ 6. DETECTION
story.append(H1("6. Détection réseau (IDS)"))
story.append(P(
    "Suricata ne tourne que sur T3 — T1 et T2 n'ont donc, par construction, aucune capacité de "
    "détection réseau : une attaque bloquée par le pare-feu de T2 l'est <i>silencieusement</i>, sans "
    "aucune trace consultable. C'est un point de comparaison à part entière, indépendant du blocage "
    "lui-même."
))
ids_rows = [
    ["Règle (SID)", "Déclenchée par", "Technique MITRE ATT&CK", "Classification"],
    ["9000005 — LAB DB-BYPASS", "Scénario A + kill chain étape 3", "T1210 — Exploitation of Remote Services", "Potential Corporate Privacy Violation"],
    ["9000003 — LAB LATERAL-MOVEMENT", "Kill chain étape 3 (pivot bastion)", "T1021 — Remote Services", "Attempted Information Leak"],
    ["9000004 — LAB BRUTE-FORCE", "Kill chain étape 4 / scénario C", "T1110 — Brute Force", "Attempted Administrator Privilege Gain"],
]
story.append(data_table(
    [[para_cell(c, 8.2) if i == 0 else para_cell(c, 8.0) for c in row] for i, row in enumerate(ids_rows)],
    col_widths=[4.6 * cm, 5 * cm, 5.4 * cm, 2.2 * cm], small=True
))
story.append(Spacer(1, 10))
story.append(P("Extrait réel de <font face='Courier'>evidence/hardened/kill_chain/suricata_alerts_after.txt</font>, généré par l'exécution documentée en section 4 :"))
story.append(code(
    "08/20/2026-14:28:13 [**] [1:9000005:1] LAB DB-BYPASS direct connection attempt to app-db from "
    "public zone [**] [Classification: Potential Corporate Privacy Violation] [Priority: 1] {TCP} "
    "172.20.1.11:52570 -> 172.20.2.12:3306\n"
    "08/20/2026-14:28:16 [**] [1:9000003:1] LAB LATERAL-MOVEMENT connection attempt from public/app zone "
    "toward admin zone [**] [Classification: Attempted Information Leak] [Priority: 2] {TCP} "
    "172.20.1.11:50782 -> 172.20.3.10:22"
))
story.append(P(
    "8 règles au total sont chargées (<font face='Courier'>suricata/rules/custom.rules</font>), "
    "observant simultanément les 5 interfaces zone de fw-gateway via af-packet — configuration obtenue "
    "en patchant le fichier <font face='Courier'>suricata.yaml</font> du paquet standard plutôt qu'en le "
    "réécrivant intégralement, pour limiter le risque d'erreur sur un schéma de configuration à "
    "sections nombreuses et interdépendantes."
))
story.append(PageBreak())

# ============================================================ 7. CIS
story.append(H1("7. Durcissement système (CIS)"))
story.append(P(
    "Appliqué uniquement sur T3, via <font face='Courier'>ansible/site.yml</font>, sur les 6 hôtes "
    "non-routeurs du labo. Référentiel : CIS Ubuntu Linux 24.04 LTS Benchmark, avec les numéros de "
    "contrôle croisés contre l'implémentation open-source ansible-lockdown/UBUNTU24-CIS pour éviter "
    "d'inventer des identifiants. Connexion Ansible via le plugin <font face='Courier'>docker</font> "
    "(pas SSH) — un mécanisme standard et documenté pour gérer des conteneurs, pas une facilité de "
    "labo. Table de correspondance complète, contrôle par contrôle : "
    "<font face='Courier'>docs/cis-mapping.md</font>."
))
cis_rows = [
    ["Contrôle", "Avant (T1/T2, image de base)", "Après (T3, post-Ansible)"],
    ["SSH — authentification par mot de passe", "activée", "désactivée (clé publique uniquement)"],
    ["SSH — fail2ban", "installé, jamais démarré", "démarré, maxretry=3 / bantime=1h"],
    ["Paramètres réseau noyau (hôtes non-routeurs)", "ip_forward=1, rp_filter=0, log_martians=0", "ip_forward=0, rp_filter=1, log_martians=1"],
    ["Bannière légale (/etc/issue, /etc/issue.net)", "absente", "présente sur les 6 hôtes"],
    ["Permissions /etc/passwd, /etc/shadow", "héritées de l'image de base", "vérifiées et forcées (0644 / 0640)"],
    ["rsyslog", "absent", "installé, $FileCreateMode 0640"],
]
story.append(data_table(
    [[para_cell(c, 8.3) if i == 0 else para_cell(c, 8.0) for c in row] for i, row in enumerate(cis_rows)],
    col_widths=[6 * cm, 5.6 * cm, 5.6 * cm]
))
story.append(Spacer(1, 10))
story.append(P(
    "Exécution idempotente et intégralement journalisée (<font face='Courier'>evidence/hardened/ansible/ansible-run.log</font>) "
    "— un second passage sur une infrastructure déjà durcie ne rapporte que des tâches "
    "<font face='Courier'>ok</font>, jamais de nouveau <font face='Courier'>changed</font>, preuve que "
    "la configuration cible est stable plutôt qu'appliquée par accumulation. Preuve directe de "
    "l'authentification par clé, testée en conditions réelles depuis un client SSH :"
))
story.append(code(
    "$ ssh -i admin_lab_key sysadmin@172.20.3.10 whoami\nsysadmin\nKEY_LOGIN_OK\n\n"
    "$ sshpass -p 'LabAdmin_2026!' ssh sysadmin@172.20.3.10 whoami\nPermission denied (publickey)."
))
story.append(PageBreak())

# ============================================================ 8. TROUVAILLES
story.append(H1("8. Trois trouvailles techniques"))
story.append(P(
    "Construire ce labo a fait remonter trois comportements réels, chacun diagnostiqué par test "
    "plutôt que supposé, et corrigé — ils sont présentés ici parce qu'ils illustrent une méthode "
    "(vérifier l'effet réel d'une configuration, pas seulement sa présence) plus qu'un simple journal "
    "de bugs."
))

story.append(H2("8.1 Filtrage Docker natif vs conteneur routeur multi-zone"))
story.append(P(
    "Symptôme initial : tout le trafic inter-zones échouait silencieusement, y compris les flux censés "
    "être autorisés — ARP correct, table de routage correcte dans chaque conteneur, table de "
    "correspondance MAC du pont correcte. <font face='Courier'>tcpdump</font> exécuté directement dans "
    "l'espace de noms réseau de fw-gateway ne montrait pourtant aucun paquet unicast, alors que le même "
    "paquet était visible en train de quitter l'interface de l'émetteur côté hôte. Cause réelle : "
    "<font face='Courier'>net.bridge.bridge-nf-call-iptables=1</font> (valeur par défaut sur cet hôte) "
    "fait transiter tout trafic commuté par un pont Linux à travers les règles iptables du système hôte "
    "— y compris les règles que Docker installe automatiquement pour son propre usage (isolation entre "
    "réseaux Docker, NAT des ports publiés), qui n'anticipent pas qu'un conteneur multi-homed puisse "
    "légitimement router du trafic non-NATé entre deux de ses propres réseaux. Correction : "
    "<font face='Courier'>scripts/host-setup.sh</font>, exécuté une fois sur l'hôte Docker, désactive ce "
    "comportement pour que le seul point d'application de la politique reste, comme prévu, le ruleset "
    "nftables à l'intérieur du conteneur fw-gateway."
))

story.append(H2("8.2 /proc/sys en lecture seule après le démarrage d'un conteneur"))
story.append(P(
    "Une tâche Ansible standard (<font face='Courier'>ansible.posix.sysctl</font>) rapportait "
    "\"changed\" pour les paramètres réseau noyau, mais un contrôle en lecture directe montrait la "
    "valeur inchangée. Docker monte <font face='Courier'>/proc/sys</font> en lecture seule dans un "
    "conteneur, sauf pour les clés explicitement déclarées au moment de la <i>création</i> du conteneur "
    "(<font face='Courier'>--sysctl</font> / <font face='Courier'>sysctls:</font>) — aucune capacité, "
    "<font face='Courier'>NET_ADMIN</font> compris, ne permet de contourner cela après coup, et aucun "
    "outil d'automatisation exécuté à chaud dans le conteneur ne peut donc appliquer ce type de contrôle "
    "correctement. La correction n'est pas un contournement mais la manière effectivement correcte de "
    "traiter un paramètre à portée d'espace de noms sur un hôte conteneurisé : ces paramètres sont "
    "désormais déclarés dans <font face='Courier'>docker-compose.hardened.yml</font> "
    "(<font face='Courier'>sysctls:</font>), et la tâche Ansible correspondante n'en fait plus qu'un "
    "relevé de preuve en lecture."
))

story.append(H2("8.3 UsePAM et mot de passe verrouillé : l'authentification par clé rejetée elle aussi"))
story.append(P(
    "Trouvé en testant réellement une connexion SSH après durcissement, pas en relisant la "
    "configuration : une clé correctement installée dans "
    "<font face='Courier'>authorized_keys</font>, avec les permissions attendues, était rejetée avec "
    "<font face='Courier'>Permission denied (publickey)</font>. Le compte <font face='Courier'>sysadmin</font> "
    "a son mot de passe local verrouillé (<font face='Courier'>passwd -l</font>, défense en profondeur "
    "en plus de la désactivation de <font face='Courier'>PasswordAuthentication</font>) ; sans "
    "<font face='Courier'>UsePAM yes</font> (le défaut Ubuntu/Debian, différent du défaut amont "
    "d'OpenSSH), sshd fait sa propre vérification de validité de compte et traite un mot de passe "
    "verrouillé comme \"compte désactivé\" — pour toutes les méthodes d'authentification, y compris par "
    "clé. Correction : <font face='Courier'>UsePAM yes</font> explicite dans le gabarit de configuration "
    "SSH, qui délègue cette vérification à PAM plutôt qu'à la logique native de sshd."
))
story.append(PageBreak())

# ============================================================ 9. LIMITES
story.append(H1("9. Limites assumées"))
story.append(P(
    "Trois limites supplémentaires, documentées ici sans les minimiser — le détail complet, avec "
    "commande de diagnostic à l'appui pour chacune, est dans <font face='Courier'>docs/limitations.md</font>."
))
story.append(H3("Segmentation Docker vs segmentation physique/VLAN"))
story.append(P(
    "Le mécanisme utilisé — espaces de noms réseau Linux, ponts par réseau Docker, routage/filtrage "
    "nftables dans le namespace d'un conteneur multi-homed — est le même mécanisme sous-jacent qu'un "
    "grand nombre de déploiements de micro-segmentation logicielle en production (Kubernetes "
    "NetworkPolicy, service mesh). Ce n'est pas l'équivalent d'une segmentation VLAN 802.1Q sur "
    "commutateurs physiques ou d'un pare-feu matériel dédié : un seul noyau est partagé par tous les "
    "conteneurs, et fw-gateway est un conteneur Linux ordinaire, pas une appliance durcie. Choix "
    "assumé en échange d'un mécanisme réel et vérifiable plutôt que d'une simulation, dans un "
    "environnement sans accès à un hyperviseur."
))
story.append(H3("Tunnel WireGuard non établi en direct"))
story.append(P(
    "Les clés et fichiers de configuration générés sont réels et valides ; aucun tunnel chiffré n'est "
    "monté entre deux machines dans cette session, faute de module noyau WireGuard disponible dans "
    "l'environnement de développement. La logique de contrôle d'accès associée (filtrage par adresse "
    "source sur le sous-réseau VPN) est, elle, testée et prouvée section 5."
))
story.append(H3("Application non corrigée entre les topologies"))
story.append(P(
    "L'étape 2 du kill chain (RCE sur DVWA) réussit identiquement dans les 3 topologies — volontaire, "
    "puisque ce projet mesure l'effet de l'infrastructure et non celui d'un correctif applicatif. Les "
    "résultats de ce rapport ne doivent donc pas être lus comme \"DVWA est sécurisé en T3\"."
))
story.append(PageBreak())

# ============================================================ 10. RECOMMANDATIONS
story.append(H1("10. Recommandations"))
story.append(P(
    "Pour un déploiement en conditions réelles, au-delà de ce que ce labo peut démontrer dans les "
    "limites de son environnement :"
))
recs = [
    "Valider le tunnel WireGuard de bout en bout sur deux hôtes réels (ou VMs) avec module noyau actif, "
    "puis rejouer le scénario C (section 5) à travers le tunnel effectivement chiffré plutôt que via la "
    "position réseau simulée par vpn-client-sim.",
    "Alimenter Suricata avec un flux de règles communautaire à jour (ET Open ou équivalent) en plus des "
    "8 règles ciblées écrites pour ce labo, et faire remonter ses alertes vers une pile de centralisation "
    "des logs (la chaîne de détection Sigma du deuxième projet du portfolio serait un point de "
    "convergence naturel pour une future itération — non intégrée ici par choix de portée, voir "
    "ARCHITECTURE.md).",
    "Remplacer les secrets en variables d'environnement/fichiers (mots de passe de base de données, "
    "clé applicative DVWA) par un coffre-fort de secrets (Vault, SOPS, ou équivalent géré par le "
    "fournisseur cloud) avant tout déploiement au-delà d'un labo.",
    "Étendre la couverture CIS au-delà des 6 hôtes non-routeurs actuels si l'infrastructure cible "
    "inclut des composants à état persistant réel (volumes, sauvegardes) — plusieurs chapitres du "
    "référentiel (chiffrement disque, mises à jour automatiques) ont été explicitement exclus ici faute "
    "de pertinence pour des conteneurs éphémères, mais redeviennent pertinents sur des hôtes réels.",
    "Faire tourner un test de charge/faux trafic légitime en parallèle des scénarios d'attaque pour "
    "vérifier l'absence de faux positifs Suricata sur du trafic normal — non couvert ici, le labo ne "
    "génère que du trafic applicatif minimal (health checks, chargement de pages).",
]
story.append(ListFlowable(
    [ListItem(P(r, "BodyJust"), leftIndent=6) for r in recs],
    bulletType="bullet", start="•", leftIndent=12
))
story.append(PageBreak())

# ============================================================ 11. CONCLUSION
story.append(H1("11. Conclusion"))
story.append(P(
    "Ce projet répondait à une exigence précise : ne pas se contenter de décrire une architecture "
    "segmentée, mais prouver son effet avec la même attaque rejouée avant et après. Les résultats "
    "obtenus le font sans ambiguïté — segmentation réseau et durcissement système neutralisent chacun "
    "des axes d'attaque différents, se complètent sans se recouvrir, et chaque affirmation de ce rapport "
    "renvoie à un fichier de preuve réellement produit par une commande réellement exécutée, jamais à "
    "une estimation."
))
story.append(P(
    "Au-delà du résultat final, la construction de ce labo — depuis la contrainte initiale d'un "
    "environnement sans hyperviseur jusqu'aux trois comportements techniques non triviaux diagnostiqués "
    "en section 8 — reflète une approche où la configuration n'est jamais considérée correcte parce "
    "qu'elle a l'air correcte, mais parce que son effet a été vérifié. C'est cette méthode, plus que "
    "n'importe quel outil individuel utilisé ici, que ce projet cherche à mettre en avant."
))
story.append(Spacer(1, 20))
story.append(rule())
story.append(P(
    "Dépôt complet, reproductible, avec l'intégralité des preuves brutes : "
    "<font face='Courier'>github.com/MusZou/infra-segmentation-lab</font>", "Small"
))
