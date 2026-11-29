# Phase 82, lot 5 : TLobby, TNpcPlayer, TWindowDD, TObjAction (fonctions jamais tentées)

Point d'étape : lot terminé. 10 fonctions prouvées (6 192 octets), 5 laissées proches (`// near`),
aucune sur TObjAction. Suite de preuves : 1 231 fichiers, 0 échec. Contrôle preuves ↔ symboles :
0 contradiction.

## Bilan par unité

| Unité | Avant | Après | Prouvées (octets) | Proches |
|---|---|---|---|---|
| TLobby | 98/108 | 105/108 | 7 (5 636) | 1 (`online_begin_registration`) |
| TNpcPlayer | 40/67 | 42/67 | 2 (508) | 1 (`npc_collect_nearby_enemy_spheres`) |
| TWindowDD | 74/92 | 75/92 | 1 (48) | 3 (`layout_hslice`, `layout_func_quads`, `build_frame_uvs`) |
| TObjAction (8C043774) | 76/92 | 76/92 | 0 | 0 |

TLobby reste partielle : trois fonctions manquent (`online_begin_registration` et les deux `near`
connues `TLobby_make_team_handle_input`, `TPacket_open_for_client`, non reprises).

### TLobby (`tests/mwshc/units/TLobby.cpp`)

- 8C01B5CC `TOnlineIdleWatch::run_task` : `warning_state` passe en `unsigned char` (`switch`,
  double `extu.b`) ; `online_idle_timer` devient `TWindowMessage *` (`delete` virtuel) ;
  `pad_system.periphs[4]` (union avec `periph`) ; clavier `keyboard_modifiers.key[0]` (structure
  `pdKbdData` : `ctrl`, `led`, `key[6]`) ; deux rectangles 8C2EEA5C/8C2EEA64.
- 8C019B14 `TLobby_on_recv_start_lobby` : premier argument = tableau de fiches de 0x43C octets.
  Boucle de copie avec une variable de boucle neuve (`for (long j = …)`, P8.153). `local_slot`
  écrit en premier.
- 8C01A644 `TLobby_on_recv_burst_lobby` et 8C019F50 `TLobby_on_recv_burst_game` : copie
  `rec = *pkt` par l'opérateur = implicite (P8.1520). `#pragma inline_depth(3)` avant 8C01A644,
  en vigueur jusqu'à la fin du fichier. `burst_game` : `if (lobby_state == 14 || lobby_state == 15)`
  donne le test d'intervalle de l'image ; branche « joueur présent » d'abord.
- 8C018974 `TLobby_on_recv_login` et 8C017DCC `TLobby_on_recv_pso_regist_check` : blocs de message
  recopiés par cas (forme de `TLobby_on_checksum_reply`), écritures `disconnect_timer`,
  `lobby_state`, `error_shown` dans cet ordre. `rader_map_hide` et `udp_setting_effective_value`
  passent sous `#pragma auto_inline off` (P8.1203), sinon dépliées.
- 8C015244 constructeur `TLobby::TLobby(TObject *)` : 46 rappels de `TProtocol` nommés de +0xB120
  à +0xB1D4 (taille 0xB1D8, `operator new` inline). `get_serial_number_string`,
  `get_access_key_string` sous `auto_inline off`. Ordre des écritures de globales : P8.1521.
- `TProtocol::str_3024`/`str_30F6` découpés (+0x3035, +0x3107) ; `CharaFilePart2` reçoit les
  numéros de série et clés (+0x118C, +0x119C, +0x12B8, +0x12C8) ; `LobbyPlayerData` (tag, ip,
  client, nom).
- Fonctions passées sous `auto_inline off` pour garder les `jsr` de `burst_game` : les six
  `send_*_6x6B…6x71`, `send_player_data_6x70`, `TPacket_open_for_client`. Les 98 fonctions du
  fichier restent identiques.

### TNpcPlayer (`tests/mwshc/units/TNpcPlayer.cpp`)

- 8C10C8C0 `TNpcPlayer_run_task` : écrit avant ses appelées (sinon dépliées). Compteur de mort
  `dead_frames` (+0x66) dans une méthode inline `dead_timeout()` avec `(long)dead_frames >= 0x400`
  (P8.1522). Prédicat inline `f_0BC4_clear()` (Entity +0xBC4, `movt` puis `tst`).
- 8C10F2AC `npc_collect_entity_spheres` : `Entity *e` déclaré en tête (registres r13/r14,
  P8.406). Champs Entity +0xDC (sphères de 0x2C, position +0x1C, drapeaux +0x18) et +0xE0 (nombre).
  `NpcTargetEntry::sphere` devient un indice (`long`).

### TWindowDD (`tests/mwshc/units/TWindowDD.cpp`)

- 8C20B388 `sub6x74_handler` : paramètre `void *` converti en tête (P8.1080) ; avec `Sub6x74 *`
  direct, le littéral `local_slot` vient après `mov r4,r14`.

### TObjAction

- 8C04A718 `TObjAction_receive_player_attack_tail` : fragment sans prologue (restauration de
  r9-r14, fr14, fr15). Il termine la fonction qui le précède (aucune fonction listée entre
  8C04A156 et 8C04A718). Non compilable seul.
