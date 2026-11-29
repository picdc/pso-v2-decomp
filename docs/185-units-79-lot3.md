# Phase 82, lot 3 : TBoss2DeRolLe, TObjEneMe1Canadin, TBoss3VoloptP02

Suite des trois unités partielles. Brief : fonctions jamais tentées, prises de la plus petite à la
plus grande. Les quasi-correspondances connues (`near`) ne sont pas reprises. Fichiers modifiés :
`tests/mwshc/units/TObjEneMe1Canadin.cpp`, `TBoss2DeRolLe.cpp`, `TBoss3VoloptP02.cpp`,
`docs/45-codegen-patterns.md` (P8.1480 à P8.1487). `symbols/proofs.csv` non modifié (consigne).

## Bilan

| Unité | Avant | Après | Nouvelles (octets) | Near ajoutées |
|---|---|---|---|---|
| TObjEneMe1Canadin | 47/56 | **51/56** | 4 (3 548) | `state_strafe` 8C093D80 (6 octets) |
| TBoss2DeRolLe | 76/96 | **78/96** | 2 (1 664) | aucune |
| TBoss3VoloptP02 | 35/42 | **37/42** | 2 (1 560) | `load_assets` 8C15231C (12 octets) |

Total : **8 fonctions prouvées, 6 772 octets** (code et pool, tailles de `mw_compare`), 2 near.
Aucune unité n'est complète : les trois en-têtes restent `@unit-partial`, mis à jour avec les
restes. `tools/run_proofs.sh` complet : 1 231 fichiers, 0 échec, 13 207 fonctions recompilées.
`python3 tools/check_proofs_symbols.py -v` : 0 contradiction.

## TObjEneMe1Canadin (4 prouvées)

- `state_flinch` 8C0943E8 (708 octets). Champs ajoutés : `velocity` +0x318, `flinch_return_phase`
  +0x394. Le meneur est relu une fois dans une locale (`l->charge_delay = 0; l->type_in_fighter |=
  1;`). Les deux zéros finaux en deux instructions (P8.1480).
- `init_enemy_params` 8C0909E4 (896 octets). Calqué sur `TObjEneMe3Shinowa::init_enemy_params`.
  `TObjMotion_set_motion` prend un `short` (pas d'`exts.w`). `new CanadinEffLight(this, 5)` (classe
  de 0x3C octets, constructeur 8C0CBD84). Slot 93 nommé `run_phase_v(phase, ev)`. Champs nommés :
  `motion_table` +0x110, `motion_list` +0x114, `variant_params` +0x36C, `wall_margin` +0x398,
  `node_positions[7]` +0x430, `dash_side` +0x494, `strafe_angle_step` +0x49C,
  `strafe_radial_speed` +0x4A8, `beam_target` +0x4AC.
