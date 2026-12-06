# 227 — Lot 5 (phase 123) : jeu, `near` mwshc, niveau d'optimisation et compilateurs

_Chantier de `specs/122-near-4/`. Sous-agent mwshc du lot 5, worktree `phase123-5` (base 81bf7380). 20 fichiers,
25 `near` (dont les trois constructeurs jumeaux de `TObjPlayerBase`). 2026-12-06._

## Bilan

- **+1 fonction du jeu prouvée** : 8C09A294 `TObjCMProportion::render` (14 → **0**). Source inchangée : le
  fichier passe de `@flags -O4` à `@flags -O3` (P8.2600). Les 35 autres fonctions du fichier correspondent aux
  deux niveaux.
- **Une unité complète** : `TObjCMAssignMenu` (42/42) passe de `@unit-partial` à `@unit`
  (`tools/match_units.py --unit TObjCMAssignMenu`).
- **Aucun début de fonction nouveau** : 8C09A294 est dans `symbols/functions.csv`.
- **`near` restantes** : 24, aucune autre baisse gardée dans un fichier. Deux mesures nouvelles, non gardées :
  8C05F2A0 vaut 86 en `-O3` (102 en `-O4`, unité entière juste en `-O3`) ; 8C196CA4 vaut 681 avec le compilateur
  `r3` (1 058), mais la taille change (1 600 contre 1 612).
- **Pistes nouvelles** : les deux autres compilateurs (`mars`, `r3`) et les niveaux `-O3`, `-O2`, `-O1` mesurés sur
  les 25 `near`. Seul `-O3` rend (8C09A294). Balayage `-O3` des 20 fichiers du lot 4 (lecture seule, copies au
  brouillon, notes `near` changées en `@addr`) : aucune `near` ne passe, des `@addr` tombent dans 7 fichiers.
- **P8.2580 du lot 4** (remontée en tête des déclarations de bloc, demandée en cours de lot) : balayage scripté sur
  les 25 `near` (19 fonctions avec des déclarations à remonter, 1 186 essais) : aucune baisse.
- **Patterns** : P8.2600 (nouveau, prouvé) dans docs/45, avec sa ligne d'index.

## 1. Tableau

Écart en octets (`tools/mw_compare.py`, relogements masqués), mesuré sur une copie du fichier avec la seule `near`
en `@addr`. « Var. » : variantes écrites une à une. « Bal. » : variantes produites par script (compilateurs,
niveaux, ordres de déclarations), comptées à part. « Perm. » : minutes de `permute.py` (`--jobs 4 --iters 1000000
--max-minutes 10 --seed 123`). « Saine » : « déjà » si le fichier n'a pas d'astuce. Compilateurs : `r3ide` (celui
du fichier), `mars` et `r3`, en `-O4` et en `-O3` ; niveaux `-O3`, `-O2`, `-O1` avec `r3ide`.

