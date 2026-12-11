# 237 — Lot 1 (phase 133) : `near` du jeu, 8C129310, zones d'inlining

_Chantier de `specs/132-near-14/`, US1. Sous-agent du lot 1, worktree `phase133-1`. 32 fichiers de
`tests/mwshc/units/` à `// near` (hors lot 2), 40 `near`. 2026-12-11._

## Bilan

- **Aucune fonction gagnée.** Les 40 `near` gardent leur écart.
- **8C129310** (constructeur de `TContainerAncient01`, 41) : l'affectation morte que mwshc retire est le
  **temporaire de retour de l'aide en ligne `model_object`** (P8.3060). Sans cette aide, `opt_dead_assignments off`
  ne change plus rien ; recopiée à la main avec une locale `void *o`, elle redonne l'effet du pragma (25). Le pragma
  posé en tête du fichier garde les 15 autres fonctions identiques (au contraire de P8.326). Les 25 octets restants
  sont le chargement de l'objet (temporaire gardé, r3 au lieu de r14) et la numérotation fr0/fr1/fr2 du `fdiv`. Sous
  le pragma, `texlist` par une aide qui rend `&models[i]` et `effect_pos.y += rayon / 2.0f` en une expression
  descendent à **11** (reste le seul chargement de l'objet). Pas de forme ordinaire : le bloc modèle de l'image veut le
  temporaire retiré, la copie de `pos` le veut gardé (69 variantes).
- **Zones d'inlining après une fonction différée** (P8.3020, P8.3061) : 223 lignes de pragma d'inlining dans
  105 fichiers ; 140 suivent une définition ; 122 suivent une fonction étiquetée et ont été testées. **Une seule**
  suit une fonction différée : `TLobby.cpp:2264` (`auto_inline off`) après 8C01A510 `TLobby_on_recv_exit_game`
  (différée nouvelle, sans objet local construit). La zone n'agit pas sur elle (fonction vide insérée entre les deux :
  toujours identique). Aucune dans mes fichiers.
- **Zones retirées sans changer l'objet** (règle de la phase 128) : 4 fichiers, 10 lignes de pragma.
  `TObjCMLoadPlDataReq.cpp` (push / `inline_depth(4)` / pop autour de 8C140734), `TObjPlayer_8C01E5C0.cpp`
  (`inline_depth(8)` … `inline_depth(2)` autour des trois constructeurs de `TObjPlayerBase`), `TProtocol.cpp`
  (`inline_depth(4)`, `inline_depth(1)` ×2), `TWindowDD.cpp` (deux zones `auto_inline off` voisines fusionnées).
- **Autres `near`** : 15 pragmas en tête de fichier (diagnostic P8.2600) sur les 32 fichiers : seul 8C129310 gagne
  (25) ; 8C0D1594 descend à 376 sous `opt_propagation off` mais 17 fonctions du fichier tombent (rejeté). Familles
  récentes essayées sur quatre `near` (copies chaînées P8.2961, affectation chaînée C++ P8.3003, `return; break;`) :
  rien.
- **Patterns** : P8.3060, P8.3061 (docs/45, plage P8.3060 à P8.3079).

## Méthode

Scripts dans `../scratch/p133/lot1/` :