- `v115` 8C091B34 (1 104 octets ; la taille 826 de functions.csv est trop courte : la fonction va
  jusqu'à 8C091F84). `pack_color` déplié par une copie inline. Il faut les `case 1: case 2:` vides
  pour la table de sauts, et un `switch (in_group)` avec chute de `case 0` dans `case 1`.
- `render` 8C094FCC (840 octets). Slot 12 à trois flottants (`is_in_view3`) appelé avec deux
  globales distinctes 8C2900F4 / 8C2900F8 (un tableau indexé donne `add #4`). Virtuelles 6 et 7 de
  `FadeAdditive` (`begin_draw`, `end_draw`). Test `phase != 10` d'abord.

**Near : `state_strafe` 8C093D80** (1 188 octets, 6 octets d'écart). Structure, registres
conservés et pile corrects ; restent trois temporaires du prologue (`r3/r7/r6` pour 0x49C, 0x48C,
0x490). Formes essayées : quatre ordres de locales, déclaration séparée de l'affectation (P8.1481),
paires de pile, ordre des paramètres de `point_history_push` (corrigé), `r >= 0` contre `r < 0`
(corrigé), cas intérieurs 1 puis 0 (corrigé). `tools/permute.py` : 3 001 essais, 6 octets.

Restent : `state_follow_target` 8C092138, `state_discharge_attack` 8C0927F4, `state_chase`
8C0931C0 (non tentées), et les near `find_alternate_target`, `state_strafe`.

## TBoss2DeRolLe (2 prouvées)

- `render_edit_mode` 8C14B7C8 (716 octets). Slot 11 nommé `is_in_view`. Champs : `texlist` +0x28,
  `model` +0x38, `motion_table`/`motion_list` +0x110/+0x114, `entry_param1..3` +0x370..+0x378,
  `node_points[6]` +0x418, `capture_points[2]` +0x508, `render_params` (4 flottants) +0x628, copié
  en bloc dans `derolle_render_fields`. Deux réglages : boucles `while` sur le champ
  `motion_frame` sans pointeur (P8.1485) et borne `m >= 17` (P8.1486). Ordre des écritures des
  globales de capture : `render_flags`, `capture_index`, `point_cursor`, `capture_matrices`,
  `matrix_cursor`, `capture_points_out`.
- `state_dive_away_resurface` 8C148EB0 (948 octets ; functions.csv donne 694). Champs : `dive_angle`
  +0x714, `dive_drift` +0x71C, `dive_side` +0x720, `dive_speed` +0x724, `sink_speed` +0x728. Ordre
  des cas 4, 2, 9, 0, puis 6/8, 5, 1/3/7 (comme les autres états). Pointeurs déclarés sans
  initialiseur (P8.1481) : un seul ordre sur cinq correspond.

Restent 18 manques (constructeur, 9 états, `render`, rendu et tâche du tunnel) et les 4 near connues.

## TBoss3VoloptP02 (2 prouvées)

- `state_rear_attack` 8C153BAC (832 octets ; functions.csv donne 634). Champs : `motion_state`
  +0xEC, `rear_volleys` +0x3B2 ; `behind_ids` passe en `unsigned short` (les preuves voisines
  restent MATCH). Slot 76 nommé `get_node_point`. Missile `new TObjVoloptMissile(this, &p, a,
  (unsigned short)id)` avec paramètre `unsigned long` (P8.1487). Locales de pile : `d` déclarée
  avant `p`. Limite `long n = seq == 16 ? 2 : 4;` (un `short` ajoute deux `exts.w`).
- `sub6x18_handler` 8C154AB8 (728 octets). Quatre locales `Vec3f` (la quatrième est remplie mais la
  casse utilise `&e->center`, comme l'image). Réglages : `0x10000u` (P8.1482), `i++, bit <<= 1` et
  compteur propre à la boucle de copie (P8.1483).

**Near : `load_assets` 8C15231C** (776 octets, 12 octets d'écart). Seconde boucle : indice x4
(`r14`) et nœud (`r12`) permutés. Formes essayées : locale de bloc `o` ou `parts[i]` direct,
`o` déclaré à six places, forme `new PartModel(o)` (constructeur = `node_point_table_init`, pire :
11 à 23 mots), six ordres de déclaration avec cette forme. `tools/permute.py` : 3 002 essais,
7 octets. Acquis : le second tableau 8C3217F4 (P8.1484) a fait passer l'écart de 140 à 6 mots.

Restent : `state_regenerate` 8C153EEC (lu, non écrit : chaîne du pool, `TFontSmallTask`, `_l_divs`),
`state_pillar_spiral`, `state_pillar_attack`, `state_cage_attack`, et la near `load_assets`.

## permute.py

Deux appels (`--jobs 2 --max-minutes 3`) : 8C093D80 (3 001 essais, 6 → 6 octets) et 8C15231C
(3 002 essais, 7 → 7 octets). Aucune correspondance, aucun `#pragma opt_*` retenu.

## Points à vérifier (agent principal)

1. Noms de globales posés par adresse, absents de `symbols/globals.csv` ou plus fins que lui :
   `derolle_edit_scale` 8C320B1C (Ghidra : `TBoss2DeRolLe_particle_range_table[4]`),
   `volopt_p02_rear_nodes` 8C32181C (Ghidra : `TBoss3VoloptP02_node_index_table` + 0x3C),
   `TBoss3VoloptP02_node_index_table_b` 8C3217F4, `online_view_far`/`online_view_near`
   8C2900F4/8C2900F8 (csv : `TObjEneRe7Berura_render_data_8C2900F4`), `light_state` 8C428D80 (csv :
   `light_direction f32[3]`, lu ici à +0x1C et +0x20), `canadin_glow_init` 8C2904F8,
   `canadin_sphere_defs` 8C30C3D4, `canadin_motion_table` 8C30C438, `canadin_variant_params` 8C30C3B8.
2. Signatures déduites de l'ordre d'évaluation (P8.821) : `point_history_push(h, p, float, unsigned
   long)` 8C0CBEA8, constructeur `TObjVoloptMissile(owner, Vec3f *, long, unsigned long)` 8C15A6F8,
   `TObjMotion_set_motion(e, short)` 8C01C838.
3. Tailles de `functions.csv` trop courtes pour 8C091B34 (826 → 1 104), 8C148EB0 (694 → 948),
   8C153BAC (634 → 832) : la fonction suivante commence plus loin.
4. Slots nommés dans les fichiers : Canadin 12 `is_in_view3`, 93 `run_phase_v` ; DeRolLe 11
   `is_in_view` ; Volopt 76 `get_node_point`.

## Auto-contrôle (graine 2026)

20 des 88 lignes `@sym` ajoutées, tirées par `random.seed(2026)`, relues contre l'image : chaque
adresse figure bien comme littéral du pool d'une des fonctions écrites. 15 noms sont identiques à
`symbols/`. 3 sont des variantes du même symbole : `malloc9` = `syMalloc_wrap` (nom repris de
`TBoss3VoloptP01.cpp`), `njTranslate` et `njScaleEx` (préfixe `r11.libninja.a.`). 2 sont des noms
de fichier sans ligne csv (`derolle_edit_scale`, `volopt_p02_rear_nodes`, déjà au point 1).
**Résultat : 20/20 conformes.**
