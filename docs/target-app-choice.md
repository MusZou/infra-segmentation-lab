# Choix de la cible d'entrée publique : DVWA

## Pourquoi pas Juice Shop à nouveau

Le premier projet du portfolio ([juiceshop-pentest](https://github.com/MusZou/juiceshop-pentest))
utilise déjà OWASP Juice Shop comme cible. Réutiliser la même application
ici aurait affaibli ce troisième projet de deux façons : cela aurait donné
l'impression d'un manque de familiarité avec l'écosystème des applications
volontairement vulnérables, et surtout cela aurait mélangé deux angles
d'analyse différents — le projet 1 mesure des vulnérabilités *dans*
l'application, celui-ci mesure ce qu'une infrastructure fait *autour*
d'elle. Utiliser une cible différente rend cette distinction visible au
premier coup d'œil sur le portfolio.

## Pourquoi DVWA spécifiquement

DVWA (Damn Vulnerable Web Application, `digininja/DVWA`) a été choisi
plutôt que d'autres alternatives (bWAPP, Mutillidae, WebGoat...) pour des
raisons concrètes, pas seulement de notoriété :

Le réglage de niveau de sécurité intégré (`low` / `medium` / `high` /
`impossible`) permet de choisir une vulnérabilité précise et de garder son
comportement stable et reproductible d'une exécution à l'autre — important
ici puisque le même exploit doit être rejoué à l'identique sur 3
topologies pour que la comparaison ait un sens (voir
`attacks/kill_chain.sh`). La vulnérabilité de *command injection*
(`vulnerabilities/exec/`) en particulier donne une vraie exécution de
commande côté serveur avec une sortie directement lisible dans la réponse
HTTP, ce qui en fait un point de départ naturel et honnête pour la suite
de la chaîne d'attaque (mouvement latéral) — voir plus bas.

L'application est légère (Apache/PHP/MariaDB), ce qui correspond à la
contrainte du projet : tout doit tourner en conteneurs dans un
environnement de sandbox sans hyperviseur ni ressources illimitées (voir
la leçon apprise mentionnée dans la description du projet). Le dépôt est
public, maintenu, et l'automatisation de son installation (schéma de base
de données, création du compte admin) est directement scriptable via son
propre `setup.php` — voir `docker/dvwa-app/entrypoint.sh`.

## Ce que DVWA apporte au kill chain, précisément

Le choix n'est pas seulement "une appli vulnérable de plus" : la
vulnérabilité de command injection de DVWA est ce qui permet à
`attacks/payloads/dvwa_exploit_chain.sh` de faire tenir les étapes 2 et 3
du kill chain (exploitation web puis tentative de mouvement latéral) sur
un **seul et même exploit réel**, rejoué à l'identique dans les 3
topologies : la même requête HTTP obtient une exécution de code sur
dvwa-app, et cette exécution de code est réutilisée pour tenter, depuis
l'intérieur du conteneur compromis, une connexion directe vers app-db et
vers admin-bastion. Le résultat de ces deux tentatives (`REACHABLE` vs
`BLOCKED`) est ce que le firewall/la segmentation détermine — pas un
script de simulation séparé qui ferait semblant.

## Identifiants utilisés

DVWA est livré par ses mainteneurs avec un compte `admin` / `password` —
c'est un identifiant *applicatif* propre à DVWA, distinct des identifiants
*infrastructure* du labo (voir `SECURITY-NOTE.md` pour ceux-ci). Il n'est
ni généré ni choisi par ce projet ; il est utilisé tel quel parce que
c'est la manière dont DVWA lui-même s'installe, et parce que le rendre
plus fort n'aurait aucun sens : le but du kill chain est d'exploiter
l'application telle qu'elle est, pas de la durcir — voir "Limites
assumées" dans `docs/limitations.md`.
