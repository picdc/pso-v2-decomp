# Phase 74, lot 3 : TOMine (reprise) ; TObjEneRe7Berura et TBoss4Type1 (unités neuves)

**Bilan** : **+61 fonctions** prouvées, aucune unité complétée. TOMine 66/69 (inchangé),
TObjEneRe7Berura 6/42 → 36/42, TBoss4Type1 11/52 → 42/52. Patterns P8.780 à P8.788 ; P8.722 levé ;
P7.24, P8.706, P8.707, P8.30 (ordre des locales), P4.35, P3.9 (`inline_depth(2)`) confirmés.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| TOMine (reprise) | 66/69 | 0 | 66/69 | `tests/mwshc/units/TOMine.cpp` (note de la quasi-correspondance) |
| TObjEneRe7Berura (neuve) | 6/42 | +30 | 36/42 | `tests/mwshc/units/TObjEneRe7Berura.cpp` (nouveau, `@unit-partial`) |
| TBoss4Type1 (neuve) | 11/52 | +31 | 42/52 | `tests/mwshc/units/TBoss4Type1.cpp` (nouveau, `@unit-partial`) |

Les fonctions déjà prouvées ailleurs (création, slots vides, `on_hit` de TBoss4Type1, rendu
8C1B41C8) ne sont pas recopiées.

## TOMine

Effort borné (~15 appels). Aucune des trois impasses n'est levée.

- `update_armed` 8C0FD6F8 (13 octets) : `permute.py` correspond en 141 essais, mais seulement sous
  `#pragma opt_common_subs off` (le pragma seul suffit ; `opt_dead_code` seul : non). Ne compte pas
  (P8.326). Formes ordinaires essayées sans gain : `*y = *y + (…)`, copie locale `c = *y`, pointeur
  `float *s = &spawn_pos.y`, `c = pos.y` sans pointeur, différence en locale, constante 25 en locale
  (`float k`), aides inline (`approach(c, t)` par valeur, par pointeur, par référence, `rise_top(s)`).
  P8.788.
- Constructeur de TOMineTrap 8C0FE010 (116 octets) : non retenté (2 958 essais de `permute.py` en
  phase 73).
