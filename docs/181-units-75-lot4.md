# Phase 78, lot 4 : TLobby et TObjAction_8C043774

Deux unités neuves (spec `specs/077-units-94/`, consigne `docs/agents/common.txt`, brief du lot 4).
Compilateur `r3ide`, `-O4`. Plage de patterns : P8.1120 à P8.1139 (sept pris : P8.1120 à P8.1126).
Les deux unités restent `@unit-partial`.

## Bilan

| Unité | Avant | Après | Fichier | État |
|---|---|---|---|---|
| `TLobby` (8C015244-8C01BB74) | 7/108 | 77/108 | `tests/mwshc/units/TLobby.cpp` (neuf, 70 fonctions, 2 `// near`) | `@unit-partial` |
| `TObjAction_8C043774` (8C043774-8C04AF10) | 1/92 | 58/92 | `tests/mwshc/units/TObjAction_8C043774.cpp` (neuf, 57 fonctions, 7 `// near`) | `@unit-partial` |

Total : 127 fonctions nouvelles prouvées, une `@confirms` par adresse. Aucune fonction déjà prouvée
n'est recopiée (contrôle : aucune adresse commune avec les autres fichiers de `tests/mwshc`).
`tools/run_proofs.sh` : 1 223 fichiers, 0 échec. `check_proofs_symbols.py -v` : 12 157 fonctions
prouvées, 0 contradiction, aucune ligne « à relire » pour ces deux fichiers. `symbols/proofs.csv`
n'est pas mis à jour (agent principal).

## TLobby (+70)

Fonctions libres et rappels (`extern "C"`, noms de `functions.csv`). `TProtocol` est une vue
(`root_protocol` 8C429500) : pings seuls +0xA88, entrées de menu +0xF14 (0x1C), rappels +0xB130
(liste de répertoires), +0xB150 (0x64), +0xB164 (0x65) ; méthodes d'envoi déjà prouvées dans
`units/TProtocol.cpp` (appelées par `@sym`). Les fenêtres globales (8C42D104-8C42D130) sont des
`TObject` (drapeau +4) ; `TWindowMenu` porte ses drapeaux en +0x80 (accesseur inline, double
`extu.w`, P5.5). Aucun nom ni type n'est tiré des dumps.

Prouvées :

- Petites : `root_protocol_send_logout`, `send_logout_if_connected`, `TWindowMakeTeam_create`,
  `lobby_request_text_list`, `lobby_close_windows_and_wait`, `lobby_send_room_change`,
  `lobby_hide_hud`, `lobby_show_hud`, `root_protocol_set_pings_only`, `rader_map_hide`,
  `TLobby_on_regist_check`, `TLobby_on_recv_logout`, `lobby_reply_save_count_check`,
  `send_unblock_join_6x71`, `TLobby_on_recv_current_time`, `get_serial_number_string`,
  `get_access_key_string`, `lobby_clear_game_start_handlers`, `lobby_install_game_start_handlers`,
  `udp_setting_effective_value` (`switch`), `send_quest_flags_6x6F`, `sub6x6F_handler`,
  `sub6x72_handler`.
- Saisie des menus : `TLobby_team_list_handle_input`, `…_info_list_…`, `…_counter_menu_…`,
  `…_game_submenu_…`, `…_move_submenu_…`, `…_ship_list_…`, `…_block_list_…`,
  `…_disconnect_wait_…`, `…_checksum_message_…`, `…_server_message_…`, `…_text_message_…`,
  `…_password_input_…`, `TLobby_arrow_menu_handle_input`.
- Fenêtres : `lobby_close_windows`, `lobby_close_all_windows_await_join`, `lobby_destroy_windows`,
  `lobby_show_message_window`, `lobby_on_network_error`, `lobby_on_connection_lost`,
  `lobby_open_game_submenu`, `lobby_open_move_submenu`, `lobby_open_arrow_menu`,
  `lobby_open_version_menu`, `lobby_open_password_input`, `lobby_request_game_list`,
  `lobby_request_ship_list`, `lobby_request_block_list`, `TLobby_on_recv_error`,
  `TLobby_on_recv_message`, `TLobby_on_recv_text`, `TLobby_on_recv_text_list`,
  `TLobby_on_recv_quest_list`, `TLobby_on_recv_quest_info`, `TLobby_on_recv_regist`.
