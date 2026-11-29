# Phase 81, lot 4 : unités TWindowDD, areas, TObjAction, TPlyOnCountOver, TChallenge

Décompilation non-matching documentée de PSO Ver.2 Dreamcast USA. Spec `specs/080-units-100/`.
Worktree `../wt/p81-4`, branche `phase81-units-4`. Aucune copie Ghidra : lecture seule de
`build/decomp/` et désassemblage `sh-elf-objdump`.

## Bilan

| Unité | Avant | Nouvelles | Après | Fichier |
|---|---:|---:|---:|---|
| `areas_8C1630BC` | 13/22 | 9 | **22/22** (`@unit`) | `tests/mwshc/units/areas_8C1630BC.cpp` |
| `TObjAction_8C012008` | 41/52 | 11 | **52/52** (`@unit`) | `tests/mwshc/units/TObjAction_8C012008.cpp` |
| `TWindowDD` | 69/92 | 5 | 74/92 | `tests/mwshc/units/TWindowDD.cpp` |
| `TPlyOnCountOver` | 35/41 | 4 | 39/41 | `tests/mwshc/units/TPlyOnCountOver.cpp` |
| `TChallenge` | 38/47 | 0 | 38/47 | (inchangé) |

29 fonctions nouvelles, deux unités complètes. `symbols/proofs.csv` n'est pas touché.

## Par unité

### areas_8C1630BC (complète)

- `download_item_000/001/002_grant` (8C163D7C, 8C163EA8, 8C163FD8) : `PSOV2Encryption` sur la pile
  (classe à constructeur `(seed)`, puis `decrypt`, `init`, `encrypt`). Le code de téléchargement est
  une sous-structure en +0x280 (signature +4, graine +8), lue par un pointeur local. 001 écrit
  `data1[2] = 0` en clair. Les trois positions sont trois globales séparées (8C291970/7C/88).
  `item_create_from_item_data` est déplié.
- `area_create_item_objects` (8C163B1C) : `new TItemLoad(tl_06)`, trois `TItemDownLoad_create`
  hors ligne en séquence 15, `new TItemDisconnectCtrl` en séquence 16. Correspond au premier essai.
- `item_object_create_from_set` (8C163620) : premier essai.
- `box_request_item_drop` / `enemy_request_item_drop` (8C163278, 8C1633A0) : commande 6x60 (P8.1400).
  Pour l'ennemi, l'état de carte en portée externe, le paquet puis le vecteur dans le bloc (P8.30).
