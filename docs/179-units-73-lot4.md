# Phase 76, lot 4 : TObjEneMe3Shinowa et TPlayerBattleCtrl

Deux unités neuves (spec `specs/075-units-90/`, consigne `docs/agents/common.txt`, brief du lot 4).
Compilateur `r3ide`, `-O4`. Plage de patterns : P8.960 à P8.979 (sept pris : P8.960 à P8.966).
Les deux unités restent `@unit-partial`.

## Bilan

| Unité | Avant | Après | Fichier | État |
|---|---|---|---|---|
| `TObjEneMe3Shinowa` (8C0D46F4-8C0D8E14) | 20/78 | 72/78 | `tests/mwshc/units/TObjEneMe3Shinowa.cpp` (52 fonctions) | `@unit-partial` |
| `TPlayerBattleCtrl` (8C24CF9C-8C25016C) | 11/72 | 53/72 | `tests/mwshc/units/TPlayerBattleCtrl.cpp` (42 fonctions, 1 `// near`) | `@unit-partial` |

Total : 94 fonctions nouvelles prouvées, une `@confirms` par adresse. Aucune fonction déjà prouvée
n'est recopiée. `tools/run_proofs.sh` : 1 211 fichiers, 0 échec, 0 erreur (11 440 fonctions
recompilées dans ce worktree). `check_proofs_symbols.py -v` : 0 contradiction. `symbols/proofs.csv`
n'est pas mis à jour (agent principal).

## TObjEneMe3Shinowa (+52)

Trois classes : base `TObjEneMe3Shinowa` (vtable 8C272A00, 124 slots, 0x448 octets, constructeur
inline), `TObjEneMe3ShinowaReal` (8C272808, 0x450) et `TObjEneMe3ShinowaMirage` (8C272610, 0x45C).

Prouvées. Base : `release_assets` 8C0D4B30, `set_motion_speed` 8C0D4BC0, `init_enemy_params`
8C0D4BE0, destructeur 8C0D4DD4, `run_task` 8C0D4E94, `on_hit` 8C0D4F38,
`update_collision_spheres` 8C0D4FB4, `probe_collision` 8C0D4FE4, `check_attack_hit` 8C0D507C,
`draw_shadow` 8C0D5160, `can_leap_attack` 8C0D519C, `begin_draw_model` 8C0D5224, `end_draw_model`
8C0D5264, `update_attack_traces` 8C0D52A8, `update_collisions` 8C0D5370, `init_variant` 8C0D53AC,
`run_phase` 8C0D5410, `state_start` 8C0D557C, `state_appear` 8C0D56C8, `state_idle` 8C0D5788,
`state_approach` 8C0D5DD4, `state_lunge` 8C0D6674, `state_cast_support` 8C0D7238, `state_land`
8C0D73C0, `state_fade_out_to_spawn` 8C0D748C, `state_flinch` 8C0D7594, `state_dying` 8C0D7688,
`node_capture_callback` 8C0D78C0, `render` 8C0D78F4, `update_edit_mode` 8C0D7AF8.
Real : constructeur 8C0D7F50, `on_death` 8C0D8078, `on_hit` 8C0D80A8, `split_on_hit` 8C0D810C,
`get_or_create_mirage` 8C0D8148, `end_attack` 8C0D81BC, `spawn_mirages` 8C0D822C,
`fill_mirage_slots` 8C0D8268, `state_split_mirages` 8C0D82FC, `state_toggle_fade` 8C0D85F8.
Mirage : `create` 8C0D8890, constructeur 8C0D88E8, `run_task` 8C0D8AC8, `on_hit` 8C0D8BB8,
`end_attack` 8C0D8BF0, `sync_target_from_real` 8C0D8C00, `shinowa_mirage_start_phase` 8C0D8D44,
`set_mirage_flag` 8C0D8D50, `clear_mirage_flag` 8C0D8D74, `begin_draw_model` 8C0D8D98,
`end_draw_model` 8C0D8DD8, `state_vanish` 8C0D8E14.

Faits établis :

- `#pragma inline_depth(2)` en tête : `split_on_hit` → `fill_mirage_slots` dépliés dans
  `state_toggle_fade`, `get_or_create_mirage` appelé (P8.962).
- Trois globales séparées pour les tables de points de mouvement (8C4808D8, DC, E0), libérées dans
  l'ordre DC, D8, E0 (P8.784).