- `TOMineTrap::run_task` 8C0FE70C (1 004 octets) : non tentée (gain d'une fonction pour un coût élevé).

## TObjEneRe7Berura (8C0D1594-8C0D45B4)

Berura (vtable 8C272448, base TObjEneDD_ST, 0x4AC octets). Modèle : `units/TObjEneDf2Bringer.cpp`.
Membres : fondus couleur +0x3F4 et +0x418 (`ColorFade`, vptr +0x14), fondu alpha +0x464
(`CameraFade`), poing actif +0x410, poing lancé +0x414, drapeaux des poings +0x434, positions
+0x43C, particules +0x454, traces d'attaque +0x45C, compteurs +0x480..+0x4A8.

Prouvées (30) : `release_assets`, constructeur, `init_enemy_params`, destructeur, `run_task`,
`on_hit`, `update_center_point`, `update_collision_spheres`, `pick_target_ahead`,
`berura_punch_node_matrices_build`, `berura_punch_draw_object_tree`, `berura_punch_draw_model`,
`turn_toward_step`, `clear_punch_flag2`, `destroy_punches`, `use_punch_battle_params`,
`use_body_battle_params`, `run_phase`, états `start`, `appear`, `awaken`, `idle`, `wait`, `spin`,
`turn`, `flinch`, `dying`, `node_callback_fists`, `node_callback`, `render_edit_mode`.

Formes réglées :

- Les indices des fiches de combat sont des tableaux de deux entrées (8C290D3C, 8C290D44, 8C290D4C) :
  le corps prend `[0]`, les poings `[1]` (la lecture de Ghidra `bp_attack[1]` est fausse).
- `release_assets` : appels explicites `motion_point_table_dtor(p, 1)` et `strip_uv_table_destroy(p,
  1)` (pas de `delete`, pas de test nul) ; globales distinctes par adresse littérale (P8.784).
- `on_hit` : `if ((state_flags & 4) || max_hp / 5 > prev_hp - current_hp) clear; else if (phase !=
  10) set_phase(10);` (bloc `clear` en premier dans l'image).
- `turn_toward_step` : cible `long` (pas `unsigned short` : pas d'`extu.w` au stockage).
- `update_center_point` : composantes une à une, puis `effect_pos = center` (copie entière).
- États : `switch` à cas 0, 3, 4, 5 (cas vides compris), ordre des blocs 4, 3, 0, 5 ; pas d'état
  interne en `switch` (P8.785) ; garde `flinch_if_confused()` inline (P7.24) ; pointeurs locaux
  vers les compteurs dans l'ordre des registres (r12..r14).
- `run_phase` : `case 3:` avant `case 2:` et `case 8:` avant `case 4:` (ordre des blocs de l'image).
- `state_awaken` : octets de couleur par `((c >> 24) & 0xFF) + 0x20` en `long`, borne `>= 0xFF`.
- `state_spin` : `long a = *speed > 0x100 ? 0x100 : *speed;` (`bf ; bra ; nop`).
- `berura_punch_draw_object_tree` : deux niveaux écrits et `#pragma auto_inline off` (P8.782).
- `render_edit_mode` : pointeurs sur les champs `f_0004` et `motion` (P8.780).
- `pick_target_ahead` : `float cone = njCos(0xAAA)` gardé sur la pile ; `s * d.x + c * d.z > cone`.

Non tentées (6) : `load_assets` 8C0D1594 (726 octets), `berura_punch_node_matrices_rec` 8C0D2158
(240, matrices Ninja), `state_approach` 8C0D2C58 (804), `state_launch_punches` 8C0D30A0 (992),
`state_slap` 8C0D3584 (862), `render` 8C0D40C4 (900).

## TBoss4Type1 (8C1B3B48-8C1B6B90)

Première forme de Dark Falz (0x49C octets). Modèle : `units/TBoss4Type2.cpp`. Table d'états
8C332314 (11 entrées de 44 octets), table d'animation 8C332594 (lignes de 0x20 : mode, suivante, six
mouvements). Actions envoyées par `send_dark_falz_actions` : action sur 4 bits, poste courant et
suivant (bits 4 et 6), orientation courante et suivante (bits 8 et 10, deux bits chacun), case
(bits 12 et 16).

Prouvées (31) : destructeur, `on_death`, `run_task`, `draw_body`, `advance_anim_frame`,
`scroll_textures`, `set_action`, `update_part_colliders`, `recv_actions_6x19`,
`pick_next_slot_and_kind`, `cell_to_position`, `pick_target_position`, `send_action_choice`,
`update_body_effects`, `enter_appear`, `host_appear`, `host_wait_next`, `enter_move_stand_pos`,
`host_move_stand_pos`, `enter_dead`, `update_dead`, `enter_haki_loop`, `update_spawn_uro`,
`update_paku_loop`, `enter_haki_end`, `host_haki_end`, `update_haki_end`, `enter_beam`,
`host_beam`, `enter_tenchu`, `host_tenchu`.

Formes réglées :

- `set_action` et `send_action_choice` en `inline` explicite, `#pragma inline_depth(2)` et
  `#pragma auto_inline off` en tête (P8.783).
- `send_action_choice` : lecture des deux compteurs d'Uro de Dark Falz par une structure (P8.781) ;
  `if (spawned - killed <= 12 - uro_max) send(5); else send(6);`.
- `recv_actions_6x19` : `if (prev_stand_facing > 2 || stand_facing > 2) return;`.
- `host_wait_next` : `if (entity_flags & 0x800) send(4); else …` ; locales `kind` puis `slot` (ordre
  des places de pile).
- `pick_next_slot_and_kind` : `if (s >= 4) s -= 4;`, chaîne `r <= 0.1f` / `r <= 0.90000004f`
  (P8.786).
- `enter_haki_loop` : `push_points[5] = haki_params[stand_facing]` (P8.784) ;
  `state_timer = action_id == 5 ? 300 : 150` en `if`/`else` (Ghidra montre deux écritures).
- `update_part_colliders` : copie `q = p` puis rotation dans `p`, `s->local = p`.
- `choose_attack` (near) : le cas par défaut envoie la constante 10.

Gardées en `near` (6) :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C1B4324 | `draw_model` | 103 à 332 octets | `switch` (2, 3, 4 / 5 / défaut), indice `i - 2` en locale, tableau 2D `[anim][i + 2]`, pointeurs sur champ (P8.780 : base sortie de la boucle) |
| 8C1B4E78 | `add_radar_markers` | 46 octets | copie de `pos` puis `+=`, composantes explicites (363), `i` déclaré avant `r`, `for (i = 0, r = 37; …)` ; `permute.py` 3 000 essais sans gain |
| 8C1B5074 | `choose_attack` | 4 octets (permute) / 306 | `switch` ou `if (a == 8 \|\| a == 9)`, `long a` en tête, copie `k = a` ; `permute.py` 4 octets avec `unsigned char` |
| 8C1B53A8 | `adjust_camera_near_points` | 66 octets (fr14/fr15) | ordre des locales flottantes ; `permute.py` 3 000 essais : 66 |
| 8C1B56AC | `update_appear` | 4 octets | P8.787 (cinq formes, `permute.py` 3 000 essais) |
| 8C1B5A54 | `update_move_stand_pos` | 42 octets | P8.787 ; et l'image calcule l'angle d'arrivée avant celui de départ (argument évalué de droite à gauche, non retenté) |

Non tentées (4) : constructeur 8C1B3BAC (764), `push_players_from_points` 8C1B46CC (696),
`update_ra_techniques` 8C1B64D8 (434), `update_tenchu_furu` 8C1B67EC (716).

## Patterns versés dans docs/45

- **P8.780** champ d'une table indexée : pointeur sur le champ du premier élément (lève P8.722).
- **P8.781** différence de deux champs d'un objet : membres d'une structure.
- **P8.782** fonction récursive dépliée d'un niveau et appelée ailleurs : deux niveaux écrits +
  `auto_inline off`.
- **P8.783** méthode appelée avant sa définition, dépliée après : `inline`, `inline_depth(2)`,
  `auto_inline off`.
- **P8.784** élément d'un bloc global par adresse littérale ; élément d'un tableau de paires.
- **P8.785** pas d'état à un ou deux cas : `switch`.
- **P8.786** constante flottante à un ulp : littéral exact.
- **P8.787** fondu cosinus : `fmul` et `add` permutés (observé).
- **P8.788** quasi-correspondances du lot (observé).
- P8.722 : note de résolution ajoutée. Lignes d'index : neuf, après celle de P8.723.

## tools/permute.py

| Adresse | Résultat |
|---|---|
| 8C0FD6F8 `TOMine::update_armed` | MATCH en 141 essais sous `#pragma opt_common_subs off` (ne compte pas) |
| 8C1B56AC `update_appear` | 4 octets, 3 002 essais |
| 8C1B5074 `choose_attack` | 306 → 4 octets, 3 001 essais (variante non naturelle, non retenue) |
| 8C1B4E78 `add_radar_markers` | 46 octets, 3 002 essais |
| 8C1B53A8 `adjust_camera_near_points` | 66 octets, 3 000 essais |

## Points à vérifier

- `@sym` nouveaux, absents de `globals.csv` ou en désaccord : `berura_strip_uv` 8C480868,
  `berura_punch_node_first` 8C48086C, `berura_punch_node_last` 8C480870 (dans le bloc
  `berura_punch_work` 8C48085C), `berura_spheres` 8C3128AC, `berura_motions` 8C312914,
  `berura_variant_params` 8C312890, `TObjEneRe7Berura_name` 8C312994, `berura_shadow_size` 8C3129A8.
  `boss4_type1_haki_param_a/b` (8C3327B4/B8 dans `globals.csv`) sont `boss4_type1_push_points[5]`
  (base 8C33278C + 40) : à fusionner. `berura_bp_*_index` sont des tableaux de deux entrées.
- `TBoss4Type1::draw_model` montre que la liste de nœuds +0x42C est indexée `i - 2` (parties 2 à 4) et
  que la partie 5 utilise `node_effects` +0x480.
- P8.722 levé : retenter `TObjEneDf2Bringer_render_edit_mode` 8C0F74F4 avec la forme P8.780 (fichier
  d'un autre lot, non touché).
- `TObjEneRe7Berura::state_dying` appelle directement `stop__21TObjEneRe7BeruraPunchFv` 8C0F41C0
  (déjà prouvée dans `units/TObjEneRe7BeruraPunch.cpp`) : classe des poings déclarée a minima.
- `symbols/proofs.csv` non mis à jour (consigne).

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 61 prouvées (`random.seed(2026)`), relues contre `mw_compare.py` et
`symbols/functions.csv` : 20/20 MATCH, 20/20 noms cohérents avec `functions.csv` (8C0D2000, 8C0D2740,
8C1B40B0, 8C1B6368, 8C1B4D24, 8C1B6170, 8C0D1FB0, 8C0D247C, 8C1B4AB0, 8C1B4C40, 8C1B44F0, 8C0D3E18,
8C1B45F0, 8C1B5CC8, 8C1B5864, 8C1B408C, 8C1B49D8, 8C0D4080, 8C0D24AC, 8C0D1984).

Contrôles finaux : `tools/run_proofs.sh` complet depuis le worktree : 1 200 fichiers, 0 échec
(11 054 fonctions recompilées) ; `tools/check_proofs_symbols.py -v` : 0 contradiction.