- `player_check_item_requirements` (8C16380C) : opérandes `st.atp < w->atp_req` (statistique d'abord),
  `get_level` au slot +0x4C du joueur.
- `local_player_is_off_current_floor` (8C163D3C, ancienne impasse de 7 octets) : P8.1403.

### TObjAction_8C012008 (complète)

- `enemy_send_state_6x0A` (8C012E2C, ancienne impasse « 8 octets de pile ») : `enemy_send_status_flags_6x9C`
  était défini avant ; mwshc le dépliait (sa trame de 8 octets). Défini après ses appelants (P8.640).
- `sub6x0A_handler` (8C012EFC, ancienne impasse) : indice lu une fois dans une locale, borne P8.1405.
- `sub6x9C_handler` (8C012FCC) : P8.1404.
- `TObjEnemy_init_from_enemy_entry`, `apply_saved_state`, `send_state_update` : une seule locale
  `StatusTimer` passée par valeur (P2.13) et `switch` à deux cas pour 9/11 et 10/12.
- `enemy_award_experience` (8C012884) : chaîne « EXP » lue à `tobjenemy_strings + 0x1F5` (P1.7),
  `0.8f` hors coup final. Ni nom ni type tiré des dumps : tout vient du code.
- `set_battle_params` (8C0121A0) : affectations chaînées `base = courant = valeur` (P8.47).
- `enemy_pack_tree_attach` (8C0123D8) : bornes constante d'abord (P8.840), `parent`/`prev` mis à
  zéro après les gardes. `enemy_pack_tree_unlink` (8C012630) : P8.1406 (macro).
- `TObjControl::run_task` (8C01312C) : 20 slots virtuels de l'objet piloté (premier enfant +0x14).

### TWindowDD

- `resolve_selection_jp/en/es/de/fr` (8C2117A8, 8C211A70, 8C211D90, 8C2120B0, 8C2123D0) : P8.1407.
  es et de lisent la liste 111 et rendent 0x8E (en, fr : 113 et 0x90). Fonctions définies avant
  `word_select_get_entry` (appelée par `jsr`).

### TPlyOnCountOver

- 8C03BC9C (P8.1401), 8C03BE70 (pointeur sur la paire, `x = y = 0`), 8C03C024 (P8.1402),
  8C03C470 (seuil `long` dans le registre du niveau, sans l'aide `signed char`).

## Impasses (formes gardées sans `@addr`)

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C03BF1C | `player_compute_display_stats` | 8 octets (`add` avant `mova`) | corps de `build_display_stats` (qui correspond), appel déplié, `0.1f *`, locale `long`, conversion implicite ; compilateurs r3 et r3ide ; permute.py 3 000 essais, 8 → 8 |
| 8C03C350 | `TForceOperate::run_task` | 15 octets avec `get_entity_by_id(long)` (this/p échangés r13/r14) ; 43 avec la forme d'origine | locales en tête, retours anticipés, alias `self`, `if` imbriqués, champ `short`, cast `(unsigned short)` ; permute.py 3 002 essais, 15 → 15. L'`extu.w` avant le `jsr` dit un paramètre `long` (P2.48) |
| 8C2438C4 | `cmode_decode_obfuscated_value_raw` (TChallenge) | 16 octets | impasse P8.425 connue ; essayé : copie locale de `v` après `key`, calcul en place (`key = v; key >>= 16; key = (short)key; key &= 0xFFFF`), `long key = (short)…; key = lo16l(key)`, aide `cm_key` : l'image garde `v` en r13 et calcule la clé en r14 |

Non tentées : TChallenge 8C243C0C et 8C243DB0 (quatre décodages de la clé chacun, même impasse) ;
TWindowDD : les grosses (`data_load`, `append_word`, `build_text_*`, constructeur, `run_task`,
`open_list`, `return_to_parent_list`, `WS_Func_render`) et les quasi-correspondances de docs/181.

## permute.py

- 8C03BF1C : 3 000 essais (97 s), 8 octets au départ comme à l'arrivée.
- 8C03C350 : 3 002 essais (101 s), 15 octets au départ comme à l'arrivée.

## Patterns versés dans docs/45

P8.1400 à P8.1407 (nouveaux), lignes d'index après P8.1326.

## Points à vérifier par l'agent principal

- `TQuestKillPlayerTask` : le rappel (+0x24) reçoit le joueur (`PlayerCallback`). Le constructeur
  (dans un autre fichier) et la signature du rappel sont à revoir.
- `room_spawned_enemies_cleared(long, short)` concorde avec `signatures.csv` (`s16 room`).
- `get_entity_by_id` : l'appelant de 8C03C350 étend l'identifiant (paramètre `long` vu de là),
  alors que la preuve d'`entity.cpp` dit `u16`.
- `sub6x9C_handler` prend un `void *` dans la preuve (P8.1404).
- Vues locales aux preuves (non versées) : `ExpReceiver`, `EnemyFlagsV`, `EnemyStateV`,
  `ControlledV`, `BattleActor`, `PackNode` (TObjAction) ; `AreaPlayer`, `DropBox`, `DropEnemy`,
  `ItemDownload`, `Cmd6x60V3` (areas). Les champs de `TObjAction` ajoutés (+0x2C, +0x30, +0x3C,
  +0x54, +0x60, +0x184, +0x1B6, +0x1D4, +0x306, +0x324) viennent des accès du code.
- Numérotation des slots `V(n)` : dans `ControlledV` et `AreaPlayer`, il a fallu deux slots de plus
  ou de moins que le calcul `0x18 + 4·(n−4)` ; les offsets des appels sont vérifiés par la preuve.
- Noms locaux de globales : `tobjenemy_strings` (8C2EE678), `str_pso_001/002` (8C2919A1/AE).

## Contrôles

- `tools/run_proofs.sh` : 1 229 fichiers, 0 échec (13 120 fonctions recompilées).
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction.
- `python3 tools/match_units.py --check` : 0.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 29 nouvelles : 8C0121A0, 8C0123D8, 8C012630, 8C012884, 8C012AA8,
8C012CFC, 8C012E2C, 8C012EFC, 8C01312C, 8C03BC9C, 8C03BE70, 8C03C470, 8C163278, 8C16380C, 8C163D3C,
8C163D7C, 8C163EA8, 8C2117A8, 8C211D90, 8C2123D0. Toutes MATCH à `mw_compare.py`. Leurs étiquettes
`@addr` portent le nom de `functions.csv` (ou la méthode mangled de la même classe). **20/20 conformes.**
