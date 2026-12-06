# 226 — Lot 3 (phase 122) : jeu, `near` depuis la forme saine

_Chantier de `specs/121-near-3/`. Sous-agent mwshc du lot 3, worktree `phase122-3`. 21 fichiers, 27 `near`
(25 comptées une à une, plus les deux constructeurs jumeaux 8C01EF50 et 8C01F4F0). 2026-12-06._

## Bilan

- **Aucune fonction gagnée.** Les 27 `near` restent `near`. Aucune `@addr` ajoutée ni perdue. Une
  baisse gardée : 8C121E6C 290 → 286 (pointeur local `float *t = s->tables;` dans la seconde boucle,
  même sens ; tiré d'un résultat de `permute.py` réduit).
- **Méthode de la forme saine** : appliquée là où le fichier porte une astuce de registres (8C124EC4,
  8C0475C4, 8C1001B8). Elle n'a rien fait passer. Les autres fonctions n'avaient pas d'astuce : leur forme
  du fichier est déjà la forme saine.
- **`permute.py`** : 10 minutes sur chacune des 25 fonctions (`--jobs 4 --iters 1000000 --max-minutes 10
  --seed 122`), deux files en parallèle, 250 minutes en tout. Neuf résultats plus bas que le fichier, tous
  relus : sept changent le sens (cast qui tronque, boucle qui n'avance plus, `from++` perdu, décrément
  sur une copie, comparaison changée), un change la taille (8C026984), un tient à une copie forcée qui
  inverse l'ordre des copies de l'image (8C05F2A0, 69). Seul 8C121E6C garde, après réduction, un
  changement sain (286).
- **Notes `near` remesurées** : 8C0475C4 marquait 26 octets (note de la phase 103) ; la forme du fichier en
  fait 4. 8C026984 fait 194 (198 noté). Les autres notes sont justes.
- **Suite** : `tools/run_proofs.sh` sur les 21 fichiers : voir § 4.
- **Patterns** : P8.2540 (nouveau, observé) dans docs/45.

## 1. Tableau

Écart en octets (`tools/mw_compare.py`, relogements masqués). « Var. » : variantes écrites une à une.
« Bal. » : variantes de script (aucun balayage ce lot). « Perm. » : minutes de `permute.py`. « Saine » :
forme saine utilisée comme départ de `permute.py` (oui si une astuce a été retirée ; « déjà » si le fichier
n'en avait pas).

| Adresse | Nom | Écart avant → après | Var. | Bal. | Perm. | Saine | Meilleur de `permute.py` | Cause de l'impasse |
|---|---|---|---:|---:|---:|---|---|---|
| 8C19547C | `sub6x60_handler` | 3 → 3 | 7 | 0 | 10 | déjà | 3 | registres (étage lu par la copie de `cmd`) |
| 8C215664 | `TWindowDD_WS_Func::render` | 4 → 4 | 0 | 0 | 10 | déjà | 4 | ordre (`mov #0` du compteur et littéral 0xFF000000) |
| 8C124EC4 | constructeur `TObjEneBalClawBody` | 4 → 4 | 8 | 0 | 10 | oui (280) | 109 (forme saine) | ordre (constantes chargées tôt ; P8.2540) |
| 8C1D5E64 | `vt8C2823C4::draw` | 4 → 4 | 6 | 0 | 10 | déjà | 4 | registres (`buv` r13 contre r11) |
| 8C0475C4 | `reset_all_status` | 4 → 4 | 8 | 0 | 10 | oui (26 ; 47) | 26 (forme saine) | ordre (`mov.l 0x2EC` / `mov r4,r1`) |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 → 5 | 0 | 0 | 10 | déjà | 5 | registres (r0/r1) |
| 8C02DF90 | `TProtocol::cmd_0E_handler` | 6 → 6 | 3 | 0 | 10 | déjà | 6 | registres (r5/r6) |
| 8C0D46F4 | `TObjEneMe3Shinowa_load_assets` | 6 → 6 | 0 | 0 | 10 | déjà | 6 | délai (`mov r0,r13` avant `tst`, P8.1745) |
| 8C19804C | `place_part_triplet` | 8 → 8 | 12 | 0 | 10 | déjà | 8 | registres (r0/r3 des deux couleurs) |
| 8C120550 | constructeur `TObjNpcBase` | 10 → 10 | 3 | 0 | 10 | déjà | 10 | registres (zéro en r4 contre r6) |
| 8C043774 | constructeur `TObjAction` | 14 → 14 | 0 | 0 | 10 | déjà | 14 | ordre (arguments de `__construct_array`) |
| 8C09A294 | `TObjCMProportion::render` | 14 → 14 | 0 | 0 | 10 | déjà | 14 | constante partagée (passe seulement avec `opt_common_subs off`) |
| 8C105264 | `load_rel_file` | 19 → 19 | 7 | 0 | 10 | déjà | 6 (sens changé) | registres (r13/r14) |
| 8C01E920 | constructeur `TObjPlayerBase` (et 8C01EF50, 8C01F4F0) | 28 → 28 | 0 | 0 | 10 | déjà | 28 | ordre (rangements de +0x5D8 à +0x5F8) |
| 8C0258B0 | `player_motion_root_step_velocity` | 32 → 32 | 0 | 0 | 10 | déjà | 32 | registres (`frame` en fr3 contre fr15) |
| 8C1001B8 | `slime_anim_set` | 35 → 35 | 1 | 0 | 10 | oui, refusée (taille) | 35 | ordre (P8.2540) |
| 8C129310 | constructeur `TContainerAncient01` | 41 → 41 | 7 | 0 | 10 | déjà | 41 | ordre (rayon lu avant la copie de `pos`) |
| 8C04B924 | `font_cache_render_glyph` | 41 → 41 | 0 | 0 | 10 | déjà | 40 (sens changé) | registres |
| 8C05F2A0 | `TObjEneRe2Flower_EffSmoke::run_task` | 102 → 102 | 6 | 0 | 10 | déjà | 69 (copie forcée, ordre contraire à l'image) | registres |
| 8C206E48 | `word_filter_apply` | 114 → 114 | 0 | 0 | 10 | déjà | 109 (sens changé) | registres |
| 8C1C47C4 | `TObjRaderCol::run_task` | 114 → 114 | 4 | 0 | 10 | déjà | 45 (sens changé) | autre (`bra` mort de l'image) |
| 8C026984 | `player_data_6x70_init` | 194 → 194 | 5 | 7 | 10 | déjà | 72 (taille 384 contre 380) | délai (`bra ; nop`) |
| 8C121E6C | `fog_entry_animate` | 290 → **286** | 1 | 67 | 10 | déjà | 141 (sens changé) | registres ; gain gardé : `float *t = s->tables;` |
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | 332 → 332 | 5 | 0 | 10 | déjà | 76 (boucle infinie) | autre (tests morts `mov #0,r0 ; tst r0,r0`) |
| 8C196CA4 | `TObjCMSprCharSelBG_draw_polygon_8C196CA4` | 1 058 → 1 058 | 0 | 19 | 10 | déjà | 394 (casts qui tronquent) ; nettoyé : 1 119 | autre (écriture par `@(r0,r15)`) |
| **Total** | 25 lignes (27 `near`) | 1 gain partiel | **91** | **93** | **250** | 3 essayées | | |

## 2. Forme saine : ce qu'elle donne ici

- **8C124EC4** (constructeur `TObjEneBalClawBody`) : trois lectures mortes dans le fichier. Sans elles :
  280 octets, même taille (632). Seule `(void)hp` compte : sans elle 259, sans les deux autres 27. L'écart
  restant est l'ordre des chargements de constantes (0x330, 0x332, 0x35a) par rapport aux rangements de
  `hp`, `tp` et `prev_hp` : l'image les charge juste avant chaque usage. `permute.py` depuis la forme
  saine : 280 → 109 (temporaire de `max_tp`, compteur `unsigned char`), loin des 4 de la forme gardée.
- **8C0475C4** (`reset_all_status`) : le fichier recopie à plat les deux aides (P8.2341), avec le pointeur
  `pm` de `undo_def_status` et une lecture morte `(void)cur_dfp` : 4 octets. Formes saines : les deux
  aides appelées telles quelles, 47 ; à plat sans la lecture morte, 47 ; à plat sans `pm` ni lecture morte,
  26. `permute.py` depuis la forme à 26 : 26 (5 665 essais). L'image calcule `&status[3].mult` tôt (r6),
  comme `pm` : le pointeur est dans la source, la lecture morte n'oriente que l'ordre.
- **8C1001B8** (`slime_anim_set`) : sans la lecture morte `(void)a->obj`, la taille change (484 contre 488)
  et l'écart monte à 378. La lecture morte n'est pas qu'une affaire de registres : la méthode ne
  s'applique pas. `permute.py` relancé depuis la forme du fichier (35).
- **Leçon** (P8.2540) : quand la forme saine change la taille, ou quand une seule lecture morte porte tout
  l'écart, la forme saine n'est pas « registres seulement » ; `permute.py` n'y retrouve pas la forme
  gardée.

## 3. Autres essais notables

- **8C168D64** : aide en ligne qui appelle la méthode virtuelle puis rend 0 (`if (photon_hit(p, b, info))`) :
  le test est replié (844, 1 108 octets). Drapeau local remis à 0 en fin de tour de boucle : le test reste,
  mais le drapeau vit dans un registre (623, 1 268 octets).
- **8C1C47C4** : `goto` vers un `break`, `break` doublé, `return` dans les deux branches : 180 octets de
  code (le `bra` mort disparaît encore).
- **8C19804C** : ordre et casts des opérandes du produit des couleurs (11 formes) : 8 au mieux ; opérandes
  commutés : 12.
- **8C1D5E64** : `uv` réutilisé pour la seconde boucle, ordres de déclaration, `buv` en bloc : 4 ; compteur
  propre `j` : 7.
- **8C19547C** : vue `Cmd6x60V3` pour l'étage et la zone, pointeur sur la zone, copie locale de `cmd` : 3 ou
  10.
- **8C105264** : `h = 0` en tête, `size` affecté dans le test, `h` déclaré au `new`, `0 < size` : 19.
- **8C120550** : `use_second_vm = 0` déplacé dans l'aide `decode_entry_params` (même sens) : 12 ; zéro
  recopié de `phase` : 289.
- **8C129310** : rayon lu par `->radius` : 41 ; autres écritures du rayon : 51 ou 52 ; copie champ par champ :
  173.

## 4. Contrôles

- `tools/run_proofs.sh` sur les 21 fichiers du lot : 21 attendus, 0 échec, 933 fonctions justes (933 à la
  base 5910b983, mêmes fichiers).
- `tools/check_proofs_symbols.py` : 0 contradiction.
- Aucun début de fonction nouveau. Aucune unité ne change d'état (`@unit-partial` partout).
- Appels d'outils : ~200 ; durée : ~2 h 40 (13 h 10 à 15 h 50), dont 250 minutes de `permute.py` sur deux
  files parallèles.

## 5. Points à trancher

- **8C05F2A0** : `long k = i;` puis `ages` avant `dirs`, `i--`, `dirs[k] = …` donne 69 au lieu de 102, même
  sens. Non gardé : copie forcée, et l'image copie `dirs` avant `ages`. À trancher si une copie forcée de
  ce genre est admise dans une `near` (pas dans une `@addr`).
- **8C0475C4** : la forme gardée (4 octets) a une lecture morte `(void)cur_dfp` signalée. Elle reste admise ;
  la forme saine est à 26.

## 6. Écarts aux consignes

- Aucun pragma, aucun `volatile`, aucune option changée, aucune structure locale ajoutée.
- Les essais `permute.py` se sont faits sur des copies au brouillon. Dans les fichiers : une ligne
  « Phase 122 » par `near`, l'en-tête de 8C0475C4 remesuré (4 octets), et la forme à 286 de 8C121E6C.
- Balayages de script (réductions par morceaux) : 93 en tout, sous le plafond de 300 par fonction.
- Variantes écrites : 12 au plus par fonction (plafond 100).
- Pas d'auto-contrôle à 20 éléments tirés au hasard : aucun nom ni symbole produit ; les 25 lignes du
  tableau ont été relues contre les journaux de `permute.py` et les mesures.
