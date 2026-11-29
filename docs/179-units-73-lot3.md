# Phase 76, lot 3 : TObjEneRe7Berura (fin, sans gain) ; TBoss3VoloptCore et TNpcPlayer (unités neuves)

**Bilan** : **+71 fonctions** prouvées, aucune unité complétée. TObjEneRe7Berura reste à 40/42,
TBoss3VoloptCore passe de 6/67 à 48/67, TNpcPlayer de 3/67 à 32/67. Patterns P8.940 à P8.945
(docs/45). `run_proofs.sh` complet : 0 échec ; `check_proofs_symbols.py -v` : 0 contradiction.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| TObjEneRe7Berura | 40/42 | 0 | 40/42 | `tests/mwshc/units/TObjEneRe7Berura.cpp` (inchangé, 2 `near`) |
| TBoss3VoloptCore (neuve) | 6/67 | +42 | 48/67 | `tests/mwshc/units/TBoss3VoloptCore.cpp` (nouveau, 8 `near`) |
| TNpcPlayer (neuve) | 3/67 | +29 | 32/67 | `tests/mwshc/units/TNpcPlayer.cpp` (nouveau, 4 `near`) |

Les souches déjà prouvées dans families_p8/p9/p12.cpp ne sont pas recopiées (8C138714, 8C138978,
8C13A7FC, 8C13AD80, 8C13B024, 8C13C338 ; 8C10EA24, 8C10EA28, 8C110D44).

## TObjEneRe7Berura (8C0D1594-8C0D45B4)

Aucun gain. `load_assets` 8C0D1594 : l'image laisse `bra ; nop` à l'entrée de la boucle des bras.
Formes essayées en plus de la phase 75 : initialisation des bras dans une aide `static inline`,
boucle des bras dans une aide `static inline`, boucle `goto test; do { … } while (i < 2)`. Les trois
donnent exactement le même code (écriture `fmov fr0,@r1` dans le délai). `state_launch_punches`
8C0D30A0 : non repris (3 000 essais de `permute.py` en phase 75). Les deux restent `near`.

## TBoss3VoloptCore (8C1383A0-8C13C338)

L'unité contient la tâche principale `TBoss3Volopt` (vtable 8C278604, 0x424 octets), les aides
libres du combat et le noyau `TBoss3VoloptCore` (vtable 8C278770, 0x3F0 octets).

Prouvées (42) : TBoss3Volopt `load_assets`, `release_assets`, `run_task`, `dispatch_phase`,
`reposition_players`, `start_phase1`, `state_phase2` ; aides `volopt_monitors_all_idle`,
`volopt_p02_is_in_phase0`, `volopt_all_monitors_destroyed`, `volopt_get_dead_flag`,
`local_player_hold_and_lock_ui`, `local_player_release_hold_and_unlock_ui`,
`volopt_core_get_active/set_active`, `sub6x15_handler`, `send_set_entity_position_6x17`,
`sub6x17_handler`, `volopt_is_dead`, `volopt_start_vibration`,
`volopt_set_defeat_flag_and_spawn_groups`, `sub6x85_handler`, `volopt_pick_random_player_id` ;
noyau `init`, destructeur, `create`, `volopt_phase1_load_battle_params`, `run_task`,
`dispatch_phase`, `render`, `state_flinch`, `state_dying`, `state_idle`, `ram_hit_players`,
`state_enter_ring`, `volopt_core_sector_facing_angle`, `volopt_core_place_on_ring`, `on_6x15`,
`pick_next_monitor_sector`, `volopt_core_damage_on_monitor_loss`, `volopt_core_request_travel`,
`TBoss3VoloptCore_spawn`.

Formes réglées :

- `#pragma auto_inline off` et `inline_depth(2)` en tête (comme P01/P02) : sinon
  `volopt_core_set_active` est déplié dans le destructeur.
- Booléens matérialisés (`subc`) par des aides inline : `is_destroyed()` de P01 (`(f & 0x40000) ? 1 :
  0`), `is_in_phase0()` de P02 (`phase == 0`, `movt`).
