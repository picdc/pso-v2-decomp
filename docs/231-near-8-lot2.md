# 231 — Lot 2 (phase 127) : petites `near` du jeu par les types (3 à 19 octets), mwshc

_Chantier de `specs/126-near-8/`, US2. Sous-agent du lot 2, worktree `phase127-2` (base bde39a03). 15 fichiers,
16 `near`. 2026-12-07._

## Bilan

- **Aucune fonction gagnée.** Les 16 `near` restent, écart inchangé (tableau plus bas).
- **Angle des types** (leçon de P8.2740 et P8.2741) : balayé sur 14 des 16 fonctions, ~300 variantes écrites par
  script, toutes mesurées sur le fichier entier. Aucune baisse. Les deux autres (8C173400, 8C105264) avaient déjà eu
  ce balayage au lot 2 de la phase 126 (docs/230-near-7-lot2.md) : non refait.
- **P8.2680** (8C19547C, 8C0475C4, 8C124EC4, 8C215664) : l'angle des types est maintenant essayé. Sans effet sur
  l'ordre des deux instructions. L'impasse tient.
- **Lecture** : P8.2740 jouait sur un nœud de conversion (retour étroit d'une aide converti plus loin). Aucune des
  16 cibles n'a ce motif : ce sont des permutations de registres préservés ou de temporaires (r10/r12, r13/r14,
  r0/r1, r5/r6, fr1/fr2) ou d'ordonnancement d'un cran. Les types qui gardent le sens n'y changent rien ; ceux qui
  bougent quelque chose changent la taille (conversions en plus : 60 à 420 octets).
- **`permute.py`** : sept recherches de 20 minutes (graines 1271 à 1277, deux au plus en parallèle,
  `--jobs 2`) : 8C10ECC4, 8C19804C, 8C215664, 8C124EC4, 8C19547C sur le corps ; 8C140734 sur le corps du constructeur
  en ligne (`--def`). 8C02DF90 sur le corps d'`operator==` : mutations épuisées en 17 s. Aucune baisse (102 000
  essais en tout).
- **Patterns** : aucun nouveau (plage P8.2780 à P8.2799 inutilisée). P8.2680 : ligne d'essai ajoutée dans les
  commentaires des fichiers, pas dans docs/45 (rien de prouvé).
- **Méthode** : `meas.sh` et `sweep.py` du brouillon (`scratch-2`) : la `near` passe en `@addr` dans une copie
  voisine du fichier (mêmes `#include`), `mw_compare.py` mesure tout le fichier ; une variante = une liste de
  remplacements de texte hors du corps (prototypes, champs, aides, globales) ou de déclarations. La colonne « autres »
  donne le nombre de fonctions justes du fichier : une variante qui en fait tomber une est écartée même si la cible
  baissait.

## Par fonction

### 8C19547C `sub6x60_handler` (3, P8.2680)

- **Écart lu** : branche V3. Image : `mov r4,r1 ; mov.b @(4,r1),r0 ; add #20,r1 ; mov.b @r1,r1`. Nous : l'`add #20`
  passe avant la lecture de l'étage, lue par r4.
