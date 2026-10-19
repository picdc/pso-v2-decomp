# 78 — Unités recompilées, lot 10 (phase 17, US3)

Phase 17, chantier US3 (spec `016-fields-types-units-states`, critère SC-003). Ce document garde la
chronologie, les recettes et les impasses. La synthèse des patterns est dans
[45](45-codegen-patterns.md) (P4.17 complété, P6.12, P8.19, P8.20, §9).

## 1. Bilan

| Mesure | Avant (phase 16) | Après | Écart |
|---|---:|---:|---:|
| Fonctions recompilées à l'octet | 4 633 | 4 749 | +116 |
| Octets du jeu recompilés | 13,15 % (236 472) | **14,18 %** (255 010 / 1 797 822) | +18 538 octets (objectif ≥ 14 %) |
| Unités complètes (`match_units.py`, avant régénération) | 493 | 494 | +1 (`TLightEditor`) |
| Unités complètes attendues après régénération de `translation-units.csv` | 493 | **530** | **+37** (objectif ≥ 30) |
| Fichiers de preuve | 540 | 579 | +39 nouveaux, 1 modifié (`TWindowEff.cpp`) |

Les 36 autres unités sont des trous à une fonction (`gap;label=fonction` dans
`symbols/translation-units.csv`) : `match_units.py` ne les compte pas tant que le fichier n'est pas
régénéré. `tools/translation_units.py` fait d'une source `// @unit` prouvée un segment fixe
(`proof=1;cut=proof`), comme pour `areas_8C122B9C` en phase 16 ; après `tools/rebuild.sh`, elles
comptent comme unités complètes (à confirmer par l'agent principal, §8).

Commandes de fin (toutes vertes) :

```text
tools/run_proofs.sh      -> rc 0 ; files: 579  as expected: 579  failed: 0
                            byte-identical functions: recompiled 4749
python3 tools/match_units.py --check   -> 0
sans les builds R3 (MWSHC_R3_DIR=/x MWSHC_R3IDE_PLUGIN=/x) -> 440 as expected, 139 skipped, 0 failed
python3 tools/coverage.py --no-append   -> matched 4749, matched_bytes_pct 14.18
```

Les 116 fonctions ont chacune une ligne dans `symbols/proofs.csv` (hypothèse « unité … recompilée
(phase 17, docs/78-units-10.md, build) ; relocations vérifiées par @sym »).

## 2. Méthode

1. Liste des unités à une fonction manquante (`match_units.status(True)`, trous compris), tri par
   taille : 36 petites fonctions écrites en série (une ou deux corrections chacune).
2. Recherche de grosses unités homogènes : les éditeurs de débogage (`TLightEditor`, 4 108 octets ;
   `TGroupSetEditor`, 7 544 ; `TGroupEnemySetEditor`, 7 558) sont du code simple (`njPrint`,
   manette, copies de structures) et très répétitif.
3. Pour chaque fonction : désassemblage, export Ghidra (référence), source, puis
   `tools/mw_compare.py` avec les trois builds (script `try3`). Les éditeurs de pose ne
   correspondent qu'avec le plug-in R3 (`select_block`, `draw`, `grab_nearest_object` échouent avec
   mars et le 12 mai).
4. Ordres de déclaration : un script permute les déclarations encadrées par `//PERM{ … //}PERM`
   et garde le premier ordre qui correspond (P8.20).
5. Une fonction qui résiste après une dizaine d'essais reste sans `@addr` (commentaire à sa place)
   et l'unité est marquée `@unit-partial`.

## 3. Unités ajoutées

### 3.1 Complètes (`@unit`, 37)

