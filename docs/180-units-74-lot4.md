# Phase 77, lot 4 : TProtocol et TPlayerBattleCtrl

Une unité neuve et une suite (spec `specs/076-units-92/`, consigne `docs/agents/common.txt`, brief du
lot 4). Compilateur `r3ide`, `-O4`. Plage de patterns : P8.1040 à P8.1059 (onze pris : P8.1040 à
P8.1050). Les deux unités restent `@unit-partial`.

## Bilan

| Unité | Avant | Après | Fichier | État |
|---|---|---|---|---|
| `TProtocol` (8C02CC88-8C030560) | 12/103 | 97/103 | `tests/mwshc/units/TProtocol.cpp` (neuf, 85 fonctions, 4 `// near`) | `@unit-partial` |
| `TPlayerBattleCtrl` (8C24CF9C-8C25016C) | 53/72 | 56/72 | `tests/mwshc/units/TPlayerBattleCtrl.cpp` (+3, 3 `// near` au total) | `@unit-partial` |

Total : 88 fonctions nouvelles prouvées, une `@confirms` par adresse. Aucune fonction déjà prouvée
n'est recopiée. `tools/run_proofs.sh` : 1 218 fichiers, 0 échec, 0 erreur (11 769 fonctions
recompilées dans ce worktree). `check_proofs_symbols.py -v` : 0 contradiction. `symbols/proofs.csv`
n'est pas mis à jour (agent principal).

## TProtocol (+85)

Classe `TProtocol` (vtable 8C26C9A0, 0xB1D8 octets) dérivée de `TTcpSocket`. Les gestionnaires
`cmd_XX_handler` sont des méthodes (`this` en r4) ; les noms restent ceux de `functions.csv`. Les
textes de journal sont `lobby_server_copyright + k` (table 8C2F3738), passés au slot 4. Modèle de
forme : pso-gc `src/pso/TProtocol.cpp` (sans `bswap` sur DC). Aucun nom ni type n'est tiré des dumps.

Prouvées :

- Petits constructeurs vides 8C02D104, 8C02D108, 8C02D10C ; `PlyTag::PlyTag()` 8C02DB24 (constructeur
  hors ligne du tableau d'étiquettes, celui que `__sinit` passe à `__construct_array`).
- Tâche et réception : `run_task` 8C02D158, `parse_packet` 8C02D238 (P8.1047, P8.1048).
- Gestionnaires (45) : 01, 1A, 03, 04, 05, 06, 07, 08, 1F, 64, 67, 12, 16, 14, 11, 19, 1B, 1C, 60,
  6C, 80, 83, 1D, A2, A3, A4, A5, B0, 65, 66, 68, 69, 91, 18, 92, 95, 97, B1, B2, 88, 8A, 17, 9A, 9C,
  C5 (voir la liste des adresses dans le fichier), et `seq_jump` 8C02E324.
- Envois : `send_regist`, `send_login2`, `send_login3` (P8.1041), `send_logout`, `send_chat`,
  `send_action`, `send_action_flags`, `send_info`, `send_game_list`, `send_text_list`,
  `send_pso_data`, `send_pso_data2`, `send_pso_data_long2` (P8.1040), `send_room_change`,
  `send_find_user`, `send_create_game` (P8.1044), `send_pso_regist`, `send_chat_message`,
  `send_ship_list`, `send_block_list` (P8.1043), `send_request_quest_menu`,
  `send_save_count_check`, `send_quest_end`, `send_burst_end`, `send_pso_dir_list`,
  `get_server_time`, `get_choice_list`, `put_choice_list`, `send_choice_seq`, `send_lobby_arrow`,
  `send_request_lobby_name`, `send_regist_check_v2`, `send_pso_login_v2` (P8.1044).

Faits établis :

- Champs de `build/src` corrigés : +0x3118 et +0x311C sont la position et la taille du paquet reçu
  (pso-gc `m_packet_offset`, `m_packet_size`), pas `client_config_magic0/1` ; +0xA6C et +0xA70 forment
  une étiquette de carte de 8 octets copiée d'un bloc (P8.1043) ; +0xA64 est un identifiant de 8
  octets copié en deux mots ; +0xAF4 est le personnage (`CharData`, 0x41C) ; +0x3024 et +0x3035 sont
  les identifiants v1 (17 octets chacun) ; +0x30E6 le nom du joueur.
- 8C43B98C (`protocol_pair_array`) est l'extension de rencontre (pso-gc `TPlyMeetUserExtension`,
  0x64 octets : 8 étiquettes, un mot, deux noms de 16) ; `cmd_0E_handler` et `seq_jump` la recopient.
