# 10 — Le projet de décompilation PAL existant

_Consulté le 2026-10-16 (pages GitHub et fichiers bruts, rien n'a été cloné ni exécuté)._

Dépôt : [finalbillybong/pso_ver2_dc_decomp](https://github.com/finalbillybong/pso_ver2_dc_decomp)

## Fiche

| | |
|---|---|
| Création / dernier push | 2026-10-07 / 2026-10-16 (209 commits en 9 jours) |
| Cible | PSO Ver.2 **Europe**, MK-5119350, V1.000, date d'en-tête 20020110 |
| Objectif | Décompilation **matching** : reconstruire l'exécutable décodé à l'octet près |
| Image | exécutable décodé de 4 162 912 octets, sha256 `11e3ad63…6b73b0` |
| Obtention de l'image | **Décodée depuis le disque**, pas depuis un dump RAM : `pso.py extract` puis `pso.py decode`, avec l'ISO de la piste de données et la piste 3 brute. Le décodeur s'appuie sur newserv et phosg |
| Compilateur | CodeWarrior for Dreamcast 2.4, Engineering Build du 21 mars 2000. Flags : `-proc SH4 -endian little -mw_fp hardware -Cpp_exceptions off -O2`, plus `-lang c++` par module. Installé par `tools/setup_compilers.py` depuis des téléchargements épinglés par hash |
| Linker | GNU SH binutils 2.44 par défaut ; `mwldshx.exe` 2.4 en option, par module |
| Progression | 7 475 fonctions identiques dans 7 391 modules, soit 633 088 octets sur 4 162 912 (**15,2 %** de l'image). Build hybride : le reste vient de l'image de référence. Aucune donnée statique reconstruite |
| Noms | identifiants mécaniques (`operation_45f04`), « noms et structures inférés » |
| Méthode | assistée par IA ; une fonction n'est admise que si son octet est identique (literal pools et padding compris) ; recettes CodeWarrior dans `docs/MATCHING_COOKBOOK.md` |
| Licence | **aucune** (`NOTICE.md` : « No repository-wide license has been selected yet »). Le code n'est donc pas réutilisable en l'état |

## Comparaison avec ce dépôt

| | pso_ver2_dc_decomp (PAL) | pso-v2-decomp (ce dépôt, USA) |
|---|---|---|
| But | binaire identique (matching) | compréhension : noms, hiérarchie, types (non-matching) |
| Version | PAL, janvier 2002 | USA `2OEF` (2001) |
| Source de l'image | décodage du disque, image vierge | dump RAM (`pso-ram.bin`), contient un état d'exécution |
| Mesure | octets reconstruits (15,2 %) | fonctions nommées (42,6 %) et sémantiques (4 496) |
| Noms | mécaniques | classes réelles (858 vtables), méthodes pso-gc, journal SEGA, handlers newserv |
| Types | non décrits | 224 structures vérifiées contre newserv, 592 signatures |

Les deux projets sont **complémentaires**. Le leur produit du C qui recompile, mais avec des
noms mécaniques. Le nôtre produit des noms et des types fiables, mais aucun C recompilable.

## Ce que cela nous apprend

1. **Confirmation indépendante du compilateur.** Leur matching avec `mwshc` 2.4 confirme la
   conclusion de [07-compiler](07-compiler.md), qui reste `probable` chez nous tant qu'on ne
   l'a pas reproduit.
2. **On peut obtenir une image depuis le disque.** Leur décodeur passe par newserv (commande
   `decrypt-dcv2-executable`, que nous avons localement). Notre premier essai, sur une copie de
   `2_DP.BIN` de l'EP avec `--simple`, a échoué : clé détectée `00000000`, sortie identique à
   l'entrée. Le fichier à décoder est probablement ailleurs (piste 3 brute, `DP_ADDRESS.JPN`,
   tables `KATSUO.SEA`/`IWASHI.SEA`). Piste à reprendre : elle remplacerait la baserom issue
   d'un dump par une image vierge.
   **Résolu en phase 3** : `2_DP.BIN` est Dream Passport 2, et le jeu est `DP_ADDRESS.JPN`.
   Voir [15-disc-image](15-disc-image.md).
3. **Adresses PAL ≠ USA.** Leur image (4 162 912 octets) diffère de la nôtre : on ne peut pas
   transposer leurs adresses sans recalage.

## Options pour `mwshc` (décision de l'utilisateur)

| Option | Ce que ça apporte | Coût / risque |
|---|---|---|
| A. Ne pas récupérer `mwshc`, rester non-matching | Rien ne change : on continue nommage et typage | Le compilateur reste `probable` |
| B. Récupérer `mwshc` (outils en ligne de commande) pour **vérifier** seulement | Compiler quelques fonctions USA et confirmer la toolchain (passage à `certain`) ; tester des hypothèses de types en recompilant | Logiciel propriétaire du Katana SDK (accord Sega, redistribution interdite) : à garder hors du dépôt |
| C. Récupérer `mwshc` et lancer un matching USA | Une décompilation recompilable de la version USA | Duplique l'effort du projet PAL ; gros chantier |
| D. Coopérer avec le projet PAL | Mutualiser : nos noms et types contre leur C matché | Leur dépôt n'a pas de licence : il faudrait d'abord en discuter avec l'auteur |