- Réseau de partie : `TLobby_on_recv_exit_lobby`, `TLobby_on_recv_exit_game`,
  `send_enemy_states_6x6B`, `send_object_states_6x6C`, `send_item_states_6x6D`,
  `send_set_flags_6x6E`, `sub6x6B_handler` à `sub6x6E_handler`, `send_player_data_6x70`,
  `sub6x70_handler`, constructeur `TOnlineIdleWatch::TOnlineIdleWatch(TLobby *)` 8C01B568
  (`this` sur la pile, P3.5, sans écriture particulière).

Faits établis :

- Pool de chaînes 8C2EEA6C : ordre fixé par `lobby_string_pool_order` (sans `@addr`) ; la deuxième
  chaîne (nom de serveur, 13 caractères) occupe 29 octets dans l'image du disque EP ; la chaîne
  vide est en +0x5B (`""` des `send_action` et de `get_access_key_string`).
- Rectangles de fenêtre : deux globales `Vec2f` voisines (position, taille), pas un tableau
  (P8.1126) : 8C2EE9AC/B4, 8C2EE9BC/C4, 8C2EE9CC/D4, 8C2EEA0C/14, 8C2EEA1C/24, 8C2EEA2C/34,
  8C2EEA3C/44, 8C2EEA4C/54 ; positions seules 8C2EE9E4, 8C2EE9EC, 8C2EE9F4, 8C2EE9FC, 8C2EEA04.
- `quest_list_online` (8C516460) : sous-objet en +4 dont l'état est en +0x24 (`add #4 ;
  mov.l r0,@(36,r1)`, aide inline du sous-objet, P8.310).
- `lobby_state_block` (8C42C814) est une chaîne (`%s`), pas un entier.
- Les deux titres `" "` (8C42D3D0, garde 8C42D3D4) et `"Down Load"` (8C42D470, garde 8C42D474)
  sont des statiques locales initialisées au premier passage (P4.17).
- `TLobby_on_recv_exit_game` détruit le socket puis relit ses octets d'adresse pour le journal
  (lecture après `delete`, dans l'original).
- Les sous-commandes 6x6B-6x6E calculent `size - 8` avant le `sprintf` (locale `len`).

Quasi-correspondances gardées (`// near`) :

- `TLobby_make_team_handle_input` 8C016340 : 29 octets. Registres du mode (r5) et de la difficulté
  (r1, `extu.b` à l'appel). Essais : `diff` `unsigned char`/`signed char`, ternaire dans l'appel,
  booléen `battle` en locale (gardé : 29 octets). permute.py 3 min : 26 octets, pas de MATCH.
- `TPacket_open_for_client` 8C01B484 : 6 octets, r1/r3 permutés entre la constante 4000 et
  `local_slot`. Essais : `4000 + local_slot`, locale `base`, types `short`/`unsigned short` des
  ports. permute.py : MATCH avec `#pragma opt_common_subs off` seul (ne compte pas, P8.326).

Non tentées (impasses de taille ou de type) : constructeur 8C015244, `online_begin_registration`,
`TLobby_run_task`, `game_list`/`quest_list`/`version_menu` (saisie), `lobby_open_counter_menu`,
`lobby_spawn_players_on_join`, `TLobby_on_recv_pso_regist_check`, `…_register_response`,
`…_recv_login`, `…_handle_request_chara_data`, `…_checksum_reply`, `…_recv_dir_list`,
`…_recv_game_list`, `…_recv_start_game`, `…_create_local_player`, `…_recv_start_lobby`,
`…_create_lobby_players`, `…_recv_burst_game`, `burst_player_block_assign`,
`…_recv_burst_lobby`, `…_recv_generate_id` (paquet passé par valeur), `sub6x71_handler`,
`TOnlineIdleWatch_run_task`, `lobby_send_update_chara_data_from_file`,
`TLobby_on_player_arrow_color_list`, `TLobby_on_player_challenge_data`, `TLobby_dtor`.

## TObjAction_8C043774 (+57)

Classe `TObjAction` (vtable 8C26D23C) écrite avec ses slots dans l'ordre de la vtable (+0x18 à
+0x10C) ; les méthodes virtuelles sont des méthodes (`this` en r4), les fonctions libres restent
`extern "C"`. Champs de `build/src` (TObjBase/TObjColli/TObjMotion/TObjAction), sans donnée de dump.