- `send` : le slot 9 reçoit la taille relue de l'en-tête (`send(&h, h.size)`, P8.1049) sauf
  `send_chara_data_v2` (constante).
- Comparaison inline `strcmp` (forme de `units/TCameraEditor.cpp`) pour le texte du serveur
  (`port_map_copyright` 8C2F3074, `lobby_copyright` 8C2F3070).
- Les paquets portent un `PktHeader` (commande, drapeau, taille `unsigned short`).

Quasi-correspondances gardées (`// near`) :

- `cmd_0E_handler` 8C02DF90 : 6 octets, r5/r6 permutés (P8.1045). Essais : `long`/`int` pour
  `i, found`, ordre `found, i`, prédicat à résultat local, `== 1`. `permute.py` 3 min : 6 octets.
- `cmd_02_handler` 8C030110 : l'adresse du tableau d'étiquettes du paquet (+0xCC) est gardée dans
  r14 entre `__construct_array` et la copie de l'extension ; l'image la recalcule. Essais : copie par
  `*(MeetUser *)r.tags`, `&r.tags[0]`, membre `MeetUser meet` (constructeur implicite appelé hors
  ligne, pire), taille relue.
- `send_chara_data_v2` 8C02EDF8 et `send_update_chara_data_v2` 8C02EF5C : constructeur du paquet
  (deux palettes puis 30 entrées vidées) déplié avec `inline_depth(3)` ; il reste l'adresse de la
  première palette (image : `mov r15,r0 ; … add r0,r4`, ici `add r15,r4`). Essais : constructeur dans
  `CharData` (profondeurs 2, 3, 4 : `this` gardé dans r11), constructeur du paquet (profondeurs 2, 3).

Non écrites : constructeur 8C02CC88 (792 octets, garde mémoire, deux palettes, quatre
`__construct_array`, 45 rappels mis à zéro) et `handle_command` 8C02D368 (1 382 octets, table
statique locale de pointeurs de méthode, P8.1050).

## TPlayerBattleCtrl (+3)

Prouvées : `battle_has_enough_opponents` 8C24EC08 (P8.1046 ; tableau local `{0, 0}` copié depuis
8C347A30), `battle_send_shuffled_order_6x7D` 8C24FA40 (aide inline `rand_index4`),
`battle_is_over_by_survivors` 8C24FF3C (P8.1046).

Quasi-correspondances nouvelles (`// near`) :

- `battle_target_chain_returns_to` 8C24D7A8 : structure, pool et branches justes, registres
  distribués autrement (138 octets). Essais : aide inline `hot_eye_target_of`, `int i`, `id == t`,
  `12 <= n`. `permute.py` 3 min : 18 octets, mais avec des boucles cassées (rien de repris).
