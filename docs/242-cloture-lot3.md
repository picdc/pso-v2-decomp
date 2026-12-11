# 242 - Clôture, lot 3 : reconstruction depuis un clone neuf

## Résultat
La décompilation se reconstruit à l'identique depuis un clone neuf. Aucun écart de contenu.

## Conditions
- Clone local de master, commit `b132827da229119d801e83613b71a4ac54f72e60`.
- Clone : `scratch/p139/lot3/clone`. Le dépôt principal n'a pas été modifié.
- `tools/external` : lien symbolique vers celui du dépôt principal (lecture seule).
- Hôte `cw_plugin_host` : `make -C tools/cw_plugin_host` seul échoue (`windows.h` absent,
  pas de `i686-w64-mingw32-clang` dans le PATH). Avec `CC=` vers le llvm-mingw de
  `tools/external`, il se construit (cwhost.exe, PluginLib3.dll). Pas de lien de repli.
- Disque EP non nécessaire : `make_baserom.py` lit les dumps versionnés. Aucun écart.

## Étapes
| Étape | Résultat | Durée |
|---|---|---|
| make_baserom.py | sha1 `3a01797301cbcefdb5b7d4c03ed677c96fbacecb` (attendu) | < 1 s |
| run_proofs.sh | 1 427 fichiers, 1 427 attendus, 0 échec, 0 erreur ; 15 231 fonctions recompilées, 4 854 de la bibliothèque, 31 contre-preuves | 2 min |
| rebuild.sh (sous systemd-inhibit) | rc 0 ; ExportDecomp : 20 087 décompilées, 0 échec, 54 fichiers ; gen_sources, check_proofs_symbols, check_bodies, sdk_equiv : OK | 21 min |

Logs : `proofs.log`, `rebuild.log`, `make-host.log`, `make-host2.log`.

## Comparaison au commit cloné
- `git status --short` : seul `symbols/coverage-history.csv` est modifié (+ `tools/external`, non suivi).
- `git diff --stat` : 1 fichier, 137 ajouts, 136 retraits. C'est l'historique de couverture : `coverage.py rebuild` ajoute une ligne
  `2026-12-11,rebuild,20087,20062,...` et réécrit les anciennes lignes avec des virgules de
  remplissage en plus (exclu de la comparaison, comme demandé).
- md5 des fichiers de `symbols/` (hors coverage-history.csv) : identiques au commit
  (git ne voit aucune autre modification).
- `build/decomp` (54 fichiers) : md5 global `ba8739d3…` identique au dépôt principal.
- `build/src` (1 300 fichiers) : md5 global `5e3e5442…` identique au dépôt principal.
- `build/decomp` et `build/src` sont versionnés : `git status` propre vaut donc preuve.

## Écarts
1. Hôte `cw_plugin_host` : le `make` nu échoue sans compilateur mingw dans le PATH.
   Correction proposée : dans CLAUDE.md, écrire la commande complète avec
   `CC=$PWD/tools/external/llvm-mingw/llvm-mingw-20260922-msvcrt-ubuntu-22.04-x86_64/bin/i686-w64-mingw32-clang`
   (ou donner ce `CC` en valeur par défaut du Makefile quand il existe).
2. `coverage-history.csv` change à chaque rebuild : un rebuild « propre » laisse toujours
   un diff. Correction proposée : le signaler dans CLAUDE.md, ou ne pas réécrire les anciennes
   lignes (virgules de remplissage), ou ne rien ajouter si les chiffres sont inchangés.
3. Le md5 de `symbols/` du dépôt principal diffère de celui du clone. Cause : le dépôt
   principal contient des modifications non versionnées d'une autre tâche en cours. Le clone
   est identique à son commit. Ce n'est pas un défaut de reconstruction.

Aucune dépendance cachée au dépôt principal, aucun chemin absolu, aucun outil absent
(hors point 1) n'a été trouvé. Le clone reste en place.