| Adresse | Nom | Écart avant → après | Var. | Bal. | Perm. | Saine | `mars` / `r3` / `-O3` | Forme qui a marché, ou cause de l'impasse |
|---|---|---|---:|---:|---:|---|---|---|
| 8C09A294 | `TObjCMProportion::render` | 14 → **0** | 0 | 7 | 0 | déjà | 403 / 403 / **0** | **MATCH** : `@flags -O3` pour l'unité, source inchangée (P8.2600) |
| 8C215664 | `TWindowDD_WS_Func::render` | 4 → 4 | 0 | 118 | 10 | déjà | 435 / 435 / 4 | ordre (`mov #0` du compteur et littéral 0xFF000000) |
| 8C1D5E64 | `vt8C2823C4::draw` | 4 → 4 | 6 | 128 | 10 | déjà | 78 / 78 / 4 | registres (`buv` r13 contre r11) |
| 8C124EC4 | ctor `TObjEneBalClawBody` | 4 → 4 | 4 | 9 | 10 | non (P8.2540) | 44 / 44 / 20 | ordre (constantes chargées tôt) |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 6 → 6 | 0 | 49 | 10 | déjà | 6 / 6 / 6 | registres (`fr1`/`fr2`, P8.2424) |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 6 → 6 | 0 | 72 | 10 | non (structure gardée) | 33 / 33 / 6 | registres (`fr1`/`fr2`, P8.2424) |
| 8C0CC604 | `boss1_mound_mesh_build` | 6 → 6 | 0 | 282 | 10 | déjà | 42 / 42 / 6 | registres (`w`/`nv` r8/r11) |
| 8C02DF90 | `TProtocol::cmd_0E_handler` | 6 → 6 | 0 | 9 | 10 | déjà | 134 / 18 / 6 | registres (`found` r5 contre r6) |
| 8C0D46F4 | `TObjEneMe3Shinowa_load_assets` | 6 → 6 | 0 | 190 | 10 | déjà | 36 / 15 / 6 | délai (`mov r0,r13` avant `tst`, P8.1745) |
| 8C19804C | `TWindowSubCustomEquip::place_part_triplet` | 8 → 8 | 0 | 35 | 10 | déjà | 234 / 234 / 8 | registres (`c->color` r3 contre r0) |
| 8C120550 | ctor `TObjNpcBase` | 10 → 10 | 13 | 9 | 10 (`-O3`) | déjà | 10 / 10 / 10 | registres (zéro r4 contre r6) |
| 8C1188F0 | `LoadPvmFileTls` | 12 → 12 | 7 | 137 | 10 (`-O3`) | non (copie `i` gardée) | 167 / 74 / 12 | registres (le curseur prend r0) |
| 8C105264 | `load_rel_file` | 19 → 19 | 6 | 9 | 0 | déjà | 19 / 19 / 19 | registres (`h`/`size` r13/r14) |
| 8C01E920 (et 8C01EF50, 8C01F4F0) | ctors `TObjPlayerBase` | 28 → 28 | 0 | 13 | 0 | déjà | 122 / 122 / 1 027 | ordre (rangements de +0x5D8 à +0x5F8) |
| 8C0258B0 | `player_motion_root_step_velocity` | 32 → 32 | 22 | 57 | 0 | déjà | 32 / 32 / 32 | registres (destination du `fmul` : `v` au lieu de `f - t0`) |
| 8C09C04C | `chara_proportion_blend_vertices` | 35 → 35 | 0 | 147 | 0 | déjà | 541 / 541 / 35 | registres (`d` r12 contre r9) |
| 8C226054 | `TWindowMessageLog::scroll_to_current` | 39 → 39 | 7 | 33 | 0 | déjà | 55 / 55 / 39 | registres et ordre (lignes r6/r1) |
| 8C1B4E78 | `TBoss4Type1::add_radar_markers` | 46 → 46 | 0 | 33 | 0 | déjà | 93 / 93 / 46 | registres (copies de `pos`) |
| 8C05F2A0 | `TObjEneRe2Flower_EffSmoke::run_task` | 102 → 102 (86 en `-O3`) | 7 | 23 | 10 (`-O3`) | déjà | 147 / 147 / 86 | registres (source et destination de la copie échangées) ; `permute.py` : 85 avec copie forcée |
| 8C206E48 | `word_filter_apply` | 114 → 114 | 0 | 131 | 0 | déjà | 331 / 331 / 114 | registres (indices de la double boucle) |
| 8C026984 | `player_data_6x70_init` | 194 → 194 | 0 | 7 | 0 | déjà | 247 / 247 / 194 | délai (`bra ; nop`) |
| 8C121E6C | `fog_entry_animate` | 286 → 286 | 0 | 263 | 0 | déjà | 1 419 / 1 419 / 286 | registres flottants |
| 8C196CA4 | `TObjCMSprCharSelBG_draw_polygon_8C196CA4` | 1 058 → 1 058 | 0 | 155 | 0 | déjà | 1 318 / 681 (taille fausse) / 1 058 | autre (écriture par `@(r0,r15)`) |
| **Total** | 23 lignes (25 `near`) | **1 gagnée** | **72** | **1 516** | **120** | | | |

## 2. Ce qui a marché : `-O3` pour 8C09A294 (P8.2600)

- Les notes du fichier disaient : `permute.py` ne trouve 0 qu'avec `#pragma opt_common_subs off` (P8.326, forme
  écartée). Un pragma `opt_*` interdit qui donne 0 désigne un niveau d'optimisation, pas une forme de source.
- `@flags -O3` : 8C09A294 MATCH, source inchangée ; le fichier entier 36/36 (35 avant). `-O2` donne aussi 0 sur la
  fonction, mais le fichier tombe à 24/36 : `-O3` est le seul niveau qui garde l'unité (P3.7, P3.8).
- Lecture : en `-O4`, le plug-in R3 répète les optimisations ; la seconde mise en commun déplace le calcul de
  `points + 24` et le chargement de 330.0f. Rien dans la source n'y touche (plus de 100 variantes en phases 74 à 122).

## 3. Pistes essayées sans gain

- **Compilateurs** (`// @compiler mars` et `r3`, en `-O4` et `-O3`) : aucune `near` ne baisse, sauf 8C196CA4 (`r3` :
  681, taille fausse). 8C02DF90 (`r3` : 18), 8C0D46F4 (`r3` : 15) montent. Les autres montent nettement ou restent
  égales (8C10ECC4 : 6 partout ; 8C120550 : 10 partout).
- **Niveaux** : `-O3` égal pour 17 `near`, pire pour 8C124EC4 (20) et les trois constructeurs de `TObjPlayerBase`
  (929 à 1 027), meilleur pour 8C05F2A0 (86). `-O2` et `-O1` : bien pire partout (sauf 8C10ECC4, 6 en `-O2`).
  `-O4,p` et `-O4,s` : refusés par mwshc.