- 8C4808B0 est un texlist `{textures, count}` : `texlist = &TObjEneMe3Shinowa_variants` pour la
  variante rare (`entry_param2 >= 1.0f`, prédicat `subc`), `delete[] textures` à la libération.
- 8C4808A4 (nommé `TObjEneMe3Shinowa_motions` par Ghidra) est la table des fiches de mouvement
  (`battle_param_get_movement_data`) : vitesses `f[0]`/`f[1]`/`f[2]`, niveau de technique +0x18,
  durée d'incantation +0x1C, maintien +0x20.
- `run_phase` : table de sauts, bloc du cas 11 (`state_land`) placé entre 8 et 9 (P8.867).
- `probe_collision` : sphère 0x2C octets (`pos` +0x1C), copie de structure depuis 8C312ACC ; ordre
  `half`, `saved_angle`, `s`, `saved_flags` (P8.406).
- `can_leap_attack` : trois drapeaux explicites `r`, `in_range`, `far` (registres r14, r3, r5).
- `state_approach` : prédicat `can_lunge` à retours anticipés (P8.960).
- `get_or_create_mirage` : prototype `create(Real *, short, long)` (P8.963).
- `state_split_mirages` : `for (j = i = 0; …)` (P8.961).
- `sync_target_from_real` : angles copiés par structure `Angle3` (+0x60).
- `state_dying` : `case 3: break;` en tête du `switch` ; locales `Vec3f` de bloc.

Restent non écrites (taille) : `load_assets` 8C0D46F4 (850), `state_jump` 8C0D593C (908),
`state_slash` 8C0D6028 (1174), `state_back_hop` 8C0D690C (744), `state_orbit_target` 8C0D6D04
(1018), `render_edit_mode` 8C0D7B70 (712).

## TPlayerBattleCtrl (+42)

Prouvées : `battle_clear_hit_list` 8C24D4FC, `TObjHotEyeLine::render` 8C24D1DC,
`find_ground_point` 8C24D254, `THotEyeLineCtrl::run_task` 8C24D578, `THotEyeLineCtrl::render`
8C24D678, `battle_get_player_6x78_timer` 8C24D718, `sub6x78_handler` 8C24D734, `battle_send_6x78`
8C24D780, `THotEyeLineHitLight` constructeur 8C24D878 et `run_task` 8C24D8F0, `TPlayerBattleCtrl`
constructeur 8C24D96C, destructeur 8C24DA24, `run_task` 8C24DAC0, `dispatch_state` 8C24DB04,
`state_start_round` 8C24DB9C, `state_leave` 8C24E760, `battle_hold_player_and_lock_windows`
8C24E7C4, `battle_release_player_and_unlock_windows` 8C24E854, `send_battle_mode_data_6x7D`
8C24EBDC, `player_battle_system_init` 8C24EE24, constructeur `BattlePlayerBackup` 8C24EEB0,
`player_battle_system_release` 8C24EF34, `TPlayerBattleCtrl_create` 8C24EF48, `state_reset_stage`
8C24EFC0, `battle_restore_players_cb` 8C24F090, `battle_reset_stage_fade_cb` 8C24F0AC,
`sub6x7D_handler` 8C24F0C0, `sub6x7F_handler` 8C24F1D0, `battle_play_announce_adx` 8C24F538,
`TDelayedBgm::run_task` 8C24F5A0, `battle_respawn_players_at_sets` 8C24FAE4,
`battle_destroy_dead_spots` 8C24FB54, `battle_clear_ready_flags` 8C24FBAC,
`send_battle_mode_player_6x7D` 8C24FBC8, `battle_all_players_ready` 8C24FBF4,
`battle_send_final_score` 8C24FC34, `all_players_ready` 8C24FD74, `reset_ready_count` 8C24FD9C,
`battle_scores_none_flagged` 8C250048, `battle_win_pfx_ready` 8C25009C, `battle_ctrl_is_active`
8C2500FC, `battle_find_player_in_event` 8C250120.

Faits établis :

- Sortie d'état commune (`state_entered != -1` → -1 puis `dispatch_state`) : aide inline
  `leave_state()` dans `run_task` et le destructeur. Les états à entrée unique s'écrivent
  `switch (state_entered) { case -1: break; case 0: … }`.