- `run_task` : `return;` après le gel (P8.942) ; `if (cooldown > 0) flags &= ~0x200; else on_dead();`.
- `switch (phase_entered)` avec `case -1: break;` (et `case 2: break;`) (P8.941) ; cas `-1` avec du code
  écrit en dernier (P8.364).
- Caméra : lignes de `volopt_camera_view1/2` en globales séparées (P8.943) ;
  `mp = cage ? id29 : id28` en `if/else`.
- Paquet 6x15 : `action` est un `short` (+4), `a3` un `u16` (+6), `a4`/`a5` en +8/+10.
- `is_in_view(400.0f, 40.0f)` (même ordre que Hiraisin/Monitor).
- `load_assets` : `if (ult)` d'abord, chaque branche range `boss3_volopt_model` ; `BmlEntry.object` en +8.

Gardées en `near` (8) :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C1383A0 | ctor TBoss3Volopt | 7 octets (r0/r3 de la copie du centre) | copie de structure, champ par champ (pire) |
| 8C1384B4 | dtor TBoss3Volopt | 18 octets (registres des adresses) | ordre de l'export |
| 8C13A18C | `volopt_shuffle_monitor_order` | 79 octets (registres) | ordres des locales, `1 >= n`, compteur distinct ; `permute.py` 3 000 essais : 25 octets |
| 8C13A6A0 | `sub6x16_handler` | 3 octets (cmd en r13) | `n` long/short/cast, déclarations ; `permute.py` 3 000 essais : 3 octets |
| 8C13A854 | `sub6x84_handler` | 4 octets (même écart) | — |
| 8C13A90C | `volopt_collect_floor_players` | 15 octets (registres floor/n) | quatre ordres |
| 8C13AA00 | `volopt_pick_highest_hp_player_id` | 15 octets (registres) | `long best`, ordre des affectations |
| 8C13B8C8 | `volopt_core_sector_slot` | `and` littéral 0xFFFF contre `extu.w` | `unsigned`, `% 0x10000`, cast |

Non tentées (11) : `phase1_think` 8C138A4C, `phase2_think` 8C138F2C, `state_phase1_intro` 8C1397E4,
`state_phase1` 8C139978, `phase2_intro` 8C139C00, `spawn_parts` 8C139EBC, `volopt_reposition_player`
8C13A3A8, `state_ram_player` 8C13B130, `state_orbit_monitors` 8C13BA30, `state_face_center`
8C13BCB8, `state_travel_ring` 8C13BF94.

## TNpcPlayer (8C10C220-8C11133C)

Prouvées (29) : commandes 6x69 (`quest_npc_create_6x69`, `_pk_`, `_at_`, `_at_with_id_`,
`_at_pk_`, `quest_npc_stop_6x69`, `quest_npc_play_6x69`) ; `reset_frame_flags`,
`npc_is_far_from_anchor`, `find_nearby_enemies`, `check_target_in_range`, `refresh_player`,
`npc_leader_ctrl_dtor`, `npc_ctrl_has_line_of_sight`, `npc_raycast_wall`, `set_state`,
`say_ai_line`, `npc_players_send_warp`, `send_walk_6x40`, `send_run_6x42`, `snap_to_leader`,
`npc_ctrl_player_is_moving`, `npc_players_warp_along`, `npc_players_say_room_line`, destructeur,
`update`, `update_8C10EA2C`, `try_heal`, `npc_players_say_destroy_event_line`.

Formes réglées :

- Paquet 6x69 : aide `pkt6x69_init` (cmd, taille, a, client = 0xFFFF, mode, b) puis le client réel.
- Paquets 6x40/6x42/6x3E : constructeurs inline emboîtés `0x1A` puis `0x3D` puis le type (P8.940),
  sous `#pragma inline_depth(4)`.
- `player_type == 3` par une aide inline (`movt`) ; minuteur `ai_timer_done()` booléen inline.
- `switch (snapped) { case 0: …; case 1: break; }` (chaîne `tst ; cmp/eq #1`).
- `try_heal` : `switch (k)`, `use_tool(n, k)` (P8.944), `cast_technique(n, 15/16/17)`,
  `set_state` déplié sans le test `busy` (`set_state_now`).
- `snap_to_leader` : décalage lu par son propre littéral 8C31B52C (P8.943).