| Unité | Build | Fonctions | Point notable |
|---|---|---:|---|
| `TLightEditor` | mars | 10 (+ dtor déjà prouvé) | 4 058 octets ; statiques locales `static long sel = 0;` (P4.17), tableau local `float c[3]` ; deux recopies identiques de la lumière (`Vec3f`, `Color4f`) ; `njPrint` à flottant variadique (P2.11) |
| `player_get_run_motion_speed` | mars | 1 | — |
| `keyboard_control_reset_soft_cursor`, `int_list_init_capacity`, `symbol_chat_face_type_cursor_index`, `LobbyPlayerData_ctor`, `vmu_lcd_clear_busy_drive`, `dp_program_found`, `chara_making_class_select_open`, `cmode_stage_message_reset`, `entity_collision_flag2_is_set`, `quest_vm_download_server_get_status`, `enemy_lookat_camera_release`, `char_file_save_if_requested`, `bank_item_clear`, `game_end_on_fade_out`, `spread_gun_b_create_hit_effect`, `camera_manual_button_held`, `camera_is_near_object`, `enemy_draw_select_render_state`, `quest_trigger_params_init`, `char_to_upper_latin1`, `visual_config_reset_color_and_code`, `display_test_run_if_enabled`, `ending_on_fade_done`, `guild_card_file_load_at_boot`, `item_shoot_particle_create_type4`, `int_list_remove_swap`, `quest_floor_maps_reset`, `set_event_or_flags`, `page_selector_set_page` | mars | 1 chacune | premier essai |
| `quest_fetch_byte` | mars | 1 | octet rendu en `char` (pas d'`extu.b`) |
| `request_quest_start_no_dat_8C2091B4` | mars | 1 | deux affectations séparées (l'affectation en chaîne permute r1/r3) |
| `symbol_chat_select_saved_entry` | mars | 1 | `(Entry *)((char *)part2 + 0x86C) + i` (le membre tableau inverse l'ordre des `add`) |
| `random_index_bag_next` | mars | 1 | `if (b->last < b->pos)` (ordre des chargements) |
| `user_search_result_ctor` | mars | 1 | constructeur à tableau membre de 8 objets (`__construct_array`, P4.7) |
| `char_file_has_serial_and_key` | mars | 1 | accesseurs inline `long first_serial()` (double `extu.b`, P5.5) ; `!= 0` en `subc` |

### 3.2 Partielles (`@unit-partial`, 2 fichiers nouveaux, 1 modifié)

| Unité | Prouvé | Manque |
|---|---|---|
| `TGroupSetEditor` (r3ide) | 35 fonctions, 6 672 octets | `select_nearest_block` 8C08D1A4, `find_free_entry` 8C08DC0C, `find_nearest` 8C08DC98, `count_floor` 8C08DE70, `count_object_sets_in_room` 8C08DEFC |
| `TGroupEnemySetEditor` (r3ide) | 34 fonctions, 6 688 octets | `select_nearest_block` 8C08F778, `find_free_entry` 8C090260, `find_nearest` 8C0902EC, `count_floor` 8C090470, `count_enemy_sets_in_room` 8C0904FC |
| `TWindowEff` (modifié) | + `run_task` 8C22B7FC | `render` 8C22B8A0 |

Recettes des éditeurs de pose :

- Entrée de pose `SetEntry` (0x44 octets : type, mot, corps de 0x3C copié dans l'éditeur en +0xC0,
  objet +0x40) ; entrée d'ennemi `EnemyEntry` (0x48 : corps de 0x40 en +0xBC, objet +0x44).
- Inline « entrées de l'étage » : `long f = current_floor; if (f > 17) return 0; long n = 0; for
  (long i = 0; i < f; i++) n += counts[i]; return &sets[n];` ; comptes en `long` (avec
  `unsigned long`, mwshc compare en `cmp/hi`).
- Comparaison `e->type != -1` sur un `short` : `mov #-1 ; exts.w` hors de la boucle.
- Menu de 14 commandes : tableau global de chaînes défini **entre** `draw` et `draw_command`
  (ordre du pool `@stringBase0`) ; `switch` à table de sauts dont les `case` suivent l'ordre des
  blocs de l'image (3, 4, 6, 1, 5, 7…13 ; P7.13).
- Copie des mots de travail de l'objet : décalage brut (P8.19).
- `Command_Load`/`LoadAll` : déclarations groupées et bloc d'erreur en `else` (P8.20).
- `create_by_type` d'ennemi : la création ne reçoit qu'un argument (`r5` n'est pas écrit).
- `select_enemy_type` : `for (…; n++, c++) if (c->type == type)` ; la version objets veut
  `c++, n++` et `type == c->type` (ordre des incréments et des opérandes).
- `count_object_types` : `for (; c; c++) { if (!c->create) break; … }` (test du pointeur en bas).

## 4. Choix du compilateur

- Build de mars : 37 fichiers (toutes les unités complètes, dont `TLightEditor`), `TWindowEff`.
- Plug-in R3 du 2 juin (`r3ide`) : `TGroupSetEditor`, `TGroupEnemySetEditor` (les builds de mars
  et du 12 mai échouent sur 4 à 12 fonctions, ordonnancement des adresses avant les constantes).

## 5. Blocages

### 5.1 Levé

| Fonction | Recette |
|---|---|
| `TWindowEff::run_task` 8C22B7FC (phase 16) | alpha passé par une variable locale `float al = 1.0f` : le produit `al * 254.0f` est replié, la conversion reste (`ftrc`) (P6.12) |

### 5.2 Restants

| Fonction | Octets | Écart | Essais |
|---|---:|---|---|
| `select_nearest_block` des deux éditeurs | 166 + 164 | registres r9/r12/r13 permutés (table, bloc courant, meilleur) | 720 ordres de déclaration, trois formes de boucle |
| feuilles `find_free_entry`, `find_nearest`, `count_floor`, `count_*_in_room` des deux éditeurs | 1 228 | r5/r6 permutés autour de l'inline des étages ; la même inline correspond dans les fonctions non feuilles | quatre formes d'inline, permutations des locaux, trois builds |
| `TWindowEff::render` 8C22B8A0 | 288 | l'image a un mot de pool de plus et charge demi-largeur, échelle et demi-hauteur avant de multiplier | tableau `float q[8]`, quatre ordres d'écriture |
| `is_edit_mode` 8C03D67C (trou) | 30 | l'image garde deux `rts` ; mwshc fusionne par `bra` | `if`/`else`, `return 0` en tête, `&&`, `-O2`/`-O3`, trois builds |
| `battle_param_load` 8C179A10 (ancien) | 160 | ré-essayé avec P8.19 (adresse de structure, décalage brut, tableaux) : l'image garde `d * 0x1200` commun aux deux blocs de 0x1200 | quatre formes, sans gain |
| constructeurs `TOMineIcon01..04`, `TObjNpcMoja`/`Bringer`, `TODoorMachine01::render`, `TObjBoss2RaftSplash`, `__sinit` de `TBoss4Type3` | — | non retentés dans ce lot (priorité aux octets) | voir [73](73-units-9.md) |

## 6. Contradictions entre preuves et symboles

- 8C08DE0C : `functions.csv` dit `TObjRoomId_print_room_id` ; la preuve en fait une fonction libre
  `group_set_editor_print_if_selected(obj, x, y, texte)` : `njPrint` en vert si `obj` est l'objet
  édité (8C47A8A4). Le rôle reste compatible (appelée par les objets de pièce) ; nom non reporté.
- 8C090460 : `signatures.csv`/Ghidra disent `void enemy_set_editor_is_selected(void)` ; le code rend
  `objet édité == r4` (`cmp/eq ; movt`) : `long f(TObject *o)`. Signature à corriger par US2.
- 8C0C57E8 : appelé avec `(Vec3f *, float)` (sphère de débogage, corps vide) ; les preuves le
  déclarent `debug_draw_sphere_stub`.
- 8C1C833C (`ItemData_clear`), 8C01D5E8 (`entity_reserve_enemy_ids`) : rôles confirmés par les
  preuves (`bank_item_clear`, éditeur d'ennemis).

## 7. Auto-contrôle (20 fonctions, graine 2026)

Tirage `random.seed(2026); random.sample(lignes phase 17 de proofs.csv, 20)`, puis recompilation
du fichier et lecture de la ligne `mw_compare`.

| Adresse | Fonction (`functions.csv`) | Build | Résultat |
|---|---|---|---|
| 8C08F3F0 | TGroupEnemySetEditor_draw_type | r3ide | MATCH |
| 8C08BD9C | TGroupSetEditor_leave | r3ide | MATCH |
| 8C08DDA8 | object_set_entry_clear | r3ide | MATCH |
| 8C08DDB0 | TGroupSetEditor_select_object_type | r3ide | MATCH |
| 8C0A7274 | camera_manual_button_held | mars | MATCH |
| 8C220AE4 | symbol_chat_face_type_cursor_index | mars | MATCH |
| 8C08F104 | TGroupEnemySetEditor_draw_work | r3ide | MATCH |
| 8C09B130 | visual_config_reset_color_and_code | mars | MATCH |
| 8C0900BC | enemy_create_by_type | r3ide | MATCH |
| 8C184E80 | vmu_lcd_clear_busy_drive | mars | MATCH |
| 8C134394 | TLightEditor_edit_group2 | mars | MATCH |
| 8C134C6C | TLightEditor_draw_light_direction | mars | MATCH |
| 8C133B40 | TLightEditor_enter | mars | MATCH |
| 8C08D054 | TGroupSetEditor_grab_nearest_object | r3ide | MATCH |
| 8C193430 | page_selector_set_page | mars | MATCH |
| 8C133BD0 | TLightEditor_update_editor | mars | MATCH |
| 8C133A98 | TLightEditor_ctor | mars | MATCH |
| 8C2091B4 | request_quest_start_no_dat_8C2091B4 | mars | MATCH |
| 8C151268 | entity_collision_flag2_is_set | mars | MATCH |
| 8C0521FC | keyboard_control_reset_soft_cursor | mars | MATCH |

Résultat : **20/20** à l'octet (relocations vérifiées). Les noms de l'échantillon décrivent le
code ; remarque de signature : 8C08DDA8 est une méthode (`this` en r4 inutilisé).

## 8. Points pour l'agent principal

1. Régénérer `symbols/translation-units.csv` et la couverture (`tools/rebuild.sh`) : 36 trous à une
   fonction deviennent des unités prouvées ; vérifier le total attendu (530 unités complètes).
2. Fichiers `@unit-partial` de ce lot : `TGroupSetEditor`, `TGroupEnemySetEditor` (5 fonctions
   chacun), `TWindowEff` (rendu).
3. Signature de 8C090460 à corriger (§6). Aucun téléchargement. Aucun commit.
4. Les symboles `sel$N`/`init$N` de `TLightEditor.cpp` dépendent de la numérotation de mwshc : ne
   pas réordonner le fichier sans relever les nouveaux numéros (`sh-elf-objdump -r`).

## 9. Fichiers touchés

- `tests/mwshc/units/` : 39 nouveaux fichiers (§3), `TWindowEff.cpp` modifié.
- `symbols/proofs.csv` : 116 lignes ajoutées en fin de fichier.
- `docs/45-codegen-patterns.md` : P6.12, P8.19, P8.20 ajoutés ; P4.17 complété ; index rapide
  (3 lignes) ; §9 (`TWindowEff::run_task` résolu, deux écarts nouveaux) ; note de bilan.
- `docs/78-units-10.md` : ce document.
