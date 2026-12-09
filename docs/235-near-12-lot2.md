# 235 — Lot 2 (phase 131) : `near` du jeu déjà revues en phase 130, par d'autres angles

_Chantier de `specs/130-near-12/`, US2. Worktree `phase131-2`. 19 fichiers, 27 `near`. 2026-12-09._

## Bilan

- **Aucune fonction gagnée, aucun écart baissé.** Les 27 écarts restent ceux de la phase 130. Chaque bloc `near`
  porte une ligne « Phase 131 ».
- **Angle 1, `PcWarp` (trois constructeurs de `TObjPlayerBase`)** : environ 60 formes et quatre recherches `permute.py` sur le
  corps seul de `PcWarp`. Lecture nouvelle (P8.2980, correction de P8.2920) :
  - la première moitié du bloc (`z`, `y`, `x`, `angle_y`) ne dépend pas de `delay` : sans `delay = 0`, elle reste
    identique ;
  - avec `PcWarp : PcInvincible { PcZero3 from; … }` (structure en +0x5C8), la première moitié est juste mais la
    seconde reste fausse, alors que `delay` n'est plus à un décalage nul : P8.2920 (« premier champ ») n'explique
    pas tout ;
  - la seconde moitié n'est juste que si l'appel de `PcZero3` porte sur le `this` même de la structure en ligne
    (`from` en tête). Cette condition fausse la première moitié.
  - Aucune disposition ne donne les deux. Les formes à deux niveaux, à membre `PcWarpT` ou à classe de base
    intermédiaire dérangent aussi d'autres rangements (98, 1 184).
- **Angle 2, fonctions sœurs** : une sœur prouvée relue pour 6 fonctions ; aucun idiome repris ne baisse l'écart
  (tableau). Lectures nouvelles : 8C129310 (P8.2981, la copie n'est pas entrelacée dans l'image, contrairement aux
  constructeurs sœurs de `TObjContainer*`) ; 8C1B4E78 (P8.2982, une aide par marqueur garde les registres) ;
  8C05F2A0 (avec les accesseurs, l'ordre des littéraux 0xB28/0x8D0 devient celui de l'image ; reste une
  permutation des registres conservés).
- **Angle 3, compilateur** : les 27 `near` mesurées sous mars, r3 et r3ide (ligne `@compiler` ajoutée en tête d'une
  copie). r3ide est le meilleur ou à égalité partout, et c'est le compilateur de tous les fichiers. Niveaux
  `-O3` et `-O2` sur tout le fichier : jamais mieux. Aucun changement de compilateur ni de `@flags`.
- **Patterns** : P8.2980, P8.2981, P8.2982 (observés) ; P8.2920 corrigé (puce « Correction (phase 131) »).
- **Preuves** : `tools/run_proofs.sh` sur les 19 fichiers : 19 attendus, 0 échec, 731 fonctions identiques.

## Méthode

- Scripts dans `../scratch/p131/lot2/` : `meas.py`, `sweep.py`, `mk.py`, `real.py`,
  `addline.py`, `queue.sh` (repris de la phase 130, chemins changés) ; `comp.py` (mesure des `near` d'un fichier
  sous mars, r3 et r3ide, et compte des fonctions identiques) ; `flg.py` (même chose avec `-O3`, `-O2`) ; variantes
  `v_*.py`.
- `permute.py` : un passage de 8 min depuis le fichier pour chacune des 23 `near` hors constructeurs (graines 4200 à
  4222, sans `--types`, `--jobs 3`, quatre files) ; 10 min depuis la forme à accesseurs de 8C05F2A0 (graine 4301) ;
  sur le corps de `PcWarp` sorti de la classe (`inline PcWarp::PcWarp() { … }`, `--def 'inline PcWarp::PcWarp()'`) :
  deux passages qui épuisent leurs mutations (53 essais), puis deux de 10 min sur un corps à sept instructions.

## Tableau