- `battle_send_score_6x7D` 8C24FC54 : le calcul du score convertit les quatre compteurs flottants
  dans un autre ordre (les `ftrc` sont groupés dans l'image) ; base +0x6DC retrouvée par un pointeur
  local. Essais : champs directs, sous-structures +0x6DC / +0x728 / +0x734, pointeur local.
  `permute.py` 3 min : 178 octets au mieux.

Restent non tentées (taille) : `TObjHotEyeLine::run_task` 8C24CFF4 (390), `update` 8C24D2AC (502),
`state_announce` 8C24DBC4 (600), `state_playing` 8C24DEAC (252), `state_result` 8C24DFE0 (1476),
`battle_rules_apply_quest_rules` 8C24E8E0 (596), `state_hold_message` 8C24ECA8 (322),
`battle_compute_rankings` 8C24F1F8 (478), `battle_record_result_in_char_file` 8C24F3F8 (272),
`battle_start_round` 8C24F5C8 (364), `mode_init` 8C24F77C (306), `battle_clear_stage_objects`
8C24F908 (244), `battle_show_score_and_start` 8C24FDB0 (312). Impasse connue gardée :
`hot_eye_line_record_target` 8C24D6DC (P8.966).

## permute.py

Cinq appels (`--jobs 2 --max-minutes 3`) :

| Fonction | Départ | Meilleur | Repris |
|---|---|---|---|
| `send_ship_list` 8C02F818 | 71 | – | non (l'écart venait de la structure, P8.1043) |
| `cmd_0E_handler` 8C02DF90 | 6 | 6 | non |
| `send_pso_data_long2` 8C02F1B0 | 5 | **MATCH** | oui : la forme trouvée (`int`, copie `long` de `n`) se réduit à `int count, rest, offset` (P8.1040) |
| `battle_target_chain_returns_to` 8C24D7A8 | 138 | 18 | non (sémantique cassée) |
| `battle_send_score_6x7D` 8C24FC54 | 230 | 178 | non |

Aucune correspondance ne demande de `#pragma opt_*`.

## Patterns versés dans docs/45

P8.1040 (`int` et `long` non équivalents), P8.1041 (`switch` sur codes négatifs), P8.1042 (pointeur
local typé sur le paquet), P8.1043 (structure de 8 octets copiée d'un bloc), P8.1044 (tableau de
classe à constructeur hors ligne dans un paquet local), P8.1045 (prédicat comparé à 1, observé),
P8.1046 (`return 1 >= n`), P8.1047 (`else return` dans une boucle), P8.1048 (local déclaré dans une
branche), P8.1049 (taille d'en-tête relue), P8.1050 (table de pointeurs de méthode, observé).

## Points à vérifier par l'agent principal

- Noms de champs à reporter dans `symbols/` : +0x3118/+0x311C de `TProtocol` (position et taille du
  paquet reçu, au lieu de `client_config_magic0/1`) ; +0xA6C/+0xA70 (une étiquette de 8 octets).
- 8C02DB24 est prouvé sous le symbole `__ct__6PlyTagFv` (nom appliqué : `entry8_empty_ctor`, déjà
  `ProtocolPair::__ct` dans `sinit_TProtocol.cpp`) ; 8C43B98C pourrait se renommer d'après pso-gc
  (`meet_user_settings`).
- `TProtocol.cpp` change `inline_depth` autour des deux `// near` de `CharData` (3 puis 1) : sans effet
  sur les autres fonctions du fichier, qui passent toutes.
- Les rappels `handle_*` sont typés d'après leurs appels (nombre et ordre des arguments), pas d'après
  newserv.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 88 nouvelles (`random.seed(2026)`, `random.sample`) : 8C02D104,
8C02DD30, 8C02DE60, 8C02E098, 8C02E494, 8C02E5F0, 8C02EA04, 8C02F4BC, 8C02F63C, 8C02F888,
8C02F930, 8C02F984, 8C02FAFC, 8C02FB34, 8C02FC44, 8C02FD80, 8C02FD98, 8C02FDE0, 8C02FE0C,
8C030358. Contrôles : MATCH de `mw_compare.py` (20/20) ; pour les 15 qui écrivent un texte,
`lobby_server_copyright + k` retombe sur la chaîne citée par l'export à la même adresse (15/15 ;
le script signalait 8C02D104 à tort : fonction sans texte, `return p` relu à la main). Résultat :
20/20.

## Usage

Environ 170 appels d'outils, cinq passes de `permute.py` de 3 minutes, une passe complète de
`run_proofs.sh`.