Prouvées :

- Méthodes : `snap_to_floor`, `snap_point_to_floor`, `check_status_immunity`, `update_poison`,
  `update_slow`, `update_confusion`, `update_shock`, `update_attack_status`, `roll_hit`, `try_hit`, `show_miss_at_sphere`, `show_miss_text`,
  `show_damage_number`, `show_hp_text`, `show_tp_text`, `show_meseta_text`, `show_exp_text`,
  `inflict_poison`, `inflict_paralysis`, `inflict_slow`, `inflict_confusion`, `inflict_freeze`,
  `inflict_shock`, `cure_poison`, `inflict_stun`, `is_my_update_frame`, `add_exp`, `remove_exp`.
- Fonctions libres : `entity_compute_center_point`, `entity_distance_to_player_id`,
  `entity_distance_to_entity`, `entity_turn_toward_destination`, `entity_turn_toward_direction`,
  `entity_turn_halfway_toward_destination`, `entity_set_velocity_from_angle`,
  `entity_move_with_floor`, `player_spawn_hit_particle`, `player_subtract_hp_except_npc`,
  `entity_subtract_hp`, `entity_add_hp`, `entity_set_hp_clamped`, `entity_stats_clamp_hp`,
  `player_add_hp_materials`, `player_get_hp_materials`, `player_subtract_tp_except_npc`,
  `entity_subtract_tp`, `entity_add_tp`, `player_add_tp_materials`, `player_get_tp_materials`,
  `TObjAction_add_kills`, `player_add_meseta`, `player_take_meseta`, `entity_rand_float`,
  `entity_set_last_attacker_from`, `entity_set_last_attacker`, `battle_record_attack_damage`,
  `battle_record_death_if_dead`.

Faits établis :

- Prédicats inline `is_player()` (`player_type == 1`) et `is_npc()` (`== 2`) : ils doivent rendre
  `long` pour donner `cmp/eq ; movt ; tst` (P7.31 ; avec `int`, branchement direct, P8.1040).
- `player_subtract_hp_except_npc` et `…_tp_…` rendent la valeur de l'appelée (`bra ; mov #0,r0`),
  pas `void` comme l'indique `signatures.csv`.
- `player_get_hp_materials`/`…_tp_…` rendent `short` (P8.1120).
- Bornes écrites constante en premier (`99999999 < exp`, P8.840) pour `add_exp`, `add_kills`,
  `add_meseta`.
- `try_hit(a, sphere, k)` transmet r5, r6 et fr4 tels quels à `roll_hit(a, sphere, k)` (slot +0x7C)
  puis appelle `show_miss_at_sphere(sphere)` (+0x80) : la signature de `try_hit` a un flottant de
  plus que `signatures.csv` (le contrôle `proto` ne la signale pas).
- Aides inline de la classe : `status_particle(kind)` (particule + propriétaire), `undo_perm_status`
  (`switch` à un cas 16), `undo_temp_status` (`switch` 2 / 3 avec `entity_id >= 0x1000`),
  `undo_atk_status`, `undo_def_status`, `clear_perm_status`.
- Décrément des compteurs : `long f = frames - 1; frames = f; if (f > 0)` (le modulo lit `f`).
- `apply_*_status` reçoit `Attack` par valeur sur la pile (type +0, puissance +4).
- Pool 8C2FD61C : "TObjAction" (fonction sans `@addr`), puis "MISS", "HP", "TP", "MESETA", "EXP".

Quasi-correspondances gardées (`// near`) :