- Les autres (constructeur 470, `is_target_in_attack_range` 560, `entity_compute_derived_stats`
  632, puis 1 190 à 4 566 octets) n'ont pas été tentés faute de temps.

## Impasses et formes essayées

- 8C0156D0 `online_begin_registration` (386 octets d'écart dès +0x102, P8.1523). Trouvé : `switch`
  à un cas pour `dricas_get_illegal_user_code() == 3` (P8.785), retours dans les cas d'erreur, puis
  le choix du serveur après le `switch` ; trois tables de serveurs (8C2EE97C/98C/99C, noms locaux
  `regist_check_servers_*`) ; `send_regist_check_v2(…, host, long port)` (l'image passe le port
  par `mov.l`). Reste : test du résultat dupliqué à la fin de chaque cas. Essayé : aide inline par
  cas, bloc recopié, `if (r != 0)`. permute.py 3 min : 378 → 376 octets.
- 8C10F148 `npc_collect_nearby_enemy_spheres` (12 octets) : indice d'entité, entité et masque
  0x10000 tournés (r13/r11/r10). Quatre ordres de locales en tête. permute.py 3 min : 10 octets.
- 8C20B644 `word_select_layout_hslice` (110 octets) : l'image lit `p->w` et calcule la demi-largeur
  avant `p->x`. Essayé `hw + p->x`, `0.5f * p->w`, variable séparée. permute.py : 31 octets par une
  forme non équivalente (bord droit calculé avant la mise à l'échelle), rejetée.
- 8C20B6C0 `word_select_layout_func_quads` (25 octets) : registres flottants permutés. permute.py :
  43 → 25 octets (`step` avant `hh`), forme gardée.
- 8C20ACA0 `word_select_build_frame_uvs` (84 octets) : ordre des chargements et des écritures.
  Expressions en ligne ou en locales : même code.
- 8C20D7D0, 8C20E8B4, 8C20FAD8 `word_select_build_text_es/de/fr` (118 octets annoncés) : seule la
  tête de `switch` est dans la taille ; la table de sauts mène à des corps jusqu'à la fonction
  suivante (~4,3 Ko pour `es`). Non tentées.

## permute.py

| Cible | Départ | Meilleur | Remarque |
|---|---|---|---|
| 8C0156D0 | 378 | 376 | sans effet |
| 8C015244 | 71 | 0 | sous `opt_*` off ; l'ordre trouvé correspond sans pragma (P8.1521) |
| 8C20B644 | 110 | 31 | forme non équivalente, rejetée |
| 8C20B6C0 | 43 | 25 | forme gardée |
| 8C10F148 | 12 | 10 | sans effet |

## Patterns versés dans docs/45

P8.1520 (opérateur = implicite imbriqué, `inline_depth(3)` jusqu'en fin de fichier), P8.1521
(ordre des écritures de globales), P8.1522 (`(long)champ short >= k`), P8.1523 (observé : test
dupliqué par cas). Réutilisés : P8.153, P8.406, P8.785, P8.1080, P8.1203.

## Points à vérifier par l'agent principal

- `symbols/signatures.csv` donne `this TLobby` à 8C019B14 : faux, le premier argument est un
  tableau de fiches de 0x43C octets (indexé par `i * 0x43C`). La preuve l'écrit `LobbyPlayerRec e[]`
  (avec `LobbyPlayerRec *`, le contrôle signale une contradiction ; avec `void *` converti, le code
  change). Même remarque probable pour 8C01A644 et 8C019F50 (`void *arg1` dans l'export).
- 8C01A408 `burst_player_block_assign` est vu par 8C01A644/8C019F50 comme l'`operator=` d'un bloc
  (`@sym 8C01A408 __as__11BurstBlockAFRC11BurstBlockA`) : nom C gardé, à relier.
- Tailles de `symbols/functions.csv` trop courtes : 8C20D7D0/8C20E8B4/8C20FAD8 (têtes de switch) et
  8C048F80 (le fragment 8C04A718 semble sa fin).
- Noms locaux de globales sans entrée dans globals.csv : `regist_check_servers_0/_2/_3`
  (8C2EE97C/98C/99C), `online_idle_watch_window_size` (8C2EEA64, deuxième moitié de 8C2EEA5C),
  `lobby_small_window_pos2/size2` (8C2EE9BC/9C4).
- Faits tirés du code seul ; aucun des dumps (PNJ et joueur : domaines patchés non utilisés).

## Fichiers modifiés

`tests/mwshc/units/TLobby.cpp`, `tests/mwshc/units/TNpcPlayer.cpp`,
`tests/mwshc/units/TWindowDD.cpp`, `docs/45-codegen-patterns.md` (P8.1520 à P8.1523 et index),
`docs/185-units-79-lot5.md`.

## Auto-contrôle (graine 2026)

20 éléments tirés parmi les correspondances, les `// near`, les `@confirms` et trois formes clés,
relus contre `tools/mw_compare.py` et les sources : 20/20 conformes.
