# Phase 90, lot 3 : TObjEneRe2Flower, TLockOnCursor, TObjEneDubchik, TObjEneDarkGunner, TObjEneBm5Wolf, TTecCtrl

Cinq fonctions prouvées, une unité complétée (`TObjEneRe2Flower`). Trois quasi-correspondances
nouvelles (deux constructeurs, un chargement). Patterns P8.1780 à P8.1788.

## Bilan

| Unité | Avant | Après | Octets prouvés (sections, pool compris) |
|---|---|---|---|
| `TObjEneRe2Flower` | 35/38 | 38/38 (`@unit`) | 2 268 |
| `TLockOnCursor` | 29/36 | 30/36 | 644 |
| `TObjEneDubchik` | 23/28 | 24/28 | 740 |
| `TObjEneDarkGunner` | 32/34 | 32/34 | 0 (constructeur en `near`) |
| `TObjEneBm5Wolf` | 33/41 | 33/41 | 0 (visée `atan2f` non levée) |
| `TTecCtrl` | 8/11 | 8/11 | 0 |

+5 fonctions, 3 652 octets.

## TObjEneRe2Flower (complète)

- 8C05CD44 constructeur : premier essai. Base `TObjEneDD_ST(parent)`, entrée en `r6`.
  Corps écrit en clair (pas d'`init_enemy_params` séparé comme Re7Berura). Nar Lily si
  `!(entity_rand_float() > 0.001f)`. Indices de paramètres par `is_nar_lily() != 0`. Deux points
  `(&bomb_origin)[i] = pos; .y += 15`. Le slot 93 devient `virtual run_phase` dans
  `TObjEneDD_ST` (la définition 8C05D19C reste identique).
- 8C05E738 rendu : `render_edit_mode` en slot 111 (+0x1C4), `is_in_view3` en slot 12 (+0x38).
  Visibilité par `if … vis = 1; else vis = 0;` (P8.1784). Fondu : `begin`, `end`, `is_active`
  ajoutés à `TMaterialFade`.
- 8C05D6A8 poursuite : compteurs par pointeurs locaux `long *cnt = &state_counter; long *spin =
  &burst_spin;` (registres r14, r13). Recherche de cible en deux temps (P8.1785). La visée
  `atan2f(target_dir.x, target_dir.z)` correspond telle quelle (P8.1787).

Champs ajoutés : `motion_table` +0x110, `motion_list` +0x114, `bp_attack` +0x33C,
`variant_params` +0x36C, `wall_margin` +0x398, `target_dir` +0x3BC, `target_dist` +0x3C8,
`home_angle` +0x3DC, `f_3E4`, `f_3E8`, `f_3EC`, `f_0438`.

## TLockOnCursor

- 8C0DA570 `LockOn_test_target_candidate` : prouvée. Sphères de 0x2C octets de l'objet, masques
  de l'entrée (+0x0C..+0x18), distance `vec3_dist_sq_xz`, obstacle en mode combat, cônes
  d'angle et de direction. Deux réglages : salle du joueur dans une locale `long` (P8.1782) ;
  liste par pointeur local et aide inline `cand_at` (P8.1783). La recherche du remplacé parcourt
  `j <= count` (un élément de trop, défaut d'origine). `LockOnEntry` reçoit `part_mask`,
  `part_exclude`, `obj_mask`, `obj_exclude`, `origin`, `range`, `cone_lim`, `dir_lim`, `back`.
- Non tentées : 8C0D98CC (1 150), constructeur 8C0D8FA4 (impasse de docs/191). Les `near` connues
  8C0D91E8, 8C0DA074, 8C0DA538 ne sont pas reprises.

## TObjEneDubchik

- 8C0CF6C4 `state_attack` : prouvée. Cas -1 placé en dernier (ordre de l'image). Centre de la
  cible par pointeur local (P8.1781). Frappes aux images `dubchik_hit_frames[k][revived]` si la
  pièce `parts[2]` (puis `parts[1]`) est absente. Traces dans un seul `Vec3f out[4]` (P8.1780).
- 8C0CE0CC `load_assets` : quasi-correspondance, 5 octets. Mouvement en locale `mo` avant chaque
  `fill_nodes` (P8.1786, 92 → 5 octets). Reste : la NodePointTable va dans r13 (image : r14).
  Essais : ordres de déclaration (`i`, `root`, `m`, `npt`), locale `npt`, aide inline du
  mouvement. `permute.py` : 3 001 essais, 5 octets.
- 8C0CDCF0 constructeur : quasi-correspondance, 832 octets contre 812, 595 octets d'écart. Copies
  de `pos` par deux pointeurs locaux (P8.1788) : tout le début correspond. L'image lit
  `entry_param6` avant de ranger `model` (rangement dans le créneau de `bf.s`) et range la texlist
  une fois à la jonction. Formes essayées : ternaire (820 octets, 620), `model` puis `if/else`
  (632), virgule dans la condition, aide inline membre rendant la texlist, `if/else` dupliquant
  `model` (595, retenue), branches inversées (599).
- Non tentées : `state_laser` 8C0CF9A8 (table de sauts, ~1 340 octets réels), `state_death`
  8C0CF0A8 (1 124).

## TObjEneDarkGunner

- 8C0790B4 constructeur : quasi-correspondance, taille exacte (768 octets), 97 octets d'écart.
  Le zéro de `bp_index` va dans r1 (image : r3, réutilisé pour `motion_index`). Les déplacements
  de `hp_max..prev_hp` ne sont pas hissés (image : r7, r5, r4). Essai : ordre `bp_index` /
  `f_038C`. `permute.py` : 3 000 essais, 81 octets en rangeant `motion_table` avant
  `motion_list` (forme non retenue : l'image range +0x114 d'abord). Slots 72 à 88 ajoutés
  (`init_from_entry` en +0x168), constructeurs de `TObjEnemyCustom(parent)` et `DgFade`.
- `load_assets` 8C079460 : `near` connue, non reprise.

## TObjEneBm5Wolf

Impasse P8.885 non levée. Formes essayées sur 8C06219C (8 octets, inchangé) : prototype
`double atan2`, pointeur local de la cible, `dx` seul en locale, résultat en locale, `-(x - t->x)`,
pointeur `float *` sur la position, facteur parenthésé, aide `wolf_atan2(y, x)`. L'aide permutée
`atan2_zx(float z, float x) { return atan2f(x, z); }` appelée `atan2_zx(dz, dx)` charge x d'abord
mais le passe dans `fr5` (4 octets, sémantique fausse) : la piste de docs/192 est confirmée sans
issue. Constat nouveau : sur des champs de l'objet, l'ordre de mwshc est celui de l'image (P8.1787).
Les trois états non écrits (942 à 1 492 octets) restent non tentés.

## TTecCtrl

8C0AF604 : 120 ordres de déclaration essayés par script (`techs`, `i`, `j`, `f`, `p`) : 522 octets
au mieux (560 au départ). L'écart principal vient du placement des réserves de littéraux entre
les cas (l'image insère un pool après chaque cas). Fichier inchangé. 8C0AECD4 et 8C0AF9C4 non
reprises.

## permute.py

| Fonction | Essais | Résultat |
|---|---:|---|
| 8C0790B4 constructeur DarkGunner | 3 000 | 97 → 81 octets (forme non retenue) |
| 8C0CE0CC `load_assets` Dubchik | 3 001 | 5 octets (aucun gain) |
| 8C0DA570 `LockOn_test_target_candidate` | 3 001 | 2 octets (aucun gain ; levé à la main, P8.1782) |

Aucune correspondance sous pragma.

## Patterns versés dans docs/45

P8.1780 à P8.1788 : tableau unique pour deux `njCalcPoints` ; centre de la cible par pointeur
local ; second résultat d'appel en locale `long` ; liste de candidats (pointeur et aide inline) ;
drapeau de visibilité en `if/else` ; recherche de cible en deux temps ; argument en locale avant
l'appel (observé) ; visée `atan2f` (suite de P8.885) ; copies de `pos` dans un constructeur
(observé).

## Points à vérifier

- `@confirms` ajoutés : 8C05CD44, 8C05E738, 8C05D6A8, 8C0DA570, 8C0CF6C4. `symbols/proofs.csv`
  n'est pas mis à jour.
- `TObjEneRe2Flower.cpp` passe en `// @unit` (38/38 selon `tools/match_units.py`).
- Symboles nommés dans les fichiers (`@sym`, non versés) : `dubchik_hit_frames` 8C290D10,
  `dubchik_hit_arg` 8C31269C, `dubchik_strings` 8C3126A4, `dubchik_bml` 8C31249C,
  `dubchik_node_21` 8C480720, `dubchik_node_42` 8C480724, `dubchik_part_node_ids` 8C312688,
  `dubchik_spheres` 8C3125FC, `dubchik_variant_params` 8C312644, `re2flower_view_far` 8C2900F4,
  `re2flower_view_near` 8C2900F8, `re2flower_shadow_size` 8C2FF190, `re2flower_spheres`
  8C2FF07C, `re2flower_motion_table` 8C2FF10C, `re2flower_variant_params` 8C2FF060,
  `dark_gunner_motion_table` 8C309470, `dark_gunner_spheres` 8C309588,
  `dark_gunner_variant_params` 8C309550.
- `tools/run_proofs.sh` : 1 315 fichiers, 0 échec. `check_proofs_symbols.py -v` : 0
  contradiction.

## Auto-contrôle (graine 2026)

20 éléments tirés parmi 25 (correspondances, totaux par fichier, notes `near`, `@confirms`,
formes des patterns) relus contre le code par script : 20/20 conformes.

## Usage

Environ 60 appels d'outils de compilation et de lecture, trois `permute.py` de 3 minutes, un
balayage de 120 compilations (TTecCtrl). Ordre de grandeur : 250 à 300 k jetons.