- `nr.py`, `tryv.py`, `zone.py`, `scan.py` : repris de la phase 132 (mesure des `near` d'un fichier, variantes).
- `pv.py FICHIER ADDR VARIANTES [PRAGMA]` : chaque variante mesurée sans pragma, puis sous le pragma posé sur la
  `near` seule (diagnostic).
- `dv.py` : lignes différentes (`mw_compare.py --diff`) d'une variante, avec ou sans pragma.
- `zonescan.py` : pour chaque ligne `inline_depth` / `auto_inline` / `dont_inline` placée après une définition,
  retrouve la fonction précédente F et teste si elle est différée (pragma sur la définition qui suit la ligne, puis
  sur F). `ZP` : liste des pragmas ; `ZL` : lignes à reprendre.
- `zonerm.py` : retire chaque ligne de pragma d'inlining (et chaque paire de lignes voisines) ; « identique » si
  toutes les fonctions du fichier gardent leur état.
- `filetop.py` : 15 pragmas d'optimisation posés en tête de fichier.
- `addline.py` : lignes « Phase 133 ». Variantes dans `v/`, journaux `*.log`, `base.txt` (mesures de départ).

## Tâche 1 : 8C129310 et `opt_dead_assignments`

### Quelle affectation morte

| Forme du bloc modèle (`model`, `texlist`) | Sans pragma | `opt_dead_assignments off` sur elle |
|---|---:|---:|
| aides `model_object` / `model_texlist` (fichier) | 41 | 25 |
| accès direct `G->models[0].object` / `.texlist` | 60 | 60 |
| `model` direct, `texlist` par l'aide | 60 | 57 |
| `model` par l'aide, `texlist` direct | 41 | 53 |
| aides sans indice (`model_object0(m)`) | 41 | 25 |
| aides sans `m` (globale lue dans l'aide) | 60 | 53 |
| aide recopiée : `{ BinModel *m = G; model = m->models[0].object; }` | 60 | 66 |
| aide recopiée avec `void *o = m->models[0].object; model = o;` | 60 | **25** |

Lecture : seul le temporaire du résultat (`o`, ou le retour de l'aide en ligne) fait l'effet du pragma. mwshc le
retire d'ordinaire (passe des affectations mortes, après propagation). Gardé, il ne coûte aucune instruction mais
décale l'allocation : la copie `effect_pos = pos` prend alors r4/r3 pour les pointeurs et r1/r0 pour les
temporaires, et le `mova` du 2.0 et le littéral des sphères ne remontent plus dans la copie (r0/r1 occupés).

### Pragma en tête du fichier

`#pragma opt_dead_assignments off` avant le premier `#include` : 8C129310 à 25, **15/15 autres fonctions
identiques**. Avec `opt_dead_code off` en plus : idem. P8.326 relevait le contraire pour ses deux cas (le fichier
entier cassait d'autres fonctions). Ce n'est pas une preuve : aucune option de ligne de commande ne coupe cette seule
passe (`-opt level=N` seulement ; `-O3` : 57, phase 124). Point à trancher ci-dessous.

### D'où viennent les 25 octets restants

Sous le pragma, le bloc de la copie est celui de l'image. Restent :

1. le bloc modèle (19 octets environ) : `models` en r3 puis l'objet en r14, `this` en r7 (image : r14 pour les deux,
   `this` en r7 au rangement) ; dans le bloc `texlist`, r7 et r14 échangés ;
2. la numérotation des flottants : 2.0 en fr1, rayon en fr2, `y` en fr0 (image : fr0, fr1, fr2).

Formes essayées sous le pragma (diagnostic) :

| Forme | Sans pragma | Sous le pragma |
|---|---:|---:|
| `r` déclaré en tête, `effect_pos.y += r / 2.0f` | 51 | 23 (fr1/fr2 seuls) |
| `texlist` et `model` par `model_entry(G, 0)->…` (aide qui rend `&models[i]`) | 47 | 21 |
| idem par référence | 47 | 21 |
| `model_entry` pour les deux, `effect_pos.y += rayon / 2.0f` | 57 | 13 |
| `model_object` pour `model`, `model_entry` pour `texlist`, `y += rayon / 2.0f` | 51 | **11** |
| idem, corps de `model_object` par `BmlEntry *e` (deux formes) | 51 | 11 |
| `model` direct, `texlist` par `model_entry`, `y += rayon / 2.0f` | 60 | 60 |

Les 11 derniers octets : `mov.l @(r0,r3),r3 ; mov.l @(8,r3),r14` au lieu de `mov.l @(r0,r3),r14 ; mov.l @(8,r14),r14`,
avec le littéral de `motion_table` déplacé. C'est le temporaire gardé lui-même. Dans l'image, le bloc modèle est celui
de l'aide **sans** temporaire, et la copie celle **avec** temporaire. Une seule source ne donne pas les deux avec les
formes essayées : la cause de l'ordre de la copie dans l'image reste ailleurs (P8.3060).

### Formes ordinaires essayées (sans pragma)

- Copies chaînées (P8.2961) sur le rayon, `motion_index`, les sphères, `motion_list`, `motion_table`,
  `entity_flags`, le pointeur de modèle : 41, 42 ; `motion_list` et `motion_table` en `void *` : 41 (152 et 29 sous
  le pragma).
- Affectation chaînée C++ `(effect_pos = pos).y += r` et référence sur elle : 60 à 62.
- Quotient en locale `q`, `y` en locale, `Vec3f` intermédiaires chaînés (163), rayon d'abord, 2.0f en locale,
  écriture morte `r = 0.0f` signalée : 41 à 163.
- Locale `o` gardée (chaînes `o2`, référence sur `model`, réutilisation de `o` pour `texlist`) : 41.
- `CollSphere *s` en tête ou au milieu (deux usages réels) : 41.
- `permute.py` 12 min depuis `r` en tête (51, graine 3306, 6 489 essais) : 51.
- `permute.py` 10 min sous le pragma en tête du fichier (diagnostic, depuis 11, graine 3307, 9 390 essais) : 11.

## Tâche 2 : zones d'inlining voisines des fonctions différées

### Relevé (tous les fichiers de units/, lecture seule hors du lot)

- 223 lignes `#pragma inline_depth` / `auto_inline` / `dont_inline` dans 105 fichiers.
- 140 suivent directement la fin d'une définition. 16 suivent une aide en ligne ou une fonction sans étiquette
  (non émise ou non prouvée : pas de test), 2 sont en fin de fichier, **122 testées**.
- Test : `global_optimizer off` (push / pop) sur la définition qui suit la ligne, puis sur F. Différée (D) si la zone
  suivante change F. Les 62 insensibles à `global_optimizer` ont été repris avec `optimization_level 1`,
  `opt_propagation off` et `dont_inline on`.

| Classe | Lignes |
|---|---:|
| immédiate (I) | 59 + 59 (reprise) = 118 |
| insensible à 4 pragmas (fonctions courtes) | 3 |
| **différée (D)** | **1** |

La seule : `TLobby.cpp:2264` `#pragma auto_inline off`, juste après 8C01A510 `TLobby_on_recv_exit_game`
(MATCH ; `global_optimizer off` sur la fonction suivante : 246). Contre-essai : fonction vide `extern "C"` insérée
entre la fonction et la zone, dans la zone ou hors d'elle : toujours MATCH (101/101). La zone n'agit donc pas sur
elle ; rien à déplacer. Critère : cette fonction ne construit pas d'objet local. Elle détruit deux objets
(`delete s`, `delete p`) ; sans eux, elle reste différée (253 à 280 sous le pragma suivant). Cause non trouvée
(P8.3061).

Fins de fichier (2) : `TObjAreaWarpEnding.cpp:876` (`inline_depth(2)` après 8C08A678) agit sur le destructeur
implicite `__dt__17TObjMapWarpForestFv` (8C08A694), émis en fin de fichier (sans la ligne : 35/36) ; ce n'est pas
P8.2960. `TOExplosiveMachine.cpp:169` : la classe qui suit en a besoin (3/6 sans elle).

Fonctions différées connues et zones : 8C120550, 8C043774, 8C01E920, 8C21F124, 8C1ED4DC, 8C1EC764, 8C1ED718 n'ont
aucune ligne de pragma d'inlining juste après elles. 8C01E920 a une zone `inline_depth(8)` **avant** elle : retirée
(voir ci-dessous), objet identique.

### Zones retirées dans mes fichiers

`zonerm.py` sur les 12 fichiers du lot qui ont des pragmas (47 lignes, 82 essais). « Identique » : les 12 à 352
fonctions de chaque fichier gardent leur état (MATCH ou écart).

| Fichier | Lignes retirées | Contrôle |
|---|---|---|
| `TObjCMLoadPlDataReq.cpp` | `push`, `inline_depth(4)`, `pop` autour de 8C140734 | 12 fonctions identiques ; `run_proofs` OK |
| `TObjPlayer_8C01E5C0.cpp` | `inline_depth(8)` avant les constructeurs, `inline_depth(2)` après | 352 identiques (les deux ensemble) |
| `TProtocol.cpp` | `inline_depth(4)` (send_chara_data_v2), `inline_depth(1)` (send_pso_data), `inline_depth(1)` (après cmd_02_handler) | 91 identiques (les trois ensemble) |
| `TWindowDD.cpp` | `auto_inline reset` + `auto_inline off` entre `word_select_text_append` et `text_count_chars_since_newline` | 84 identiques (deux zones fusionnées) |

Gardées (une fonction change sans elles) : les 37 autres lignes, dont `TObjPlayerEnding.cpp:409` (`reset` seul
retirable, mais la zone resterait ouverte jusqu'à la fin du fichier : pas un nettoyage).

## Tâche 3 : autres `near`

| Adresse | Fonction | Écart | Essai phase 133 | Résultat |
|---|---|---:|---|---|
| 8C19547C | `sub6x60_handler` | 3 | pragmas en tête | 3 |
| 8C0475C4 | `TObjAction::reset_all_status` | 4 | pragmas en tête | 4 |
| 8C215664 | `TWindowDD_WS_Func::render` | 4 | pragmas en tête ; zones du fichier fusionnées | 4 |
| 8C1D5E64 | `vt8C2823C4::draw` | 4 | copies chaînées `buv`, `k`, `c` (4) | 4 |
| 8C140734 | `state_request_textures` | 5 | zone retirée | 5 |
| 8C0CE0CC, 8C168A54 | load_assets, spawn_photon_blast | 5 | pragmas en tête | 5 |
| 8C10ECC4, 8C10DB58, 8C0D46F4, 8C21F124, 8C02DF90 | … | 6 | pragmas en tête | 6 |
| 8C19804C, 8C087E68 | … | 8 | pragmas en tête | 8 |
| 8C043774 | ctor `TObjAction` | 14 | pragmas en tête | 14 |
| 8C173400 | `quest_script_create` | 15 | relu (r12/r13) | 15 |
| 8C1C47C4 | `TObjRaderCol::run_task` | 18 | `return; break;`, `do`/`for` avec `break` (5) | 18 à 118 |
| 8C1ED4DC, 8C105264, 8C0DF510 | … | 19 | pragmas en tête | 19 |
| 8C01E920, 8C01EF50, 8C01F4F0 | ctors `TObjPlayerBase` | 28 | zone retirée | 28 |
| 8C0258B0 | | 32 | pragmas en tête | 32 |
| 8C1001B8 | `slime_anim_set` | 35 | relu (registres de travail) | 35 |
| 8C09C04C, 8C0E0E2C | | 35 | pragmas en tête | 35 |
| 8C0AF604 | | 39 | pragmas en tête | 39 |
| 8C129310 | ctor `TContainerAncient01` | 41 | tâche 1 | 41 |
| 8C226054, 8C168D64, 8C1B4E78 | | 43 à 46 | pragmas en tête | inchangés |
| 8C21BE48 | ctor `TObjDFHorming` | 51 | affectations chaînées C++ (6) | 51 à 586 |
| 8C162400, 8C121E6C, 8C05F2A0 | | 52 à 64 | pragmas en tête | inchangés |
| 8C026984, 8C196CA4 | | 198, 505 | pragmas en tête | inchangés |
| 8C0D1594 | `TObjEneRe7Berura_load_assets` | 740 | `opt_propagation off` en tête : 376, 19/36 | rejeté |
| 8C206E48 | `word_filter_apply` | 114 | pragmas en tête | 114 |

Les petits écarts (3 à 8 octets) sont des registres conservés permutés ou deux instructions échangées (P8.2680,
P8.1805), déjà balayés à chaque phase depuis la phase 106. Les familles récentes n'y changent rien.

## Impasses

- 8C129310 : pas de forme ordinaire ; la cause de l'ordre de la copie dans l'image n'est pas le temporaire de
  `model_object` seul (il dérange le bloc modèle).
- Critère du report (P8.3020) : une différée de plus sans objet local construit (8C01A510) ; critère toujours
  incomplet.
- Les 39 autres `near` : aucun pragma en tête de fichier ne les rapproche.

## Points à trancher

- **8C129310 et `opt_dead_assignments off` en tête de fichier** : 15/15 autres fonctions identiques, la `near` passe
  de 41 à 25 (11 avec deux aides). Indice que l'unité d'origine a pu être compilée sans cette passe (pragma dans la
  source ou réglage de projet). Les règles interdisent le pragma en preuve ; à garder comme indice.
- **P8.3020** : la phrase « celui placé en premier (après `#pragma inline_depth(8)`) » de `TObjPlayer_8C01E5C0.cpp`
  ne vaut plus : la zone est retirée (objet identique). Le report du premier constructeur reste.
- **Nouvelle différée** 8C01A510 (`TLobby.cpp`) : à verser dans la liste de P8.3020 si l'agent principal le souhaite.

## Plafonds

- Variantes écrites : 8C129310 69 (chacune mesurée aussi sous le pragma, diagnostic) ; 8C21BE48 6 ; 8C1C47C4 5 ;
  8C1D5E64 4 ; aucune ailleurs.
- `permute.py` : 8C129310 12 min + 10 min (diagnostic sous pragma) = 22 min, sous 30.
- Balayages : `zonescan.py` 122 + 62 lignes (2 à 6 compilations du fichier chacune) ; `zonerm.py` 82 essais ;
  `filetop.py` 15 par fichier (480 compilations, 15 par `near`). Sous 300 par fonction.

## Contrôles

- `tools/run_proofs.sh` sur les 32 fichiers modifiés : 32 attendus, 0 échec, 0 erreur ; 1 359 fonctions identiques.
- `tools/check_proofs_symbols.py` : 0 contradiction.
- `symbols/` non touché ; aucune `@addr` ajoutée ni retirée ; aucun pragma ajouté (10 lignes retirées).
- Fichiers modifiés : 32 fichiers de `tests/mwshc/units/` (une ligne « Phase 133 » par `near`), dont 4 avec des
  zones retirées ; `docs/45-codegen-patterns.md` (P8.3060, P8.3061, deux lignes d'index) ; ce document.
- **Auto-contrôle** (graine 2026, 20 `near` tirées parmi les 40 de `base.txt`, remesurées après toutes les
  modifications) : **20/20 conformes** (8C10ECC4 6, 8C01F4F0 28, 8C0AF604 39, 8C19804C 8, 8C121E6C 58, 8C0CE0CC 5,
  8C162400 52, 8C105264 19, 8C168D64 44, 8C1D5E64 4, 8C206E48 114, 8C01EF50 28, 8C19547C 3, 8C1B4E78 46, 8C043774 14,
  8C215664 4, 8C0DF510 19, 8C02DF90 6, 8C0258B0 32, 8C0D46F4 6).
