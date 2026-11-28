# Phase 69 — lot 6 : unités sans fichier d'unité

Point d'étape : **lot arrêté** (budget d'usage). Six fichiers d'unité créés, **108 fonctions** prouvées
à l'octet, **2 unités complétées** (`TObjCity_Season_Board`, `TQuestListVM`). Suite complète et
`check_proofs_symbols` : voir « Vérifications ».

Plage P8 du lot : P8.405 à P8.409 utilisés (P8.410 à P8.419 libres). Compilateur : plug-in R3
(`// @compiler r3ide`) pour les six fichiers. Aucun fichier partagé modifié.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| `TObjCity_Season_Board` | 4/27 | 23 | **27/27** | `tests/mwshc/units/TObjCity_Season_Board.cpp` |
| `TAdDialing` | 1/13 | 9 | 10/13 | `tests/mwshc/units/TAdDialing.cpp` |
| `TQuestListVM` | 1/27 | 26 | **27/27** | `tests/mwshc/units/TQuestListVM.cpp` |
| `TWindowMainMenu` | 3/25 | 21 | 24/25 | `tests/mwshc/units/TWindowMainMenu.cpp` |
| `TObjAction_8C012008` | 23/52 | 18 | 41/52 | `tests/mwshc/units/TObjAction_8C012008.cpp` |
| `TObjAreaWarpEnding` | 8/44 | 11 | 19/44 | `tests/mwshc/units/TObjAreaWarpEnding.cpp` |

Les deux unités complètes portent `// @unit` ; les quatre autres gardent `// @unit-partial`.

## Faits marquants

- **TObjCity_Season_Board** : la plage réunit trois fichiers source probables (objets saisonniers,
  pool 8C335CF0 ; chargement du panneau, données 8C335F14 ; `TWindowSubLog`, nom 8C3364E8). Les
  chaînes de `njPrint` sont lues par `@stringBase0` + décalage constant : les 19 chaînes qui
  précèdent (noms d'affichage et noms de classes) sont recopiées dans l'ordre. Fabriques avec
  constructeur en ligne (`this` sur la pile). `city_season_board_select_event` déplie
  `city_season_events_clear_b`, défini plus haut. Variables de boucle déclarées dans chaque `for`.
  Tirages aléatoires écrits en ligne (P8.407).
- **TQuestListVM** : fonctions C à `this` explicite ; l'ordre des `case` de `update_state` fixe
  l'ordre des blocs (P7.13 : 15 avant 10, 18 avant 17) ; `switch` à cas vides pour les codes
  d'erreur de `buIsExistFile` (-1, -0xFF, -0xFD, -0xFB) et de `buAnalyzeBackupFileImage` (0, -0xDF,
  -0xE0, dans cet ordre) ; les cinq positions de fenêtres sont cinq `Vec2` séparés (P8.409) ;
  `strcmp` déplié à la main (P8.408) ; `ask_offer` garde `if (next != 10) … else …` dupliqué.
  Domaine des quêtes : aucune valeur de dump utilisée (tout vient du code).
- **TWindowMainMenu** : les commandes (`TWindowMainMenuCommand`) forment un autre fichier source
  (nom 8C325A48) ; dans le fichier de test elles sont définies **après** le menu, et les fonctions du
  menu dans l'ordre des adresses, sinon mwshc déplie `set_row_y` ou `create_commands` dans leurs
  appelants. `menu_row` est un `u16` lu par `(short)` ; `create_commands` prend un `long` (P8.405).
  Entrée mémorisée par rangée : pointeur `MenuSaved *s = &saved[row]`. `handle_confirm` (894 octets,
  14 sous-fenêtres) : ordre des `case` relevé dans la table de sauts, lecture de la valeur avant
  `menu_flags |= 4`, locaux `long i; short index; short value;` (P8.406), étiquette grisée testée par
  un inline `return !(flags & 1);` (`tst #1 ; movt`).
- **TAdDialing** : `draw_text_at` est déclaré `(float x, float y, const char *s, unsigned long
  color)` dans cette unité (préparation des arguments, P8.166) ; `online_dial_draw_status` a une table
  d'erreurs 0..13 avec `case 0` et `case 13` vides (P7.25) ; la chaîne vide `""` (stringBase + 27)
  vient de ce `switch`.
- **TObjAction_8C012008** : appel virtuel au slot +0x164 par une vue de classe à 88 slots (un cast de
  pointeur de fonction donne un autre code) ; `get_enemy_by_id` reprend la recherche dichotomique de
  `entity.cpp` (`__l_divs`) ; `enemy_group_move_last_child` place le cas « liste cible vide » d'abord.
- **TObjAreaWarpEnding** : `if ((float)(nbFrame - 1) < frame)` (opérandes dans cet ordre) pour les
  quatre `run_task` animés.