- `cure_paralysis` 8C047558 (6 octets), `update_freeze` 8C045D34 (13), `clear_status_effects`
  8C0470C8 (6), `reset_all_status` 8C0475C4 (26), `update_defense_status` 8C0460C8 (12) : ordre
  `fneg`/`float` quand l'adresse du multiplicateur sert à sa remise à zéro (P8.1121). Essais :
  `-m * base`, locale `float m`, aide `undo(float m)`, `cur = (short)(…) + cur`, cast explicite.
  permute.py (cure_paralysis) : MATCH en 83 essais avec `#pragma opt_common_subs off` (ne compte
  pas, P8.326).
- `apply_attack_status` 8C047288 (18 octets), `apply_defense_status` 8C0473EC (17 octets) : fr2/fr3
  permutés entre la puissance et le multiplicateur. Essais : ordre des déclarations `m`/`p`, `if`
  inversé (`!= 12`, gardé). permute.py 3 min (apply_defense) : 17 octets.

Non tentées : constructeur 8C043774, `reset`, `entity_compute_derived_stats`,
`npc_compute_derived_stats`, `entity_save_position_if_on_floor` (adresse d'un argument de pile),
`entity_is_view_blocked`, `entity_try_set_destination` et les déplacements par `NjsPoint3` par
valeur (8C044534 à 8C045368), `is_target_in_attack_range`, `update_paralysis`, `find_hit_sphere`,
`roll_hit_from_point`, `take_physical_damage`, `apply_knockback`, `receive_attack`,
`receive_player_attack`, `receive_player_attack_tail`, `entity_apply_gravity_and_land`,
`entity_find_nearest_player_in_view`, `enemy_find_nearest_in_range`, `entity_draw_ground_shadow`.

## Patterns versés dans docs/45

P8.1120 (retour `short` borné), P8.1121 (impasse `fneg` avec adresse gardée), P8.1122 (`switch`
à un cas dans une feuille), P8.1123 (`(unsigned short)0x1000`), P8.1124 (accumulateur `long t = 0`
en tête), P8.1125 (chaîne en locale de tête), P8.1126 (deux `Vec2f` globaux voisins). Lignes
d'index après celle de P8.1050, sections avant « ## 9. Limites connues ».

## permute.py

Quatre appels (`--jobs 2 --max-minutes 3`) : `cure_paralysis` (MATCH avec pragma, 83 essais),
`apply_defense_status` (17 octets, 3 001 essais), `TLobby_make_team_handle_input` (26 octets,
3 002 essais), `TPacket_open_for_client` (MATCH avec pragma, 24 essais). Aucune correspondance
en forme ordinaire.

## Points à vérifier par l'agent principal

- Signatures : `player_subtract_hp_except_npc`/`…_tp_…` rendent une valeur ; `try_hit` a un
  flottant ; `player_get_*_materials` rendent `short` ; `sub6x6B…6E`/`sub6x70_handler` prennent
  `void *` dans la preuve.
- Globales nouvelles (noms de preuve, à confronter à `globals.csv`) : `lobby_error_window_pos`/`size`
  (8C2EEA0C/14) et les autres paires de rectangles, positions de menus, `lobby_state_block` en
  chaîne.
- Les deux statiques locales de TLobby (8C42D3D0/D4, 8C42D470/74) sont émises sous un nom interne :
  leurs relocations ne sont pas vérifiées par `@sym`.

## Contrôles

- `tools/run_proofs.sh` (worktree) : 1 223 fichiers, 0 échec, 0 erreur ; 12 192 fonctions
  recompilées à l'octet.
- `python3 tools/check_proofs_symbols.py -v` : 12 157 fonctions prouvées, 0 contradiction.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 127 (`random.seed(2026)`, `random.sample`), relues contre la sortie de
`tools/mw_compare.py` et l'en-tête du fichier : 20/20 MATCH avec leur `@confirms`, nom de preuve
identique au nom de `functions.csv` (préfixe `_` ou mangling `meth__10TObjAction` compris).
Tirage : 8C016DFC, 8C01B230, 8C01B9E0, 8C04AD20, 8C01BA00, 8C045C6C, 8C04AB70, 8C0160F4, 8C04ABE4,
8C017440, 8C04AC08, 8C044310, 8C0447E4, 8C043C48, 8C0178C0, 8C0467F4, 8C044198, 8C043BDC,
8C04AAFC, 8C046460.

## Usage

Environ 230 appels d'outils, une seule session sans interruption.