- **Hypothèse** : un type de champ ou de vue (V3 dérivée, `signed char`, méthode d'accès) change l'ordre du nœud
  d'adresse.
- **Types balayés** (26) : `floor`, `rt_index`, `area` en `signed char` ; `Cmd6x60V3` à plat, ou dérivée de `Cmd6x60`
  (`static_cast`, référence, vue V3 pour les deux lectures ; zone lue d'abord : 10) ; méthodes `get_floor`/`get_area`
  en `long`, `unsigned long`, `char` ; locales `short` (60) ; `rt` en `char` (5) ou `short` (4) ; `size * 4` en
  `long`, `unsigned long`, `4u` ; `const Cmd6x60 *` ; `client` signé. Tout le reste : 3.
- **`permute.py`** : 20 min, graine 1277 (20 398 essais) : 3.
- **Cause** : ordonnancement (P8.2680), insensible aux types.

### 8C0475C4 `TObjAction::reset_all_status` (4, P8.2680)

- **Écart lu** : `mov.l 0x2EC,r0` et `mov r4,r1` inversés après le rangement de `status[3].mult`.
- **Types balayés** (12) : `StatusSlot::type` et `frames` en `long`, `unsigned long`, `int` (9 combinaisons ;
  `frames` non signé fait tomber trois preuves du fichier) ; `pm` pointeur const, référence, pointeur sur
  l'emplacement (deux preuves tombent) ; `base_dfp` `signed short`. Tout : 4.
- **Cause** : P8.2680 ; voir aussi P8.2720 (même fichier).

### 8C124EC4 constructeur `TObjEneBalClawBody` (4, P8.2680)

- **Écart lu** : littéral `0x324` (`center`) chargé avant la lecture `mov.w` de `hp` (image : après).
- **Types balayés** (9) : `hp`, `tp`, `max_hp`, `max_tp`, `prev_hp` en `unsigned short`, seuls ou ensemble (4, ou 252
  à 415 et preuves voisines tombées) ; copie de `center` par cast. Tout : 4 au mieux.
- **`permute.py`** : 20 min, graine 1276 (13 723 essais) : 4.
- **Cause** : P8.2680.

### 8C215664 `TWindowDD_WS_Func::render` (4, P8.2680)

- **Écart lu** : `mov #0,r12` (compteur) et le chargement de `0xFF000000` (sorti de la boucle) inversés.
- **Types balayés** (17) : paramètre de `njSetQuadTextureColor` et locale `color` en `long`, `int`,
  `unsigned int` ; `njSetQuadTexture`, `njQuadTextureStart` en `int` ; `min`, `cursor` non signés (preuves voisines
  tombent) ; `i` en `int` (4), `unsigned long` (6), `short`, `char` (347). Tout : 4 au mieux.
- **`permute.py`** : 20 min, graine 1275 (7 198 essais) : 4.
- **Cause** : P8.2680.

### 8C1D5E64 `vt8C2823C4::draw` (4)

- **Écart lu** : pointeur de la rangée du fond (`buv`) en r13 au lieu de r11.
- **Types balayés** (25) : retour de `window_clip_and_scale_rect` (`char`, `short`, variantes : 312 ; `int`,
  `unsigned long` : 4) ; `i` et `k` en `int`, `unsigned long` (7, 6), `short` (411, 424) ; `count` `int` ; table
  d'UV `const`, sans taille, ou `float[3][2]` lue par indice ; prototypes nj en `const` ou `char`. Tout : 4 au mieux.
- **Cause** : rang des préservés.

### 8C0CE0CC `TObjEneDubchik_load_assets` (5)

- **Écart lu** : résultat du `new NodePointTable` en r13 (image r14, registre que l'image prend ensuite pour `i << 2`).
- **Types balayés** (17 mesurées) : `syMalloc_wrap(unsigned long|int)` ; constructeur de `NodePointTable(const void *|
  char *)` ; `MotionPointTable` `channels` en `short`, `char`, `int` ; `fill_nodes` en `short`, `int`, `const` ;
  `object_tree_get_node` `const`, `int` (`short` : 67) ; `entry->object` `char *` ; destructeur non virtuel (fait
  tomber `release_assets`). Tout : 5.
- **Cause** : rang des préservés.

### 8C140734 `TObjCMLoadPlDataReq::state_request_textures` (5)

- **Écart lu** : résultat du `new` en r10 (image r12), attentes en r12.
- **Types balayés** (25) : paramètres `bit` et `afs` du constructeur en ligne et de la fabrique `afs_tex_req`
  (`long`, `unsigned char`, `char`, `int`, `unsigned short` ; `short` : 331) ; retour de la fabrique `TObject *`,
  `void *`, `long`, `unsigned long` ; parent typé ; `visual_config_get_model_class` `unsigned long` ou `int`. Tout : 5.
- **`permute.py` sur le corps du constructeur en ligne** (`--def` sur `TObjCMLoadAfsTextureReq(...)`) : 20 min,
  graine 1274 (20 868 essais) : 5.
- **Cause** : rang des préservés.

### 8C168A54 `TPhotonLine_spawn_photon_blast` (5)

- **Écart lu** : r0/r1 permutés entre `n` (`count`) et `first` (`movt`).
- **Types balayés** (24 mesurées ; `bool` refusé par le compilateur) : `first` et `more` de `PhotonBlastSpawn` en
  `long`, `int`, `unsigned long`, `unsigned int` ; `index`, `count` et les locales `idx`, `n` en `int` ou
  `unsigned long` ; `count` du paquet `unsigned char`. Tout : 5.
- **Cause** : choix r0/r1 des temporaires.

### 8C02DF90 `TProtocol::cmd_0E_handler` (6)

- **Écart lu** : r5/r6 permutés entre `found` et le résultat de `operator==`.
- **Types balayés** (19) : `operator==` par valeur (270), `const`, par pointeur (204) ; retour `unsigned long`,
  `long`, `unsigned int`, `unsigned char` ; `number` signé ; casts des étiquettes ; résultat partiel en locale (151,
  152) ; `found`, `i` non signés ou `int` ; `== 1L`, `1u`. Tout : 6 au mieux (`o.number == number` : 12).
- **`permute.py` sur le corps de l'aide** (`--def` sur `operator==`) : mutations épuisées en 17 s (52 essais) : 6.

### 8C10DB58 `TNpcPlayer_choose_attack` et 8C10ECC4 `npc_ctrl_update_low_hp_flags` (6 et 6)

- **Écart lu** : fr1/fr2 permutés dans le rapport PM (P8.2701 : la première conversion va toujours en fr2).
- **Types balayés** : 8C10ECC4 (26) : aide de conversion `long`/`short`/`int`/`unsigned long` vers `float` ou
  `double`, sur `tp`, sur `max_tp` ou les deux ; aide de division (par valeur, par référence). 8C10DB58 (8) : `cost`
  en `int` (6), `short` (120), `unsigned long` (222) ; `TechLevelParams` `const` ; différence ou maximum en locale
  `long`, `int` ; aide de conversion. Tout : 6.
- **`permute.py`** : 8C10ECC4, 20 min, graine 1271 (10 432 essais) : 6.
- **Cause** : ordre d'attribution des registres flottants, insensible aux types.

### 8C21F124 constructeur `TObjPlayerEnding` (6)

- **Écart lu** : `pos.x`/`pos.y` lus avant le littéral `0xB0` dans l'image.
- **Types balayés** (15) : `rot_y` en `unsigned long`, `int`, `unsigned int` (placement, objet, les deux) ; `f_00`
  non signé ; `njRotateY(unsigned long|int)` ; `njTranslateV(const Vec3f *)` ; `pl` `const` ou pointeur `const`.
  Tout : 6. Le paramètre `p` en `const` changerait le nom décoré : écarté.
- **Cause** : ordonnancement (proche de P8.2680).

### 8C087E68 `get_internet_time_beats` (8)

- **Écart lu** : constante 60 en r4 au lieu de r3 dans le corps déplié de `get_internet_time_frames`.
- **Types balayés** (18, `frames` doit rester juste) : retours de `frames` et `beat_time_default_offset` en `int` ou
  `unsigned long` ; `t` en `int` (`unsigned` : 116, `frames` tombe) ; `60L`, `60u` ; `guild_card_file` `char *` ou
  `long` ; `syRtcGetDate(void *)` ou retour `long` ; `off` non signé ou déclaré après `d` ; `beats` `int` ;
  quotient en locale. Tout : 8.
- **Cause** : rang des temporaires.

### 8C19804C `TWindowSubCustomEquip::place_part_triplet` (8)

- **Écart lu** : `c->color` (double `extu.b`) en r3 au lieu de r0, `p->color` en r0 au lieu de r3. Motif proche de
  P8.2740 (double conversion), d'où l'essai des aides typées.
- **Types balayés** (33) : aides `ca()`/`pa()` (alpha de `c` et de `p`) avec retours croisés `unsigned long`,
  `unsigned char`, `long`, `int`, `unsigned int`, `unsigned short` (8, 70, 76, 95) ; produit commuté (12) ; produit
  en locale (8) ; `color` et `tint` non signés ou `int`. Tout : 8 au mieux.
- **`permute.py`** : 20 min, graine 1272 (15 561 essais) : 8.
- **Cause** : rang des temporaires.

### 8C173400 `quest_script_create` (15) et 8C105264 `load_rel_file` (19)

- Non refaites : l'angle des types (hors du corps, aides, prototypes, champs) y a été balayé au lot 2 de la phase 126
  (docs/230-near-7-lot2.md, 30 variantes chacune, plus `permute.py` sur les aides). Pas de ligne « Phase 127 ».

## Tableau

| Adresse | Fonction | Écart | Variantes (types) | `permute.py` | Cause |
|---|---|---:|---:|---|---|
| 8C19547C | `sub6x60_handler` | 3 | 26 | 20 min : 3 | P8.2680 |
| 8C0475C4 | `TObjAction::reset_all_status` | 4 | 12 | — (31 min en phase 126) | P8.2680 |
| 8C124EC4 | ctor `TObjEneBalClawBody` | 4 | 9 | 20 min : 4 | P8.2680 |
| 8C1D5E64 | `vt8C2823C4::draw` | 4 | 25 | — | préservés |
| 8C215664 | `TWindowDD_WS_Func::render` | 4 | 17 | 20 min : 4 | P8.2680 |
| 8C0CE0CC | `TObjEneDubchik_load_assets` | 5 | 17 | — | préservés |
| 8C140734 | `state_request_textures` | 5 | 25 | 20 min (aide) : 5 | préservés |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 | 24 | — | r0/r1 |
| 8C02DF90 | `TProtocol::cmd_0E_handler` | 6 | 19 | épuisé (aide) : 6 | r5/r6 |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 6 | 8 | — | fr1/fr2 (P8.2701) |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 6 | 26 | 20 min : 6 | fr1/fr2 (P8.2701) |
| 8C21F124 | ctor `TObjPlayerEnding` | 6 | 15 | — | ordonnancement |
| 8C087E68 | `get_internet_time_beats` | 8 | 18 | — | temporaires |
| 8C19804C | `place_part_triplet` | 8 | 33 | 20 min : 8 | temporaires |
| 8C173400 | `quest_script_create` | 15 | — (phase 126) | — | préservés |
| 8C105264 | `load_rel_file` | 19 | — (phase 126) | — | préservés |

## Points à trancher

- Aucun gain : rien à intégrer hors des lignes « Phase 127 » des commentaires et de ce document.
- **P8.2680** : la piste du compilateur (autre build de mwshc, départage de l'ordonnanceur) reste la seule ouverte
  pour les quatre fonctions. L'angle des types s'ajoute aux essais notés.
- **fr1/fr2 de 8C10ECC4 et 8C10DB58** (P8.2701) : aides de conversion `long`/`short`/`int`/`unsigned long` vers
  `float`/`double`, sur une ou deux opérandes, et aide de division : toujours 6. La conversion vers fr2 en premier ne
  dépend pas du type de l'opérande.
- Les petites `near` du jeu restantes sont des impasses de registres confirmées par plus de dix phases. Un nouveau
  lot sur elles ne vaut que si un outil nouveau change la donne (autre build du compilateur).

## Écarts aux consignes

- **Aucun écart aux plafonds** : au plus 33 variantes par fonction (plafond 100), 20 minutes de `permute.py` par
  fonction (plafond 30), deux recherches au plus en parallèle.
- **Mesure** : chaque variante est mesurée dans une copie voisine du fichier (`tests/mwshc/units/.sw_*`), effacée
  aussitôt ; rien d'autre écrit hors des fichiers du lot.
- **Non retravaillées** : 8C173400 et 8C105264 (types déjà balayés en phase 126) ; pas de ligne « Phase 127 ».
- Aucun pragma, aucun `volatile`, aucun `@flags` ni compilateur changé ; aucun pattern ajouté à docs/45 (rien de
  nouveau ni de prouvé). Aucun processus laissé en arrière-plan.

## Auto-contrôle

Graine 2026 : 20 variantes tirées parmi les 293 des fichiers de balayage, remesurées après l'ajout des lignes
« Phase 127 » : 20/20 donnent la même mesure que le premier passage et que ce document (dont un refus du compilateur
pour `bool` et un remplacement introuvable, attendus). `run_proofs.sh` sur les 13 fichiers : 13/13 conformes,
0 échec ; `check_proofs_symbols.py --check` : 0 contradiction.
