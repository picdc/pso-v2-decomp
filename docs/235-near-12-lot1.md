# 235 — Lot 1 (phase 131) : `near` du jeu jamais revues en phase 130

_Chantier de `specs/130-near-12/`, US1. Sous-agent du lot 1, worktree `phase131-1`. 16 fichiers, 17 `near`.
2026-12-09._

## Bilan

- **Une fonction gagnée** : 8C120550 (constructeur de `TObjNpcBase`, 10 octets) passe en `@addr`. La forme est
  l'ordre de l'image (`entity_flags` puis `use_second_vm`), qui mesurait 12 aux phases 111 à 126. `permute.py
  --types` l'a trouvée en 20 essais.
- **Cause trouvée (P8.2960, prouvé)** : mwshc (`r3ide`) produit le code d'une fonction pendant la lecture de la
  **suivante**, avec l'état des pragmas d'optimisation de ce moment. Le `#pragma opt_common_subs off` placé autour
  de `run_task` (8C12073C) jusqu'à la phase 126 changeait donc le constructeur qui le précède. Sa suppression en
  phase 127 a rendu l'ordre de l'image juste, sans que personne ne le remesure.
  - Conséquence 1 : tous les essais de pragmas « autour de la seule fonction » des phases 121 à 128 (diagnostic
    P8.326, P8.2680) touchaient la fonction **précédente**. Refaits avec une zone étendue à la fonction suivante
    (11 pragmas, 16 `near`) : aucun écart ne baisse. P8.2680 tient.
  - Conséquence 2 (à voir par l'agent principal) : après chaque retrait de pragma `opt_*` de la phase 127, la
    `near` placée juste avant la zone a pu changer. Remesurer ses formes écartées.
- **Copie chaînée à la place des lectures mortes (P8.2961, observé)** : dans les constructeurs d'ennemis,
  `short t2 = max_tp; short t = t2; tp = t;` (et de même pour `hp`) remplace en grande partie les lectures mortes
  `(void)tp`/`(void)hp`/`(void)motion_table`. Sans aucun artifice : 8C124EC4 280 → 26 ; 8C0BFBC8 589 → 49. Les
  formes à artifices restent plus proches (4 et 38) : non gardées. Piste pour le lot 3 (16 constructeurs).
- **Autres `near`** : aucun écart en baisse. 15 restent à leur mesure de la phase 130.
- **Patterns** : P8.2960 (prouvé), P8.2961 (observé) ; une ligne « Phase 131 » ajoutée à P8.2680. Plage P8.2960 à
  P8.2979.
- **Preuves** : `tools/run_proofs.sh` sur les 16 fichiers : voir « Contrôles ».

## Méthode

- Scripts dans `../scratch/p131/lot1/` : `meas.py`, `tryv.py`, `show.py`,
  `insdiff.py` (repris du lot 1 de la phase 130), `queue.sh` (file de `permute.py`), `mkalt.py` (formes de départ
  différentes), `wrapnext.py` (pragmas d'inlining autour de la fonction suivante), `diagprag.py` (diagnostic des
  pragmas `opt_*` sur la zone near + suivante, P8.2960), `addline.py`.
- Pour chaque `near` : lecture de l'écart filtré, une hypothèse, un court balayage ; `permute.py --types` sur la
  forme du fichier (7 min) ; `permute.py` sans `--types` depuis une forme différente (10 à 12 min).
- Ordre : par écart croissant (3, 4, 4, 4, 5, 5, 6 × 5, 8, 8, 10, 19, 38, 740).

## Tableau

| Adresse | Fonction | Avant | Après | Variantes écrites | `permute.py` : départ (durée) → résultat | Cause restante |
|---|---|---:|---:|---:|---|---|
| 8C120550 | ctor `TObjNpcBase` | 10 | **MATCH** | 0 (+ 21 essais de pragmas, diagnostic) | fichier `--types` (2 s) → MATCH | — (P8.2960) |
| 8C19547C | `sub6x60_handler` | 3 | 3 | 1 + 4 pragmas d'inlining | fichier `--types` (7) → 3 ; zone lue d'abord, 10 (10) → 3 | P8.2680 |
| 8C1D5E64 | `vt8C2823C4::draw` | 4 | 4 | 1 | fichier `--types` (7) → 4 ; `uv` réutilisé pour la rangée du fond, 4 (10) → 4 | `buv` en r13 (image r11) |
| 8C215664 | `TWindowDD_WS_Func::render` | 4 | 4 | 1 + 4 | fichier `--types` (7) → 4 ; couleur grise par défaut, 237 (10) → 154 | P8.2680 |
| 8C124EC4 | ctor `TObjEneBalClawBody` | 4 | 4 | 26 + 4 | fichier `--types` (7) → 4 ; sans artifice + copie de `tp`, 29 (12) → 26 ; + copie de `hp`, 26 (10) → 26 ; `(void)hp` seul, 27 (10) → 24 | P8.2680 ; sans artifice : littéral 0x35A au lieu de 0x332 (P8.2961) |
| 8C140734 | `TObjCMLoadPlDataReq::state_request_textures` | 5 | 5 | 4 | fichier `--types` (7) → 5 ; `cls` déclaré en tête, 5 (10) → 5 | résultat du `new` en r10 (image r12) |
| 8C0CE0CC | `TObjEneDubchik_load_assets` | 5 | 5 | 1 | fichier `--types` (7) → 5 ; temporaire `t` du `new`, 5 (10) → 5 | NodePointTable en r13 (image r14) |
| 8C02DF90 | `TProtocol::cmd_0E_handler` | 6 | 6 | 1 | fichier `--types` (7) → 6 ; `found` déclaré avant `i`, 13 (10) → 13 | r5/r6 permutés |
| 8C21F124 | ctor `TObjPlayerEnding` | 6 | 6 | 1 | fichier `--types` (7) → 6 ; `rot_y` avant la copie, 48 (10) → 48 | P8.2680 (0xB0 avant les lectures de `pos`) |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 6 | 6 | 1 | fichier `--types` (7) → 6 ; quotient `q`, 6 (10) → 6 | fr1/fr2 échangés (P8.2701) |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 6 | 6 | 1 | fichier `--types` (7) → 6 ; forme saine + quotient `q`, 21 (10) → 21 | fr1/fr2 échangés (P8.2701) |
| 8C0D46F4 | `TObjEneMe3Shinowa_load_assets` | 6 | 6 | 1 | fichier `--types` (7) → 6 ; `new` dans une locale `np`, 6 (10) → 6 | copie du `new` dans le délai du `bt` |
| 8C087E68 | `get_internet_time_beats` | 8 | 8 | 0 | fichier `--types` : 0 emplacement, rien à muter | constante 60 en r4 |
| 8C19804C | `TWindowSubCustomEquip::place_part_triplet` | 8 | 8 | 1 | fichier `--types` (7) → 8 ; produit commuté, 12 (10) → 12 | alpha de `c` en r3 (image r0) |
| 8C1ED4DC | `sub6x33_handler` | 19 | 19 | 38 | fichier `--types` (7) → 19 ; `f_0004` par `float *`, 32 (10) → 32 | `mov #0,r1 ; mov r1,r0` de `active` |
| 8C0BFBC8 | ctor `TObjEneNanoDrago` | 38 | 38 | 10 | fichier `--types` (7) → 38 ; forme saine, 589 (12) → 53 ; copie de `tp` et `k` remonté, 53 (12) → 53 ; + copie de `hp`, 49 (10) → 49 | `this` sur la pile ; sans artifice : P8.2961 |
| 8C0D1594 | `TObjEneRe7Berura_load_assets` | 740 | 740 | 1 | fichier `--types` (7) → 367 (rejeté) ; `i = 0` sorti du `for`, 752 (10) → 163 (rejeté, alignement) | délai du `bra` vide (P8.2086) |

Les variantes écrites ne comptent pas les 11 pragmas de diagnostic par fonction (`diagprag.py`), ni les compilations
de `permute.py`. Aucun plafond dépassé (100 variantes, 30 min de `permute.py` par fonction : 8C0BFBC8 et 8C124EC4
ont 41 et 39 min de recherche en comptant `--types` ; voir « Dépassements »).

## Par fonction

### 8C120550 ctor `TObjNpcBase` (10 → MATCH)

- `permute.py --types` (graine 3106) donne MATCH en 20 essais. Le seul changement : `entity_flags = 0x44000000;`
  avant `use_second_vm = 0;` (deux champs distincts de `this`, même sens). C'est l'ordre de l'image, noté 12 aux
  phases 111 et 126.
- **Pourquoi cela passe maintenant** : la phase 127 a retiré `#pragma opt_common_subs off` / `reset` autour de
  `run_task` (8C12073C), la fonction suivante. Remis en brouillon, le pragma redonne 12 au constructeur. Essais
  (diagnostic) :
  - couple `off`/`reset` autour de `run_task` : 12 ; autour de chacune des 16 autres fonctions : constructeur MATCH ;
  - couple vide juste après le constructeur, en fin de fichier, en tête : MATCH ;
  - fonction vide insérée entre le constructeur et `run_task`, pragma autour de `run_task` : MATCH ;
  - couple autour d'une fonction vide insérée juste après le constructeur : 12.
- Lecture : le code d'une fonction est produit quand mwshc lit la définition suivante (P8.2960).
- Fichier : `TObjNpcBase.cpp`, `// @addr 8C120550 ___ct__11TObjNpcBaseFP7TObject`, ancienne `near` gardée en
  commentaire avec une ligne « Phase 131 ». `run_proofs.sh` : 18 fonctions identiques.

### 8C19547C `sub6x60_handler` (3, inchangé)

- Image : `mov r4,r1 ; mov.b @(4,r1),r0 ; add #20,r1` ; ici l'`add` passe avant (P8.2680).
- Essais : pragmas d'inlining autour de la fonction suivante (4) : 3 ; diagnostic `opt_*` sur la bonne zone : 3 au
  mieux. `permute.py` depuis la zone lue d'abord (10) : 3.

### 8C1D5E64 `vt8C2823C4::draw` (4, inchangé)

- `uv` réutilisé pour la rangée du fond (4) puis `permute.py` 10 min : 4. Diagnostic `opt_*` (fin de fichier) : 4 au
  mieux (`opt_lifetimes` 30).

### 8C215664 `TWindowDD_WS_Func::render` (4, inchangé)

- Pragmas d'inlining sur la fonction suivante : 4. Départ « gris par défaut » (237) : 154. P8.2680.

### 8C124EC4 ctor `TObjEneBalClawBody` (4, inchangé)

- Forme du fichier : trois lectures mortes (P8.2307). Forme saine (sans elles) : 280.
- **Copie chaînée de `tp`** : `short t2 = max_tp; short t = t2; tp = t;` sans aucune lecture morte : 29. Avec `hp`
  aussi (`short g2 = max_hp; short g = g2; hp = g;`) : 26. Une seule copie : 280 ; `long` : 29 ; `prev_hp` par une
  copie : 29 ou 433 ; `prev_hp` après `center` : 47 ; `tp` avant `hp` : 51 ou 421 ; déclarations en tête : 26 ou 29.
- Reste à 26 : l'image charge d'avance le décalage 0x332 (`tp`), mwshc celui de `prev_hp` (0x35A) ; un `mov.l
  @r15,r1` permuté avant l'appel de collision.
- `permute.py` depuis 29 (12 min) : 26 ; depuis 26 (10 min) : 26 ; depuis `(void)hp` seul (27) : 24 (avec
  `(void)hp`, non admis sans commentaire, et moins bon que 4).
- Non gardé : 26 sans artifice contre 4 avec trois artifices. Point à trancher.

### 8C140734 `TObjCMLoadPlDataReq::state_request_textures` (5, inchangé)

- La zone `#pragma push / inline_depth(4) / pop` autour de la fonction : retirée, ou étendue à la fonction
  suivante, ou fermée après une fonction vide : 5 dans les trois cas. La zone ne change rien à cette fonction
  (11 fonctions identiques). Laissée en place (hors de mon champ de modifier sans gain).
- `cls` déclaré en tête puis `permute.py` 10 min : 5.

### 8C0CE0CC `TObjEneDubchik_load_assets` (5, inchangé)

- Temporaire `NodePointTable *t` du `new` (5) puis `permute.py` 10 min : 5.

### 8C02DF90 `TProtocol::cmd_0E_handler` (6, inchangé)

- `found` déclaré avant `i` (13) puis `permute.py` 10 min : 13.

### 8C21F124 ctor `TObjPlayerEnding` (6, inchangé)

- `rot_y` lu avant la copie de `pos` (48) puis `permute.py` 10 min : 48. P8.2680.

### 8C10ECC4 `npc_ctrl_update_low_hp_flags` et 8C10DB58 `TNpcPlayer_choose_attack` (6 et 6, inchangés)

- Même écart : `tp` converti dans fr2, `max_tp` dans fr1 ; l'image fait l'inverse (P8.2701).
- 8C10ECC4 : quotient `q = tp / mx` (6) puis `permute.py` 10 min : 6.
- 8C10DB58 : forme saine (sans la structure à un champ) avec quotient `q` (21) puis `permute.py` 10 min : 21.

### 8C0D46F4 `TObjEneMe3Shinowa_load_assets` (6, inchangé)

- `new` dans une locale `np` (6) puis `permute.py` 10 min : 6. Diagnostic `opt_*` sur la bonne zone : 6 au mieux.

### 8C087E68 `get_internet_time_beats` (8, inchangé)

- Corps d'une ligne : `permute.py` n'a aucune mutation (0 essai, avec et sans `--types`). Diagnostic `opt_*` : 8.

### 8C19804C `TWindowSubCustomEquip::place_part_triplet` (8, inchangé)

- Produit commuté (12) puis `permute.py` 10 min : 12.

### 8C1ED4DC `sub6x33_handler` (19, inchangé)

- **Forme nouvelle** : `float *f = &t.slots[0].f_0004; *f = 10.0f;` (au lieu de `TargetSlot *s`). L'adresse
  `r15 + 8` est faite d'un coup, comme l'image, et tout l'ordre de la fin devient celui de l'image, sauf
  `mov #0,r1 ; mov r1,r0` (le 0 de `active` passe par r1 dans l'image) : une instruction de moins, d'où 32 mesurés
  (décalage de 2 octets).
- Essais sur cette forme (38 au total) : zéro nommé de 5 types, en tête ou en place (32) ; aide qui rend 0 de
  6 types (32) ; aide `ss(s, id, a)` de 4 types (32) ; `t.count - 1` (52) ; `active` avant `id` (39) ; `t.count`
  plus bas (80, 82) ; identifiant en locale (32) ; référence (32).
- `permute.py` depuis la forme `float *` (10 min) : 32. Le 0 de `active` dans r1 reste sans forme.

### 8C0BFBC8 ctor `TObjEneNanoDrago` (38, inchangé)

- Forme saine (sans les deux lectures mortes) : 589. `permute.py` depuis elle (12 min) : 53, par trois
  changements ; réduits à deux : `long k = entry_param6;` lu avant `entry_param7 = rec->param7;` (champs distincts,
  même sens) et `short t2 = tp_max; short t = t2; tp = t;` (P8.2961) : 53. Le type `unsigned int k` de `permute.py`
  ne sert à rien (53 aussi) : écarté (P8.2922). Copie de `hp` en plus : 49.
- `permute.py` depuis 53 (12 min) : 53 ; depuis 49 (10 min) : 49.
- Non gardé : 49 sans artifice contre 38 avec deux lectures mortes. Point à trancher.

### 8C0D1594 `TObjEneRe7Berura_load_assets` (740, inchangé)

- `permute.py --types` : 367 mesurés, mais par un ordre des tableaux `counts`/`offs` qui décale la pile : le diff
  garde le `bra ; nop` et ajoute des écarts dans la boucle de `offs`. Rejeté (la mesure baisse par l'alignement).
- `i = 0` sorti du `for` (752) puis `permute.py` 10 min : 163, même défaut (déclarations remontées, `int i`, pointeurs `_t` sur `ang` et `scl` : la pile se décale, le `bra ; nop` manque toujours et la boucle des bras change). Rejeté.
- Diagnostic `opt_*` sur la bonne zone : aucun ne vide le délai du `bra`.

## Formes rangées (non gardées)

Dans `pso/scratch/p131/lot1/` :

- `sub6x33_fptr.cpp` : 8C1ED4DC, `f_0004` par `float *` (32, structure de l'image moins un `mov`).
- `bc_t2.cpp`, `bc_hpc.cpp` : 8C124EC4 sans artifice, copies chaînées (29, 26).
- `nano_saine.cpp`, `nano_kt2.cpp`, `nano_hpc.cpp` : 8C0BFBC8 sans artifice (589, 53, 49).
- `alt_*.cpp` : formes de départ de la seconde vague de `permute.py`.
- `TObjNpcBase.orig.cpp` : fichier avant le gain.

## Points à trancher

- **8C124EC4 et 8C0BFBC8** : garder les lectures mortes (4 et 38 octets) ou passer aux copies chaînées sans artifice
  (26 et 49) ? Les deux restent `near` ; je garde les formes du fichier.
- **Retraits de pragmas de la phase 127** : P8.2960 dit que la fonction placée **avant** une zone retirée a changé.
  Une revue des `near` voisines de ces zones (hors de mon lot) peut rendre d'autres gains comme 8C120550.
- **Diagnostics de pragmas anciens** (P8.326, P8.2680, docs/229 à 232) : faits sur la mauvaise zone. Les deux
  correspondances de P8.326 (8C17BAE0, 8C095BD4) mériteraient d'être relues avec P8.2960.

## Dépassements de plafond

- **Variantes écrites** : 8C1ED4DC 38 ; 8C124EC4 26 ; 8C0BFBC8 10 ; autres 0 à 4. Aucun dépassement.
- **`permute.py`** : 8C0BFBC8 7 + 12 + 12 + 10 = 41 min ; 8C124EC4 7 + 12 + 10 + 10 = 39 min : **dépassement**
  (plafond 30 min), recherches lancées en parallèle depuis trois formes nouvelles. Autres : 17 à 20 min.
- **Balayages de script** : diagnostic de pragmas, 11 × 17 compilations ; pragmas d'inlining, 4 × 3 : sous 300.

## Contrôles

- `tools/run_proofs.sh` sur les 16 fichiers du lot : 16 fichiers, 0 échec, 725 fonctions identiques (dont 8C120550,
  nouvelle). Les autres fichiers ne changent que par une ligne « Phase 131 » sous chaque `near`.
- Aucun début de fonction nouveau (8C120550 est déjà dans `symbols/functions.csv`) ; `symbols/` non touché.
- Fichiers modifiés : `docs/45-codegen-patterns.md` (P8.2960, P8.2961, ligne Phase 131 de P8.2680, deux lignes
  d'index), `docs/235-near-12-lot1.md`, les 16 fichiers `tests/mwshc/units/` du lot.
- **Auto-contrôle** (graine 2026, 20 éléments tirés parmi les 17 `near` et 7 formes rangées, remesurés à la fin par
  `meas.py` / `mw_compare.py`) : 20/20 conformes au tableau (8C19804C 8, 8C10DB58 6, 8C1ED4DC 19, `nano_hpc` 49,
  `alt_pe_rot` 48, 8C215664 4, `sub6x33_fptr` 32, 8C0D46F4 6, 8C0D1594 740, 8C19547C 3, 8C0CE0CC 5, 8C10ECC4 6,
  `bc_t2` 29, `bc_hpc` 26, 8C1D5E64 4, 8C087E68 8, 8C0BFBC8 38, 8C140734 5, `nano_kt2` 53, `nano_saine` 589).
