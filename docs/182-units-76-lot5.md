# Phase 79, lot 5 : TLobby et TObjAction_8C043774 (suite)

Suite des deux unités de la phase 78 (docs/181). Seules les fonctions jamais tentées ont été
écrites. Les impasses `near` connues (P8.1121, `make_team`, `TPacket_open_for_client`) ne sont pas
reprises. Aucun nom ni type tiré des dumps (lobby et actions : dumps patchés par newserv).

## Bilan

| Unité | Avant | Après | Fichier | État |
|---|---|---|---|---|
| `TLobby` (8C015244-8C01BB74) | 77/108 | 98/108 | `tests/mwshc/units/TLobby.cpp` (+21) | `@unit-partial` |
| `TObjAction_8C043774` (8C043774-8C04AF10) | 58/92 | 76/92 | `tests/mwshc/units/TObjAction_8C043774.cpp` (+18, 2 `// near` neufs) | `@unit-partial` |

Total : +39 fonctions prouvées à l'octet.

## TLobby (+21)

Prouvées : `TLobby::run_task` (8C015AC0), `TLobby::~TLobby` (8C017990),
`TLobby_game_list_handle_input`, `TLobby_version_menu_handle_input`, `TLobby_quest_list_handle_input`,
`lobby_open_counter_menu`, `lobby_spawn_players_on_join`, `TLobby_on_register_response`,
`TLobby_handle_request_chara_data`, `TLobby_on_checksum_reply`, `TLobby_on_recv_dir_list`,
`TLobby_on_recv_game_list`, `TLobby_on_recv_start_game`, `TLobby_create_local_player`,
`TLobby_create_lobby_players`, `burst_player_block_assign`, `TLobby_on_recv_generate_id`,
`sub6x71_handler`, `lobby_send_update_chara_data_from_file`, `TLobby_on_player_arrow_color_list`,
`TLobby_on_player_challenge_data`.

Faits établis :

- `run_task` est la méthode virtuelle de `TLobby` (`this` passe tel quel à
  `TLobby_disconnect_wait_handle_input`). Les `case` sont écrits dans l'ordre des corps de l'image
  (1 2 3 4 6 9 10 5 7 8 12 13 17 20 22 21 24 25 23), avec `case 0: break;` pour une table depuis 0
  (P8.544). Les gestionnaires appelés sont définis plus bas dans le fichier : `run_task` est placé
  avant eux (sinon mwshc les déplie, P8.420).
- Destructeur : `lobby_destroy_windows()` puis 20 globales remises à 0, `disable_udp` et
  `lobby_save_count_check_pending` à 1 (ordre des adresses dans le source).
- `TProtocol` : `abort_flag` (+0x2A, `signed char`), `player_tag` (+0xA6C, 8 octets copiés dans
  `TObjPlayer` +0xC74), `entry_count` (+0xA8C), entrées de menu de 0x1C (`id` 8 octets, octets +8 et
  +9, nom +10, drapeaux `signed char` +0x1B), quêtes de 0x98 en +0x1DD4 (texte +0x28), chaînes
  +0x3024 et +0x30F6 (lues par `sscanf("%08X")`), rappel de discussion +0xB13C.
- `lobby_players_data` : fiches de 0x43C (étiquette +0, `client_id` +0xC, données +0x20).
- `section_id` (8C428D60) est écrit par `@(4,r3)` depuis 8C428D5C : le source voit les deux mots
  comme une structure (`leader_stats.section_id`).
- Fiche de personnage envoyée (0xBC octets) : bloc de 160 octets copié d'un coup, 7 `unsigned short`,
  deux mots ; options de 0x18 octets. La première locale déclarée est à l'adresse haute (P8.406).
- `lobby_quest_list_window` (8C42C7F4) sert d'indice de la dernière quête affichée (comparé au
  curseur, comparaison de pointeurs, P8.1226).
- Trois statiques locales de plus (titres « Information Counter », « Ship Select »,
  « Block Select », et `last` du menu de version) : relocations non vérifiées par `@sym`.

## TObjAction_8C043774 (+18)

Prouvées : `reset` (slot +0x24), `find_hit_sphere`, `roll_hit_from_point`, `apply_knockback`,
`npc_compute_derived_stats`, `entity_save_position_if_on_floor`, `entity_is_view_blocked`,
`entity_set_xz_velocity_toward`, `entity_try_set_destination`, `entity_start_move_to`,
`entity_chase_point`, `entity_follow_point`, `entity_wander_around_home`, `entity_steer_toward_point`,
`entity_flee_from_point`, `entity_apply_gravity_and_land`, `entity_find_nearest_player_in_view`,
`entity_draw_ground_shadow`.

Faits établis :

