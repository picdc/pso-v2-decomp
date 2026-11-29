# Phase 84, lot 3 : TBoss1Dragon, TBoss2DeRolLe

Point d'étape : lot arrêté volontairement après six preuves et une quasi-correspondance, pour
économiser l'usage. Les grosses fonctions restantes (1 500 à 2 800 octets) sont listées plus bas.

Fichiers : `tests/mwshc/units/TBoss2DeRolLe.cpp`, `tests/mwshc/units/TBoss1Dragon.cpp`,
`docs/45-codegen-patterns.md` (P8.1540 à P8.1545). `tools/run_proofs.sh` complet : 1 273 fichiers,
0 échec, 13 519 fonctions recompilées. `check_proofs_symbols.py -v` : 0 contradiction.

| Unité | Avant | Après | Nouvelles (octets) | Near ajoutées |
|---|---|---|---|---|
| TBoss2DeRolLe | 78/96 | **84/96** | 6 (7 228) | aucune |
| TBoss1Dragon | 84/104 | 84/104 | 0 | 1 (8C065928, 169 octets d'écart) |

## TBoss2DeRolLe (6 prouvées)

Tailles réelles (fonction suivante) bien plus grandes que `functions.csv` : voir « Points à vérifier ».

- `state_spawn_photon_pads` 8C1496F8 (984 octets). Pointeurs `state_counter`, `state_counter_b`,
  `dive_drift` (+0x71C) en tête. Sous-état en `switch (*q)` (P8.1540 : c'est lui qui fait vider les
  pools). Aide inline `spawn_photon_pad(long *p)` dépliée deux fois, `new TBoss2PhotonPad` sous
  `#pragma inline_depth(2)` (P8.1541). Slot 102 (`show_parts`) pour le corps et les dix articulations.
- `state_pad_select` 8C146264 (1 120). Commandes de la manette de débogage (`control_pad[2]`) par
  couloir : `switch (lane_current)` puis chaîne de `else if` ; brouillard alterné du tunnel.
  Correspond du premier coup.
- `render` 8C14B374 (1 096). Slot 111 = `render_edit_mode` (vtable 8C279480 + 0x1C4). Couleurs de
  lumière en bloc `Float4` à `light_state` + 0x24, sauvées puis rendues. Points de segment = milieux
  de `node_points` (0+9, 9+11, puis 11+i et 12+i). Un seul réglage : ordre des locales `s` (échelle)
  puis `saved` puis `v` (P8.1462).
- `state_drop_ceiling_junk` 8C149264 (1 172). Cinq pointeurs de compteurs en tête (+0x700, +0x704,
  +0x708, +0x71C, +0x720) ; `switch (*p)` à six sous-états. Correspond du premier coup.
- `TObjBoss2Tunnel::render` 8C14CAD0 (1 188). Slot 2 de la vtable 8C279648. Texture animée par
  échange de `texaddr` de la première entrée de `boss2_common_texlist`. Correspond du premier coup.
- `state_dying` 8C14AAE0 (1 668). Slot 81 = `TObjEnemy_send_state_update` (8C012CFC). Chaîne
  "deldeath.adx" du pool à +0x2A7 (suite de celle de `load_assets`). Réglages : locales de pile
  déclarées `cp`, `v`, `w`, `saved` (P8.1462), boucle de recherche en `for` + `break` (P8.1543),
  trois compteurs `i`, `j`, `k` (P8.1544).

## TBoss1Dragon (0 prouvée, 1 near)

**Near : `load_assets` 8C065928** (1 424 octets, taille juste ; 169 octets d'écart). Restent deux
écarts de coloriage : indice et quadruple permutés (r13/r14) dans la première boucle des paramètres
de combat ; chaîne des clés du mouvement 13 en r1 au lieu de r3. Acquis : P8.1542 (clés par
`(k++)->`), P8.1545 (premier niveau de récursion à la main, `object_tree_clone` défini après la
fonction, ce qui ne change pas sa propre preuve), P8.1544 (`for (long i …)`), chaîne
`boss1_dragon_strings + 0x335`.

Formes essayées : `object_tree_count_nodes(root)` sous `inline_depth(2)` (r13/r14 inversés),
locales `n`/`root` en tête ou en bloc, ordre des écritures de capture (5 ordres : le meilleur est
`count, target, point`), base `keys + 41`, `&keys[41]`, `keys; k += 40; k++`, `k = k + 41`, second
pointeur `m` pour le mouvement 13, deux `k++` au lieu de `k += 2` (pire), un `long i` commun (trois
boucles en r11).

## permute.py

Un appel (`--jobs 2 --max-minutes 3`) sur 8C065928 : 2 505 essais, 169 → 169 octets. Aucun pragma
`opt_*` retenu. Un essai systématique maison sur 8C14AAE0 (81 attributions des compteurs de quatre
boucles) a donné 75 octets, puis P8.1543 a conclu à la main.

## Restes

- TBoss2DeRolLe : `state_intro` 8C145AF8 (lu : champs `laser_dir` +?, `target_point`,
  `target_dir`, `target_distance` à nommer ; njCnkMotionTranslate, njCalcPoint), `state_leap_lane3_to_lane1`,
  `state_ram_tunnel`, `state_swim_lanes`, `state_laser`, constructeur, `state_cross_lanes`,
  `TObjBoss2Tunnel::run_task`, et les 4 near de docs/182.
- TBoss1Dragon : 16 états non tentés (plus petits réels : `state_fly` 1 504, `state_flinch` 1 616,
  `state_walk` 1 716) et la near 8C065928.

## Points à vérifier (agent principal)

1. Tailles de `functions.csv` trop courtes : 8C1496F8 (722 → 984), 8C146264 (828 → 1 120),
   8C149264 (872 → 1 172), 8C14B374 (838 → 1 096), 8C14CAD0 (936 → 1 188), 8C14AAE0 (1 248 →
   1 668), 8C065928 (1 106 → 1 424).
2. Globales posées par adresse, absentes de `symbols/globals.csv` : `derolle_render_scale`
   8C320B10 (Ghidra : `TBoss2DeRolLe_particle_range_table[3]`), `boss2_tunnel_origin_8C320FD4` et
   `boss2_tunnel_clip_8C320FE0` (dans `TObjBoss2Tunnel_params`), `TBoss1Dragon_files` 8C308ABC
   (fiche BML), `boss1_dragon_clone_list` 8C47947C (2 mots + 4 flottants, Ghidra le coupe en deux),
   `boss1_dragon_clone_node_count` 8C479474.
3. Slots nommés : TObjEneDD 81 `send_state_update`, 111 `render_edit_mode` (DeRolLe le
   redéfinit) ; TObjBoss2Tunnel 1 `run_task`, 2 `render`.
4. Champ +0x71C (`dive_drift`) et +0x720 (`dive_side`) servent aussi d'abscisse et de vitesse dans
   `spawn_photon_pads` et `drop_ceiling_junk` (Ghidra : `swim_start_x`, `swim_start_z`) ; +0x714
   (`dive_angle`) sert d'angle d'oscillation dans `state_dying`.
5. Décalage `boss1_dragon_strings + 0x335` : forme déjà utilisée par `state_roar` (+0x34B).

## Auto-contrôle (graine 2026)

20 des 57 lignes `@sym` ajoutées, tirées par `random.seed(2026)` : les 20 adresses figurent comme
littéraux du pool d'une des fonctions écrites. 14 noms sont identiques à `symbols/` ; 3 sont des
variantes du même symbole (`TBoss2PhotonPad::__ct` = `TBoss2PhotonPad_ctor`, `njTranslate` et
`njAddVector` = `r11.libninja.a._…`) ; 3 sont des globales nouvelles (point 2). 0 erreur.