- **`-O3` pour l'unité entière** : vrai pour `vt8C2823C4`, `str_LoadPvmFileTls_s_load_er`, `TObjNpcBase`,
  `TObjEneRe2Flower_EffSmoke` ; faux pour `TProtocol` (88/90), `TNpcPlayer` (61/62), `TWindowDD` (80/83),
  `TObjEneBalClawClaw` (48/49), `TObjEneMe3Shinowa` (54/57), `TObjBoss1MokoHill_SoloM` (18/20),
  `TWindowSubCustomEquip` (16/18). `permute.py` a donc été lancé en `-O3` sur 8C05F2A0, 8C1188F0 et 8C120550.
- **Ordre des déclarations** (absent des mutations mwshc de `permute.py`) : permutations des déclarations de tête
  sur 8 fonctions (100 tirages au plus), et des noms de `long pos, i, k, j, n;` (8C206E48, 119 ordres) : jamais
  mieux que le fichier.
- **8C0258B0** : `frame` est en fr15 de bout en bout dans l'image, en fr3 ici jusqu'à la seconde interpolation.
  Cause lue : dans l'image, le `fmul` de l'interpolation garde `(f - t0)` comme destination ; ici `v`. Le résultat de
  la seconde interpolation se fond alors avec `frame` (fr15). 22 formes de `lerp4` et de `mkey_lerp_z` (produit en
  deux temps, `f` modifié, `v` dans l'aide, argument `f - t0`, retour direct) : 32 à 189.
- **8C120550** : zéro partagé (`phase = use_second_vm = 0`, locale `z`), `use_second_vm = 0` dans `else` ou en tête
  de `decode_entry_params`, ordres des trois écritures ; en `-O4` puis en `-O3` : 10 à 296.
- **8C105264** : `h = 0` puis `return (char *)h`, résultat dans une locale `r` (deux formes), `size` déclarée après
  `h`, `h->load()` : 19 à 86.
- **8C1188F0** : `short count`, `pvm_read16` rendant `long`, `unsigned long` ou à locale `long`, `n` et `i` échangés,
  `i = h.count = pvm_read16()` : 12 à 321. L'image range l'octet bas du compte dans r0 ; ici le curseur prend r0.
- **8C226054** : largeur lue d'abord (ordre de l'image), `*v++`, quotient en locale, pointeurs de ligne : 39 à 67.
- **8C05F2A0** (en `-O3`) : `*p = puffs[n]`, pointeur `q` sur la source, `--puff_count` dans l'indice, `age` après `p`,
  `n = puff_count` : 86 à 369.
- **8C1D5E64** (en `-O3`) : `uv` réutilisé pour le fond, compteur propre `j` : 4 et 7.

## 4. Points à trancher

1. **`@flags -O3` pour `TObjCMAssignMenu.cpp`** : changement de niveau pour toute l'unité, justifié par P3.7 et P3.8
   (35 fonctions inchangées, une gagnée). Le compilateur reste `r3ide`.
2. **8C05F2A0** : 86 en `-O3` contre 102 en `-O4`, unité juste aux deux niveaux. Non gardé : le niveau ne se change
   que si l'unité l'exige (P3.7). À trancher si une `near` peut porter un niveau qui la rapproche.
3. **8C196CA4** : 681 avec `// @compiler r3` (1 058 avec `r3ide`), mais 1 600 octets contre 1 612. Indice d'un
   autre compilateur pour cette fonction ? Les autres `@addr` du fichier n'ont pas été mesurés en `r3`.

## 5. Écarts aux consignes

- Aucun pragma, aucun `volatile`, aucune structure, aucune écriture morte ajoutée. Un seul changement d'option :
  `@flags -O3` dans `TObjCMAssignMenu.cpp`, justifié ci-dessus.
- Les essais se sont faits sur des copies au brouillon. Dans les fichiers : la preuve de 8C09A294 et une ligne
  « Phase 123 » par `near`.
- `permute.py` : 12 recherches de 10 minutes (120 minutes), deux au plus en parallèle. Trois en `-O3` sur une copie
  au brouillon (8C05F2A0, 8C1188F0, 8C120550 : unité juste en `-O3`). Une attente mal écrite (le motif `pgrep` se
  trouvait lui-même) a retardé les files d'environ 2 minutes.
- Balayages de script : 282 au plus par fonction (8C0CC604), sous le plafond de 300.
- Pas d'auto-contrôle à 20 éléments : aucun nom ni symbole produit ; les mesures du tableau viennent des journaux.

## 6. Contrôles

- `tools/run_proofs.sh` sur les 20 fichiers : 20 attendus, 0 échec, 948 fonctions justes (947 à la base).
- `tools/check_proofs_symbols.py` : 0 contradiction.
- `tools/match_units.py --unit TObjCMAssignMenu` : 42/42.
- Aucun processus laissé en arrière-plan.