- Les déplacements prennent un `Vec3f` par valeur (pile de l'appelant). Les corps de
  `entity_set_xz_velocity_toward` et `entity_save_position_if_on_floor` sont recopiés par des aides
  `inline` explicites (P8.1220) ; `entity_move_with_floor`, `entity_turn_toward_destination` et
  `entity_set_velocity_from_angle` sont dépliés seuls (définis plus haut).
- Signatures : `find_hit_sphere(TObjAction *a, float k)`, `roll_hit_from_point(TObjAction *a,
  HitSphere *s, float k, Vec3f *from)`, `entity_follow_point(e, long turn, Vec3f p, float speed)`,
  `entity_steer_toward_point(e, long turn, Vec3f p, float speed, float radius)`,
  `entity_wander_around_home(e, float speed, float a, float b, long turn)` rend la distance.
- Champs nouveaux (code seul) : `home` +0x54, `sphere_count` +0xE0, `move_frames` +0x17C, `f_180`,
  `atk_params` +0x33C (portée +8, angle +0xC), shorts +0x1C0 à +0x1D2, `s_30C`/`s_30E`/`l_310` ;
  `ActStats` : atp/mst/evp/hp/dfp/ata/lck en +0..+0xC, `level` +0x18.
- `apply_knockback` : `10.0f - stats->stat_14 + 10.0f` tel quel (deux constantes chargées).
- Initialiseur `Vec3f v = {0, 0, 0}` copié depuis 8C2FD610 (devant le pool de chaînes).

Quasi-correspondances gardées (`// near`) :

- `update_paralysis` 8C045A00 : 10 octets, ordre `fneg`/`float` sur `perm_mult` (P8.1121).
  `long f = --perm_frames;` est nécessaire (P8.1222). Essais : `(float)base * -m`, `-m * (float)base`.
- `enemy_find_nearest_in_range` 8C04A994 : 203 octets. Copie inline de `entity_distance_to_entity`
  où l'original garde les tests de `b` et du pointeur de sortie (`r11 = r15+12` recalculé à chaque
  tour) et la constante 0x4000 dans la boucle. Essais : `Vec3f v` en tête, aide `inline` explicite.
  permute.py 3 min : 141 octets.

## Non tentées (taille ou structure)

TLobby : constructeur 8C015244, `online_begin_registration`, `TLobby_on_recv_pso_regist_check`
(1 562 octets), `TLobby_on_recv_login` (1 124), `TLobby_on_recv_start_lobby` (sept arguments dont
trois sur la pile), `TLobby_on_recv_burst_game`, `TLobby_on_recv_burst_lobby`,
`TOnlineIdleWatch_run_task` (exige `pad_system` en tableau de quatre périphériques : réécriture des
usages existants).

TObjAction : constructeur 8C043774, `entity_compute_derived_stats`,
`is_target_in_attack_range` (deux branches avec copie inline de `entity_distance_to_entity`, même
difficulté que 8C04A994), `take_physical_damage`, `receive_attack`, `receive_player_attack`,
`receive_player_attack_tail` (8C04A718, morceau sans prologue : fin partagée).

## permute.py

Deux appels (`--jobs 2 --max-minutes 3`) : `find_hit_sphere` (MATCH en 131 essais, forme ordinaire :
calcul de `d` avant le rayon, P8.1223), `enemy_find_nearest_in_range` (141 octets après 2 708
essais, pas de MATCH).

## Patterns versés dans docs/45

P8.1220 (copie `inline` d'une fonction à structure par valeur), P8.1221 (`is_npc() != 1`), P8.1222
(`long f = --champ;`, observé), P8.1223 (ordre distance/rayon), P8.1224 (paramètre `unsigned char`),
P8.1225 (paramètre typé contre locale convertie), P8.1226 (opérandes de `cmp/eq`), P8.1227
(affectation recopiée dans deux branches), P8.1228 (retour 0 écrit en dernier). Lignes d'index après
celle de P8.1126, sections avant « ## 9. Limites connues ».

## Points à vérifier par l'agent principal

- Signatures (`signatures.csv`) : `TLobby_on_player_arrow_color_list` et
  `TLobby_on_player_challenge_data` reçoivent un paquet en r4, pas un `TLobby *` (preuve en `void *`
  pour rester sans contradiction `this`). `TLobby_on_recv_generate_id(TLobby *, GenIdCmd)` : commande
  de 16 octets par valeur ; `get_entity_by_id` reçoit un `long` chargé par `mov.l` (u16 dans
  `signatures.csv`). `TLobby_create_lobby_players(recs, long n, long self_id, long leader)`.
  `TWindowMenuIconLine_add_game_entry` : paramètres 4 et 6 en `unsigned char`.
  `TLobby_on_register_response` et `TLobby_on_checksum_reply` reçoivent un entier (succès).
  Méthodes : `find_hit_sphere`, `roll_hit_from_point` (voir plus haut), `TLobby::run_task` virtuelle.
- Globales : `leader_stats` (8C428D5C) et `section_id` (8C428D60) forment une structure de deux mots ;
  `lobby_quest_list_window` est un indice, pas un pointeur de fenêtre ; `lobby_burst_game_flags` en
  `long[4]` ; `lobby_player_titles` en fiches de 0xBC.
- `char_file_part1` (nom d'origine newserv dans `globals.csv`) est seulement référencé par `@sym`.

## Contrôles

- `tools/run_proofs.sh` (worktree) : 1 226 fichiers, 0 échec, 0 erreur ; 12 652 fonctions
  recompilées à l'octet.
- `python3 tools/check_proofs_symbols.py -v` : 12 617 fonctions prouvées, 0 contradiction.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 39 nouvelles (`random.seed(2026)`, `random.sample`), relues contre la
sortie de `tools/mw_compare.py` et `functions.csv` : 20/20 MATCH, nom de preuve identique au nom de
`functions.csv` (préfixe `_` ou mangling `meth__10TObjAction`/`__6TLobby` compris). Tirage :
8C015AC0, 8C0163F8, 8C016688, 8C017BC0, 8C0187C8, 8C019198, 8C019D60, 8C01B7E4, 8C01BA80,
8C01BAE8, 8C044000, 8C044438, 8C04467C, 8C044854, 8C044F30, 8C0451F0, 8C045368, 8C046260,
8C04A798, 8C04AD3C.

## Usage

Environ 175 appels d'outils, une seule session sans interruption.
