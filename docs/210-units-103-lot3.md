# 210 — Unités (phase 106), lot 3 : `near` du jeu

_Sous-agent mwshc du lot 3, worktree `phase106-3`. 54 fonctions en `near`, 23 086 octets.
Les constructeurs d'ennemis d'abord, puis la structure, puis les registres. 2026-12-04._

## Bilan

- **27 fonctions levées** sur 54 (9 992 octets d'après les tailles du brief).
- **27 `near` restantes**. Quatre ont un écart plus petit.
- **Patterns** : P8.2300 à P8.2316 (17).
- `tools/run_proofs.sh` (worktree) : 1 376 fichiers, 0 échec, 14 696 fonctions identiques, 30 contre-épreuves.
  `check_proofs_symbols.py -v` : 0 contradiction.

## Fonctions levées

L'écart est en octets, mesuré avant la phase.

| Adresse | Fichier | Écart avant | Forme |
|---|---|---:|---|
| 8C08747C | `small_font.cpp` | 131 | `r3ide` (P8.2306), ordre `u`, `v`, `g` (P8.2311) |
| 8C087508 | `small_font.cpp` | 147 | `r3ide` (P8.2306), ordre `u`, `v`, `g` (P8.2311) |
| 8C0876B0 | `small_font.cpp` | 126 | `r3ide` (P8.2306), aides inline à paramètre `long` (P8.2311) |
| 8C17464C | `TQuestThread.cpp` | 298 | chaîne réelle, tableau des chaînes précédentes (P8.2312) |
| 8C22C74C | `TQuestVmDownLoadServer.cpp` | 232 | accesseurs du modèle (P8.2182) |
| 8C22CD70 | `TQuestVmDownLoadServer.cpp` | 17 | méthode inline sur l'élément relu (P8.2300) |
| 8C22CE04 | `TQuestVmDownLoadServer.cpp` | 16 | méthode inline sur l'élément relu (P8.2300) |
| 8C0790B4 | `TObjEneDarkGunner.cpp` | 37 | lectures mortes (P8.2307) |
| 8C09AF10 | `visual_config_code.cpp` | 57 | `r3ide` (P8.2306), formule 5:5:5 (P8.2313) |
| 8C09AFD0 | `visual_config_code.cpp` | 268 | formule 5:5:5 (P8.2313), `switch` sur le mode |
| 8C1579C0 | `TWindowMenu.cpp` | 21 | indice en locale (P8.2304) |
| 8C251E78 | `TObjTombstone.cpp` | 230 | `unsigned long` comparé à -1 (P8.2315) |
| 8C252DE4 | `TObjTombstone.cpp` | 496 | déclaration avant le pragma suivant (P8.2301), `inline_depth(4)` |
| 8C0371E0 | `TObjEneShark.cpp` | 72 | copies chaînées (P8.2308), lectures mortes (P8.2307) |
| 8C057FDC | `TObjEneBm3FlyNest.cpp` | 24 | lectures mortes (P8.2307) |
| 8C08B4C4 | `TMovie.cpp` | 163 | calcul en plusieurs instructions (P8.2314) |
| 8C09AB58 | `TObjCMHexTile.cpp` | 39 | `a += expression flottante` (P8.2310) |
| 8C0E614C | `TObjEneDimedian.cpp` | 606 | copies chaînées (P8.2308), lectures mortes (P8.2307) |
| 8C1009F8 | `str_can_t_create_ADXT_BGM_d.cpp` | 101 | ordre des écritures de globales (P8.2316) |
| 8C13E4E4 | `TOMine.cpp` | 51 | copies chaînées (P8.2308) |
| 8C150810 | `TBoss3VoloptHiraisin.cpp` | 48 | lecture morte (P8.2307) |
| 8C165AA0 | `TBoss2Mine.cpp` | 27 | appels en arguments (P8.2309) |
| 8C18F270 | `unit_8C18EFA0.cpp` | 98 | reste gardé dans le paramètre (P8.2305), `r3ide` |
| 8C1AF994 | `TODoorVoShip.cpp` | 337 | accesseurs du modèle (P8.2182) |
| 8C2403FC | `TWindowShortListCtrl.cpp` | 20 | masque signé puis non signé (P8.2302) ; `#pragma opt_common_subs off` retiré |
| 8C259390 | `TWindowChallengeResult.cpp` | 34 | `r3ide`, deux lectures mortes (P8.2303), indice en locale (P8.2304) |
| 8C264804 | `TObjResultWin.cpp` | 193 | `info.rank` lu en non signé (P8.2302) |

## `near` restantes

| Adresse | Fichier | Avant | Après | Essais de la phase 106 |
|---|---|---:|---:|---|
| 8C1EB5B0 | `TObjWarpBoss_8C1E7C88.cpp` | 15 | 15 | 7 formes (place de la locale a, entree par indice, lectures mortes) |
| 8C1EC938 | `TObjWarpBoss_8C1E7C88.cpp` | 33 | 33 | 10 formes (parametre type, transtypage a chaque usage, n et lv en tete) |
| 8C1ED4DC | `TObjWarpBoss_8C1E7C88.cpp` | 32 | 32 | 13 formes (ordre des quatre ecritures, lectures mortes, zero nomme) |
| 8C1ED880 | `TObjWarpBoss_8C1E7C88.cpp` | 26 | 26 | 8 formes (parametre type, transtypage a chaque usage, type des drapeaux) |
| 8C173400 | `TQuestThread.cpp` | 15 | 15 | 16 formes et permute.py 3 minutes (2 076 essais) |
| 8C173B54 | `TQuestThread.cpp` | 28 | 28 | 11 formes et permute.py 3 minutes (3 216 essais) |
| 8C079460 | `TObjEneDarkGunner.cpp` | 6 | 6 | 18 formes (lectures mortes, ordre) |
| 8C10DB58 | `TNpcPlayer.cpp` | 10 | 10 | 9 lectures mortes et permute.py 3 minutes (2 330 essais) |
| 8C10ECC4 | `TNpcPlayer.cpp` | 8 | 8 | 24 formes |
| 8C157674 | `TWindowMenu.cpp` | 126 | 18 | 52 formes et `permute.py`. Gardé : indice en `long j`, lecture morte de `entries`. Reste l'ordre de deux lectures |
| 8C169FA0 | `TPlyItem.cpp` | 4 | 4 | 22 formes |
| 8C16B320 | `TPlyItem.cpp` | 31 | 31 | 11 formes |
| 8C06718C | `TBoss1Dragon.cpp` | 10 | 10 | 17 lectures mortes |
| 8C0A46F0 | `TCameraEditor.cpp` | 18 | 18 | 16 formes |
| 8C0B6120 | `TTecPlayerInfluence.cpp` | 15 | 15 | 17 formes (portee de b, n et i, lectures mortes) et permute.py 3 minutes (3 862 essais) |
| 8C0CC604 | `TObjBoss1MokoHill_SoloM.cpp` | 30 | 30 | pas d'essai (80 à 90 formes en phase 105) |
| 8C0D46F4 | `TObjEneMe3Shinowa.cpp` | 6 | 6 | 32 formes (ordre des parametres du constructeur, aide inline, classe derivee, lectures mortes) |
| 8C111378 | `str_npcplayerchar_dat.cpp` | 81 | 27 | 45 formes et `permute.py`. Gardé : `(TargetEntry *)l + i`, copie locale de `c`. Restent `r6`/`r13` |
| 8C121E6C | `TFogCtrl.cpp` | 290 | 290 | pas d'essai (50 formes en phase 105) |
| 8C185814 | `subcommand_handlers_8C1853C4.cpp` | 8 | 8 | 14 formes (methode de retrait 77, type de id, aide de comparaison) et permute.py 3 minutes (3 500 essais) |
| 8C196CA4 | `TObjCMSprCharSelBG.cpp` | 1 058 | 1 058 | 12 formes (aides inline de sprite a taille 1) |
| 8C19962C | `TWindowSubCustomSelect.cpp` | 9 | 9 | 21 formes (dont 17 lectures mortes) |
| 8C1C13E0 | `TObjCityAirCar_Car.cpp` | 6 | 6 | 5 formes et permute.py 3 minutes (3 552 essais) |
| 8C1D74F8 | `TWindowHelpItem.cpp` | 10 | 4 | 48 formes. Gardé : lecture morte de `l`. Reste un registre (`r12`) |
| 8C2159D0 | `TWindowDD_WS_ScrollBar.cpp` | 688 | 20 | 28 formes et `permute.py`. Gardé : `tw` puis `tw *= c->scale_x`. Restent `fr1` à `fr3` |
| 8C21F124 | `TObjPlayerEnding.cpp` | 6 | 6 | 27 formes et permute.py 3 minutes (3 661 essais) |
| 8C24BE90 | `TItemWpnThunderCane.cpp` | 12 | 12 | 28 formes et permute.py 3 minutes (3 789 essais) |

Presque toutes ces impasses sont deux ou trois registres permutés. Les lectures mortes et l'ordre des
locales n'y changent presque rien.

## Points à vérifier

- 8C04CA48 (lot 2) : même forme que 8C0371E0. Essayer P8.2307 et P8.2308.
- P8.2302 peut remplacer `#pragma opt_common_subs off` dans `TObjNpcBase.cpp` (8C120550) et
  `TWindowSubTechnique.cpp`. Non essayé : hors de ce lot.
- P8.2301 peut toucher d'autres `near` suivies d'un pragma d'inlining : 8C07E398, 8C226054 et 8C1188F0.
- 494 fichiers d'unités n'ont pas de ligne `@compiler`. Leurs `near` méritent un essai avec `r3ide` (P8.2306).
- 8C264804 lit un champ signé par une référence non signée. Le vrai type de `rank` reste inconnu.
- Les lectures mortes sont signalées par un commentaire. La source d'origine reste inconnue.
- 13 unités sans trou passent de `@unit-partial` à `@unit`.

## Écarts aux consignes

- 8C1009F8 et 8C157674 : 52 variantes chacune, au lieu d'une cinquantaine.
- 8C1C13E0 : `permute.py` lancé deux fois, le premier essai ayant planté au démarrage.
- 8C157674 : `permute.py` lancé avant les dernières formes, donc sur une forme moins proche.
- Suppression d'un ancien dossier de brouillon refusée par le contrôle de sécurité : rien n'a été supprimé.

## Auto-contrôle (graine 2026)

20 fonctions du brief tirées au hasard (`random.seed(2026)`, `random.sample`), chacune recompilée par
`mw_compare.py` (la `near` passée en `@addr` dans une copie). **19/20 conformes** à la première lecture :
l'écart de 8C121E6C était noté 282 octets, il est de 290. Corrigé. 10 sont identiques : 8C1579C0, 8C0876B0,
8C13E4E4, 8C150810, 8C1009F8, 8C057FDC, 8C08B4C4, 8C09AF10, 8C087508, 8C264804. 10 sont encore des `near` :
8C173400, 8C0CC604, 8C24BE90, 8C185814, 8C079460, 8C111378, 8C19962C, 8C0B6120, 8C121E6C, 8C1EB5B0.