Gardées en `near` (4) :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C11133C | `send_attack` | 2 octets (`cmp/eq r1,r0`) | ordre des opérandes, locale ; `permute.py` 3 000 essais : 2 octets |
| 8C10EE24 | `evaluate_hp` | 16 octets (registres) | ordres des locales ; `permute.py` : MATCH sous `#pragma opt_propagation off` (copies des opérandes de `last >= hp`) : ne compte pas ; aide inline et `hp <= last` sans gain |
| 8C111048 | `npc_players_send_stop_at_6x3E` | 183 octets (0x5F8 hissé, drapeau calculé avant) | non poursuivi |
| 8C110E3C | `set_mode` | table 0..8 + test de 16 (P8.945) | cinq formes de `switch` |

Non tentées (31) : constructeurs 8C10C220/8C10C53C, `run_task` 8C10C8C0, `decide_mode`, les
fonctions de navigation et de chemin (8C10D090 à 8C10E1E8, 8C10F148 à 8C110580),
`check_heal_option`, `npc_ctrl_update_low_hp_flags`, `create_collider`, `sub6x69_handler`,
`TNpcPlayerCtrl` ctor/dtor, `use_tool`, `cast_technique`, `choose_attack`, `watch_*`.

## permute.py

Quatre lancements (`--jobs 2 --max-minutes 3`, ~3 000 essais chacun) : 8C13A18C (80 → 25 octets,
variante non naturelle), 8C13A6A0 (3 octets, sans gain), 8C11133C (2 octets, sans gain), 8C10EE24
(MATCH sous `#pragma opt_propagation off`, ne compte pas ; la forme ordinaire n'a pas été trouvée).

## Points à vérifier

- Plusieurs fonctions nommées `TNpcPlayer_*` reçoivent un contrôleur (`NpcCtrl` : client +0x8A,
  joueur +0x94, drapeaux +0x8C/+0x90, dernier PV +0x88) et non le PNJ : `find_nearby_enemies`,
  `check_target_in_range`, `refresh_player`, `evaluate_hp` (P4.29 : renommage `npc_ctrl_*` à étudier).
- Prototypes : `quest_npc_stop_6x69` / `quest_npc_play_6x69` prennent un argument (champ +4) ;
  `TNpcPlayer_cast_technique` reçoit un second argument (15, 16, 17) ; `TNpcPlayer_use_tool(n, k)` ;
  `volopt_core_set_active` reçoit `&center` ; `volopt_get_dead_flag` est appelée avec `this` en r4.
- Types : `volopt_monitor_order` et `volopt_monitor_flags` sont signés (`exts.b`) ;
  `volopt_camera_view1/2` (globals.csv f32[2][3]) sont lus comme deux vecteurs séparés.
- `@sym` nouveaux : `__vt__16TBoss3VoloptCore` 8C278770, `__vt__10TNpcPlayer` 8C275078,
  `volopt_strings` 8C31EBE0 (base des chaînes, `+0x440` = "vol_opt1.adx"), `npc_leader_offset`
  8C31B52C (= `npc_detour_point_table[1]`), `volopt_camera_dir1/2` 8C4EA6B8/8C4EA6D0,
  `volopt_core_motions` 8C31F040, `TBoss3VoloptCore_collision_spheres` 8C31F0AC,
  `volopt_core_variant` 8C31F090, `volopt_bml_files(_ap)` 8C31EA38/8C31EAF8,
  `TBoss3VoloptCore_name` 8C31F0D8, `TBoss3Volopt_name` 8C31EB9C.
- Le second constructeur de TBoss3VoloptCore (`TBoss3VoloptCore_spawn`) prend `(parent, u16, u16)`.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 71 nouvelles, relues contre `mw_compare.py` et `symbols/functions.csv` :
20/20 en MATCH et de nom cohérent (8C10CECC, 8C10DEA0, 8C10E98C, 8C10EC88, 8C10F054, 8C11095C,
8C110FAC, 8C111130, 8C1111C8, 8C138560, 8C139744, 8C139DE0, 8C13A054, 8C13A390, 8C13A520,
8C13A7C4, 8C13AD84, 8C13B414, 8C13B558, 8C13B5DC).

## Usage

Environ 230 appels d'outils.