## Impasses (formes conservées sans `@addr`)

- `TAdDialing::run_task` (8C0EAA9C, 482 octets) : l'image garde les adresses des échelles et du
  centre dans r11..r13 (r10, r11 sauvés en plus). Essais : expression directe, inline `shrink` à
  pointeurs, inline par quadrilatère, pointeurs locaux `sx, sy, cx, cy` : les registres restent
  r4..r7. Non confié à `permute.py` (écart > 30 octets).
- `online_dial_draw_connecting_text` (8C0EB8FC, 2 octets) : ordre `mov r15,r1 ; sub r0,r14` contre
  `sub r0,r14 ; mov r15,r0`. Essais : `id + n - m`, `id + (n - m)`, `&id[n - m]`, ordre des
  déclarations de `a` et `b`. `permute.py` : 3 518 variantes, meilleur 2 octets.
- `TWindowMainMenuCommand_create` (8C18D240, 4 octets) : `this` et l'étiquette échangent r13/r14.
  Essais : étiquette déclarée en tête du constructeur, inline `new_label` (non déplié). `permute.py` :
  3 686 variantes, meilleur 4 octets (la recherche ne mute que le corps de la fabrique, pas le
  constructeur en ligne).
- `enemy_send_state_6x0A` (8C012E2C) : trame de 32 octets au lieu de 24 (8 octets libres en bas de
  pile). Essais : ordre des déclarations (corrige les décalages relatifs), inline
  `map_enemy_state_get` ou drapeau `ok` écrit en place, `nw` déclaré dans le bloc.
- `sub6x0A_handler` (8C012EFC) : l'image copie l'état par r14 (registre sauvé). Une forme essayée.
- Non tentés faute de budget : `online_connect_error_dialog` (906 octets) ; dans `TObjAction`,
  `set_battle_params`, `enemy_pack_tree_attach/unlink`, `enemy_award_experience`,
  `init_from_enemy_entry`, `apply_saved_state`, `send_state_update`, `sub6x9C_handler`,
  `TObjControl_run_task` ; 25 fonctions de `TObjAreaWarpEnding` (constructeurs, rendus,
  `editor_apply_params` et `obj_warp_load_assets`, qui lisent le pool 8C30BA00 par décalage).

## permute.py

| Adresse | Départ | Résultat | Essais |
|---|---|---|---|
| 8C0EB8FC | 2 octets | 2 octets | 3 518 (3 min, 2 processus) |
| 8C18D240 | 4 octets | 4 octets | 3 686 |
| 8C18CD70 | 2 octets | 33 octets (sur une copie d'avant P8.405) ; réglé ensuite à la main | 3 505 |

Aucune variante MATCH, aucune observation à pragma.

## Points à vérifier par l'agent principal

- Noms (P4.29) : les petites méthodes de `TObjAction` et des téléporteurs sont écrites en fonctions C
  sur des vues de structure (`ActorView`, `WarpObj`) ; les noms de `functions.csv` sont gardés.
- `TQuestListVM_ask_offer_data_8C342E94` (globals) recouvre cinq `Vec2` (`@sym` 8C342E94, 9C, A4,
  AC, B4 : `quest_vm_desc_pos`, …). Noms posés par `@sym` hors `globals.csv` :
  `quest_tmpbuf_owner_vm` (8C2ECEAB), `quest_vm_file_prefix` (8C2ECE70), `quest_vm_list_title(_ja)`
  (8C2ECEA1, 8C2ECE94), `main_menu_defs` (8C325BC0), `TWindowMainMenu_description_window_def`
  (8C325A18), `city_season_files` (8C336088), `city_season_board_files_*` (8C336038/58/78),
  `city_season_firework_area_color` (8C335D40), `dialing_init_table` (8C314324),
  `TWindowMainMenuCommand_text_pos` (8C325A6C).
- Découpage : `TObjCity_Season_Board` couvre trois fichiers source, `TWindowMainMenu` deux.
- `TQuestListVM_load_selected_file` charge le fichier `file_number + 1` (le .dat qui suit le .bin) :
  correspondance à l'octet, lecture à confirmer.

## Vérifications

- Suite complète (`tools/run_proofs.sh`) : 1 133 fichiers, 1 133 conformes, 0 échec, 0 erreur ; 9 307
  fonctions recompilées.
- `check_proofs_symbols -v` : 0 contradiction ; 69 « À RELIRE » antérieurs, aucun dans les six fichiers
  du lot.
- Auto-contrôle (graine 2026) : 20 fonctions tirées parmi les 108 ; adresse dans le lot, étiquette
  cohérente avec `functions.csv`, preuve MATCH : **20/20 conformes**.