- Le destructeur ferme `window_menu` quand `window_duel_result` est non nul (bogue d'origine gardé).
- `BattlePlayerBackup` (0x42C) = en-tête de 0xC octets + `CharData` (modèle de
  `units/TAdVmuSaveCheck.cpp`) + un mot ; tableau de 12 par `new[]` (`__construct_new_array`, sans
  destructeur). Il faut `inline_depth(2)` pour déplier `clear_entries` puis `clear` ; le fichier
  revient à `inline_depth(1)` ensuite (P8.962).
- `battle_destroy_dead_spots` : P8.964 (`auto_inline off` local).
- `battle_win_pfx_ready` déplie `battle_scores_none_flagged` (définie avant) :
  `return none_flagged() ? 0 : battle_win_pfx_enabled;`.
- `sub6x78_handler` : P8.965 ; minuteries bornées par `!(id >= 12)`.
- `THotEyeLineCtrl::run_task` : troisième boucle avec son propre compteur `long k` (P8.863) ; boucle
  vide `for (j = 0; j <= d; j++) ;` gardée par le compilateur.

Quasi-correspondance gardée (`// near`) : `hot_eye_line_record_target` 8C24D6DC (P8.966, formes
essayées dans le pattern ; `permute.py` 3 minutes : 31 → 20 octets, rien de repris).

Restent non écrites (taille ou temps) : `TObjHotEyeLine::run_task` 8C24CFF4 (390), `update`
8C24D2AC (502), `battle_target_chain_returns_to` 8C24D7A8 (200), `state_announce` 8C24DBC4 (600),
`state_playing` 8C24DEAC (252), `state_result` 8C24DFE0 (1476), `battle_rules_apply_quest_rules`
8C24E8E0 (596), `battle_has_enough_opponents` 8C24EC08 (136), `state_hold_message` 8C24ECA8 (322),
`battle_compute_rankings` 8C24F1F8 (478), `battle_record_result_in_char_file` 8C24F3F8 (272),
`battle_start_round` 8C24F5C8 (364), `mode_init` 8C24F77C (306), `battle_clear_stage_objects`
8C24F908 (244), `battle_send_shuffled_order_6x7D` 8C24FA40 (144), `battle_send_score_6x7D`
8C24FC54 (248), `battle_show_score_and_start` 8C24FDB0 (312), `battle_is_over_by_survivors`
8C24FF3C (230).

## permute.py

Un seul appel (`--jobs 2 --max-minutes 3`) sur 8C24D6DC : 31 → 20 octets en 3 001 essais, pas de
correspondance.

## Points à vérifier

- Noms de globales posés par `@sym` sans entrée dans `globals.csv` (à reprendre ou renommer à
  l'intégration) : `shinowa_mpt_a/b/c` (8C4808D8..E0), `shinowa_spheres` 8C312ACC,
  `shinowa_shadow_size` 8C312BF8, `shinowa_breakup_params` 8C290D58, `shinowa_view_online_r/dist`
  8C2900F4/F8 (déjà `df2_bringer_view_online_*` ailleurs), `hot_eye_light_color/dir`
  8C34794C/5C, `battle_messages_jp/en` 8C3479DC/F8, `battle_round_frames` 8C528024,
  `TDeadSpot_name` 8C317180.
- 8C4808A4 : `TObjEneMe3Shinowa_motions` (Ghidra) est la table des fiches de mouvement ; 8C4808B0 :
  `TObjEneMe3Shinowa_variants` est un texlist.
- Slots du fondu additif (+0x404, vptr +0x418) : noms `show`/`hide`/`fade_out`/`fade_in` repris de
  `units/TObjEneDubchik.cpp` (+0x10/+0x14/+0x18/+0x1C).
- `#pragma inline_depth` / `auto_inline` ne sont pas des `opt_*` : correspondances comptées.

## Usage

Environ 150 appels d'outils, de l'ordre de 0,6 M jetons.

## Auto-contrôle (graine 2026)

20 fonctions tirées au hasard (graine 2026) parmi les 94, relues contre `symbols/functions.csv` et
recompilées : 20/20 correspondent, nom et classe de `this` cohérents (8C0D53AC, 8C0D8890, 8C24DAC0,
8C24DB04, 8C24FBAC, 8C0D52A8, 8C0D78F4, 8C24F090, 8C24F1D0, 8C24EE24, 8C24D254, 8C24EF34,
8C24EBDC, 8C250120, 8C24D96C, 8C24EFC0, 8C24D678, 8C0D7F50, 8C0D4B30, 8C24F0C0).