| Adresse | Fonction | Avant | Après | Formes | Sœur prouvée / idiome essayé | `permute.py` (graine) | Cause restante |
|---|---|---:|---:|---:|---|---|---|
| 8C01E920 | ctor `TObjPlayerBase` (id, type, data) | 28 | 28 | ~60 (communes) | — ; dispositions de `PcWarp` | corps de `PcWarp` : 53 essais, puis 10 min | P8.2980 |
| 8C01EF50 | ctor `TObjPlayerBase` (6x70) | 28 | 28 | (idem) | — | — | idem |
| 8C01F4F0 | ctor `TObjPlayerBase` (VisualConfig) | 28 | 28 | (idem) | — | — | idem |
| 8C0258B0 | `player_motion_root_step_velocity` | 32 | 32 | 0 | aucune trouvée | 8 min (4200) : 32 | voir docs/185 (impasse) |
| 8C026984 | `player_data_6x70_init` | 198 | 198 | 8 | — ; `short i`, `char i` : 134 mais deux `exts.w` en trop (rejeté, P8.2922) | 8 min (4201) : 134 par `unsigned short i` (rejeté) | délai du `bra` (P8.2086) |
| 8C196CA4 | `TObjCMSprCharSelBG_draw_polygon` | 505 | 505 | 0 | — | 8 min (4202) : 505 | 69 instructions écartées (taille juste) |
| 8C206E48 | `word_filter_apply` | 114 | 114 | 0 | — | 8 min (4203) : 114 | registres des indices de la double boucle |
| 8C0DF510 | `TWindowFukidasi::draw_tail` | 19 | 19 | 0 | — | 8 min (4204) : 19 | ordonnancement du premier sommet |
| 8C0E0E2C | `try_place_opposite_side` | 35 | 35 | 0 | — | 8 min (4205) : 35 | bloc des deux divisions |
| 8C1C47C4 | `TObjRaderCol::run_task` | 18 | 18 | 0 | aucune (P7.34, P7.39, P7.42, P7.45 relus : déjà essayés) | 8 min (4206) : 18 | test en tête et deux `bra` vers la fin dans l'image |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 | 5 | 0 | — | 8 min (4207) : 5 | r0/r1 de `first` et `more` permutés |
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | 44 | 44 | 0 | — | 8 min (4208) : 44 | drapeau mort (P8.2860) |
| 8C121E6C | `fog_entry_animate` | 58 | 58 | 0 | — | 8 min (4209) : 58 | `n`/`hi` permutés |
| 8C162400 | `TODoorMachine01::render` | 52 | 52 | 6 | `TODoorMachine02::render` (`unsigned long lit`) : 52 ; `int` 52 ; ordres du 3e et du 4e panneau : 52 à 259 | 8 min (4210) : 52 | délais des `jsr` des panneaux 3 et 4 |
| 8C21BE48 | ctor `TObjDFHorming` | 51 | 51 | 8 | `TBoss4Uro`, `TBoss4Type2`, `TObjEneSaver` (`Vec3f *e = &x; *e = *p; y = *p; *e = *p; z = *p;`) : 392 à 539 | 8 min (4211) : 51 | registres des quatre copies |
| 8C05F2A0 | `TObjEneRe2Flower_EffSmoke::run_task` | 64 | 64 | 10 | — ; `copy_puff` : 399 ; tableaux directs : 308 ; accesseurs : 95 ; place de `p` (5) : 95 à 405 | 8 min (4212) : 64 ; depuis 95 (4301) : 95 | registres conservés permutés |
| 8C1B4E78 | `TBoss4Type1::add_radar_markers` | 46 | 46 | 9 | — ; aide par marqueur : 61 ; `long m = -r` : 58 ; `-(r * c)`, `-=` : 378 | 8 min (4213) : 46 | P8.2982 |
| 8C226054 | `TWindowMessageLog::scroll_to_current` | 43 | 43 | 6 | — ; `rect_width` lu d'abord, `v[1]` calculé d'abord, somme en deux temps : 43 à 71 | 8 min (4214) : 43 | ordre des lectures flottantes |
| 8C129310 | ctor `TContainerAncient01` | 41 | 41 | 27 | `TObjContainer*`, `TOContainerAncientItem` (`effect_pos.y += spheres[0].y`) : 41 à 166 | 8 min (4215) : 41 | P8.2981 |
| 8C0AF604 | `player_collect_technique_targets` | 39 | 39 | 0 | `technique_create_effect` (8C0AECD4, `if (p) { TechState *techs = p->get_techs();`) : relue, non essayée | 8 min (4216) : 39 | `techs` en r11 (image r14), `p` en r12 (image r11) |
| 8C09C04C | `chara_proportion_blend_vertices` | 35 | 35 | 0 | `tails_tail_wave_vertices` (8C26B124, même parcours de sommets) : forme différente (boucle vide dans l'image), non essayée | 8 min (4217) : 35 | registres des quatre curseurs |
| 8C1001B8 | `slime_anim_set` | 35 | 35 | 0 | `init_enemy_params` (accesseurs, P8.168) : déjà essayés en phase 107 | 8 min (4218) : 35 | ordre des lectures de la table |
| 8C105264 | `load_rel_file` | 19 | 19 | 5 | — ; `h` dans le `if`, déclarations, `h = 0`, test dans la condition, `0 < size` : 19 | 8 min (4219) : 19 | `h` et `size` permutés (r13/r14) |
| 8C173400 | `quest_script_create` | 15 | 15 | 6 | — ; `n`, `s`, `d` en locales : 15 ; ordre des paramètres : 34 | mutations épuisées (4220) : 15 | `data`/`size` permutés par cas |
| 8C043774 | ctor `TObjAction` | 14 | 14 | 0 | aucune trouvée | 8 min (4221) : 14 | littéral 0x2C0 de `__construct_array` chargé en tête |
| 8C0475C4 | `TObjAction::reset_all_status` | 4 | 4 | 0 | — | 8 min (4222) : 4 | `mov.l 0x2EC` et `mov r4,r1` inversés (P8.1121) |

## Par fonction

### Constructeurs de `TObjPlayerBase` (28 chacun) : angle 1

- **Écart relu** : le diff de la disposition du fichier commence à +0x188 (`delay`) ; celui de `from` en tête à
  +0x167 (`this` de `z` en r3 au lieu de r1). L'image a la première moitié du fichier et la seconde de `from` en tête.
- **Formes** (environ 60, `v_w1.py` à `v_w10.py`, `mid*.cpp`) :
  - corps de `PcWarp` avec `from` en tête : ordres de `z`, `y`, `x`, place de `angle_y`, locales `float f` et
    `long l`, chaînes, tableaux, `0`/`0.0`, types `int`, `unsigned long`, `long v[2]` : 34 à 61 ; `this` ou `delay`
    par pointeur : 500 à 1 100 ;
  - dispositions : membre `PcWarpT` pour `angle_y`, `x`, `y`, `z` (98 à 126), liste d'initialisation et structures
    séparées (jusqu'à 126), `PcWarp : PcInvincible` et membre `PcInvincible` (94/82/82), structure en +0x5DC avec
    `delay` par `(&angle_y)[-1]` (51) ou `((long *)this)[-1]` (368), deux niveaux avec `w.delay = 0` dans le corps
    extérieur (98), classe de base intermédiaire `PcPlayerMid` qui porte tous les membres jusqu'à `warp_z` (1 184 :
    son `this` prend un second créneau de pile) ;
  - diagnostics (non admissibles) : `delay` retiré (première moitié identique), écriture de `delay` par `&from`
    (485) ou par un pointeur local (508) ; `#pragma inline_depth` 2 à 32 sans effet (1 : plus de 1 180) ;
  - constructeur à argument `warp(0)` (3) : 28.
- **`permute.py`** sur le corps seul : mutations épuisées en 53 essais (34 depuis `from` en tête, 28 depuis le
  fichier). Corps à sept instructions (`float f`, `long l`, rangements séparés) : 10 min chacun (625 et 628 essais) : rien sous le départ (36 et 44).

### 8C026984 (198)

- `permute.py` (graine 4201) trouve 134 avec `unsigned short i`. `short i` donne aussi 134, `char` aussi. Le diff montre `exts.w r4,r0` deux fois dans la boucle de `f_00B4` là où
  l'image a `mov r4,r0` et `cmp/gt r4,r1` : type faux (P8.2922), rejeté. Le seul écart réel reste le délai du `bra`
  de la boucle de `sub6x70_items_init` (P8.2086) ; les 198 octets viennent du décalage du réservoir.

### 8C05F2A0 (64)

- `*dir(i) = *dir(puff_count); *age_at(i) = *age_at(puff_count);` (forme de la phase 130) : 95. Lecture nouvelle :
  avec cette forme, les littéraux 0xB28 et 0x8D0 prennent r4 et r3 comme l'image (r3/r4 dans le fichier) ; tout le
  reste est une permutation des registres conservés (r12/r13, r9/r10). Tableaux directs : 308 ; `copy_puff` : 399.

### 8C129310 (41)

- Écart relu : voir P8.2981. Les sœurs prouvées (`TObjContainerItem`, `…Enemy`, `…NoItem`, `…AbeItem`,
  `…AbeEnemy`, `TOContainerAncientItem`, `…Enemy`) écrivent `effect_pos = pos; center = pos; effect_pos.y +=
  spheres[0].y;` et leur image remonte le littéral du tableau dans la copie. L'image de 8C129310 ne le fait pas.
- 27 formes (`v_ca*.py`) : 41 au mieux.

### 8C1B4E78 (46)

- Écart relu : `&pos` des marqueurs 2 et 3 en r3 dans l'image (r5 puis r11 ici). P8.2982.

### Autres

- 8C21BE48 : l'idiome des sœurs (`*e = *p` deux fois) change la taille (392 à 539).
- 8C162400 : la sœur `TODoorMachine02::render` écrit `unsigned long lit = f_0108 & 1;` ; le type de `lit` est sans
  effet ici (52). Écart relu : au 3e panneau, l'image met la lecture de l'élément de `texlists` dans le délai du
  `jsr` (adresse de `njSetTexture` en r1) ; au 4e, elle lit `->sibling` avant le `subc` et laisse le délai vide.
- 8C226054 : l'image lit `rect_width` en premier et calcule `ly + lh - cy` avant `rect_width - 9 - 24` ; aucune
  forme ne déplace ces lectures (6).
- 8C105264, 8C173400 : registres conservés permutés ; formes insensibles (11).
- Les autres : sœur cherchée (tableau), `permute.py` 8 min, relu sans forme nouvelle.

## Compilateur et niveau (angle 3)

Mesures sur une copie du fichier, ligne `// @compiler X` en tête (`comp.py`) ; écart de chaque `near` et nombre de
fonctions identiques du fichier (les `near` comprises, marquées `@addr`) :

| Fichier | mars | r3 | r3ide (fichier) |
|---|---|---|---|
| TObjPlayer_8C01E5C0 | 122/84/84/32/251, 293/352 | 122/84/84/32/251, 315/352 | 28/28/28/32/198, 347/352 |
| TObjCMSprCharSelBG | 1 294, 23/30 | 786, 25/30 | 505, 29/30 |
| gap_8C206CE0 | 331, 0/4 | 331, 0/4 | 114, 3/4 |
| TWindowFukidasi | 226/910, 20/32 | 226/910, 21/32 | 19/35, 30/32 |
| TObjRaderCol | 18, 5/6 | 18, 5/6 | 18, 5/6 |
| TPhotonLine | 5/958, 12/18 | 5/958, 12/18 | 5/44, 16/18 |
| TFogCtrl | 1 418, 19/21 | 1 418, 19/21 | 58, 20/21 |
| TODoorMachine01 | 128, 4/6 | 128, 4/6 | 52, 5/6 |
| TObjDFHorming | 513, 6/10 | 238, 6/10 | 51, 9/10 |
| TObjEneRe2Flower_EffSmoke | 112, 6/11 | 112, 6/11 | 64, 10/11 |
| TBoss4Type1 | 93, 25/41 | 93, 33/41 | 46, 40/41 |
| TWindowMessageInfomation | 59, 24/27 | 59, 25/27 | 43, 26/27 |
| TContainerAncient01 | 52, 12/16 | 52, 13/16 | 41, 15/16 |
| TTecCtrl | 855, 6/9 | 39, 6/9 | 39, 8/9 |
| TCMCharacter | 541, 23/30 | 541, 23/30 | 35, 29/30 |
| slime_anim | 111, 3/4 | 111, 3/4 | 35, 3/4 |
| TRelFileHolder | 19, 4/9 | 19, 4/9 | 19, 8/9 |
| TQuestThread | 55, 31/41 | 21, 37/41 | 15, 40/41 |
| TObjAction_8C043774 | 18/380, 65/90 | 18/380, 68/90 | 14/4, 88/90 |

- Égalités (TObjRaderCol, TRelFileHolder, 8C0258B0, 8C168A54, 8C0AF604 sous r3) : jamais d'écart plus bas qu'en
  r3ide, et le fichier perd des fonctions. Aucun changement.
- `-O3` (r3ide) : toujours égal ou pire (8C01E920 1 079, 8C0DF510 50, 8C162400 257, 8C1001B8 78, 8C129310 57,
  8C043774 39) ; `-O2` : pire partout. `-O4,s` et `-inline off` ne sont pas des options valides de ce compilateur
  (aucune mesure).

## Impasses

- **Constructeurs de `TObjPlayerBase`** : P8.2980. Les deux moitiés du bloc veulent deux dispositions différentes.
- **8C129310** : P8.2981 (copie non entrelacée dans l'image).
- **Registres conservés permutés** (8C05F2A0, 8C0AF604, 8C09C04C, 8C105264, 8C173400, 8C1B4E78, 8C21BE48) : les
  idiomes des sœurs et les formes nouvelles reviennent à l'écart du fichier ou au-dessus.
- **Formes rejetées** : `short`, `char`, `unsigned short i` (8C026984, 134, `exts.w` en trop).

## Points à trancher

- Aucun. Rien n'est gardé.
- P8.2920 : la puce de correction contredit en partie sa lecture (« le décalage nul de `delay` est la cause ») ;
  à garder telle quelle ou à fondre dans P8.2980 à l'intégration.

## Dépassements

- Constructeurs : environ 60 formes écrites (sous 100) ; `permute.py` : 2 × 53 essais puis 2 × 10 min (sous 30 min).
- 8C129310 : 27 formes ; 8C05F2A0 : 10 formes, 18 min de `permute.py`. Autres : sous 10 formes, 8 min.
- Balayages de script : `comp.py` (3 compilateurs × 19 fichiers) et `flg.py` (4 niveaux × 19 fichiers), comptés à
  part.

## Contrôles

- `tools/run_proofs.sh` sur les 19 fichiers touchés : 19 attendus, 0 échec, 0 erreur ; 731 fonctions identiques ;
  aucune `@addr` tombée.
- Seuls changements dans `tests/` : une ligne « Phase 131 » par bloc `near` (27). Écarts remesurés après ajout :
  inchangés.
- Fichiers temporaires `tests/mwshc/units/.*.cpp` supprimés. Aucun fichier de `symbols/` touché.

### Auto-contrôle (20 éléments, graine 2026)

Tirage `random.seed(2026); random.sample(items, 20)` sur 49 éléments : 26 lignes du tableau, 4 patterns
(P8.2980, P8.2981, P8.2982, correction de P8.2920), 19 lignes du tableau des compilateurs. Contrôle : écart
remesuré (`meas.py`) ou journal de `permute.py` (lignes) ; `comp.py` relancé (compilateurs, sortie dans
`pso/scratch/p131/lot2/comp_controle.txt`) ; relecture contre les mesures (patterns).

| # | Élément | Vérification | Résultat |
|---:|---|---|---|
| 0 | ligne 8C0DF510 | 19 mesuré ; `permute.py` 4204 : 19 (3 024 essais) | conforme |
| 1 | ligne 8C09C04C | 35 ; `permute.py` 4217 : 35 (4 115 essais) | conforme |
| 2 | compilateurs gap_8C206CE0 | 331/331/114, 0/4, 0/4, 3/4 | conforme |
| 3 | compilateurs TRelFileHolder | 19/19/19, 4/9, 4/9, 8/9 | conforme |
| 4 | compilateurs TWindowMessageInfomation | 59/59/43, 24, 25, 26/27 | conforme |
| 5 | ligne 8C206E48 | 114 ; `permute.py` 4203 : 114 (2 946 essais) | conforme |
| 6 | ligne 8C21BE48 | 51 ; `permute.py` 4211 : 51 (3 051 essais) | conforme |
| 7 | compilateurs TObjDFHorming | 513/238/51, 6, 6, 9/10 | conforme |
| 8 | compilateurs Flower | 112/112/64, 6, 6, 10/11 | conforme |
| 9 | compilateurs TPhotonLine | 5/958 deux fois, 5/44 ; 12, 12, 16/18 | conforme |
| 10 | P8.2980 | chiffres repris des mesures (94/82, 51, 368, 98, 1 184 remesuré, 485 et 508 remesurés) | conforme après correction : deux décalages de blocs et un cadre de pile non mesurés retirés avant le tirage |
| 11 | compilateurs TFogCtrl | 1 418/1 418/58, 19, 19, 20/21 | conforme |
| 12 | compilateurs TBoss4Type1 | 93/93/46, 25, 33, 40/41 | conforme |
| 13 | compilateurs TObjCMSprCharSelBG | 1 294/786/505, 23, 25, 29/30 | conforme |
| 14 | P8.2982 | 61 et 58 mesurés ; registres r3 contre r5/r11 relus | conforme |
| 15 | ligne 8C05F2A0 | 64 ; 4212 : 64 (3 884 essais) ; 4301 : 95 (2 130 essais) | conforme |
| 16 | ligne 8C01E920 | 28 remesuré ; `permute.py` corps seul : 36 et 44 sans mieux (625/628 essais) | conforme |
| 17 | ligne 8C196CA4 | 505 ; 4202 : 505 (2 721 essais) | conforme |
| 18 | ligne 8C0258B0 | 32 remesuré ; 4200 : 32 (1 212 essais) | conforme |
| 19 | ligne 8C1C47C4 | 18 ; 4206 : 18 (3 906 essais) | conforme |

Écarts relevés en relisant tout le doc (hors tirage) : plusieurs chiffres ou sœurs cités de mémoire (nombre exact
de formes de `PcWarp`, sœurs de 8C05F2A0, 8C173400, 8C105264, 8C0475C4) ont été retirés ou remplacés par la note
du bloc `near`. Le nombre de formes de `PcWarp` est donné à « environ 60 ».
