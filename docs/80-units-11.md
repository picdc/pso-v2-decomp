# 80 — Unités recompilées, lot 11 (phase 18, US1)

Phase 18, chantier US1 (spec `017-editors-classes-sdk-fields`, critère SC-001). Ce document garde la
chronologie, les recettes et les impasses. La synthèse des patterns est dans
[45](45-codegen-patterns.md) (P2.21, P3.13, P7.17, P8.21, P8.22 ajoutés ; P3.12 complété ; §9).

## 1. Bilan

| Mesure | Avant (phase 17) | Après | Écart |
|---|---:|---:|---:|
| Fonctions recompilées à l'octet | 4 749 | 4 870 | +121 |
| Octets du jeu recompilés | 14,18 % (255 010) | **15,17 %** (272 818 / 1 797 822) | +17 808 octets (objectif ≥ 15 %) |
| Unités complètes (`match_units.py`, avant régénération) | 530 | 532 | +2 (`TParticleEditor`, `unit_8C217F38`) |
| Fichiers `@unit` nouveaux (unités complètes attendues après régénération) | — | **34** | objectif ≥ 30 |
| Fichiers `@unit-partial` nouveaux | — | 2 | `TFogEditor`, `TCameraEditor` |
| Fichiers de preuve | 579 | 615 | +36 |

Les 33 petites unités sont des trous ou des segments faibles de `symbols/translation-units.csv` :
`match_units.py` les déclare « complete » (souvent `-> gap_…`), mais ne les compte comme unités
qu'après régénération du fichier (`tools/rebuild.sh`, que ce chantier n'a pas lancé, consigne).
Total attendu après régénération : environ 563 à 564 unités complètes (à confirmer, §8).

Commandes de fin (toutes vertes) :

```text
tools/run_proofs.sh      -> rc 0 ; files: 615  as expected: 615  failed: 0  errors: 0
                            byte-identical functions: recompiled 4870
python3 tools/match_units.py --check   -> 0
python3 tools/coverage.py --no-append   -> matched 4870, matched_bytes_pct 15.17, units_complete 532
```

Les 121 fonctions ont chacune une ligne dans `symbols/proofs.csv` (hypothèse « unité … recompilée
(phase 18, docs/80-units-11.md, build) ; relocations vérifiées par @sym »). Provenance : source
écrite d'après le désassemblage DC et l'export Ghidra de `build/ghidra-p18-1`. Confiance : preuve à
l'octet. Vérification : `python3 tools/mw_compare.py tests/mwshc/units/<fichier>.cpp`.

## 2. Méthode

1. Petites fonctions d'abord : unités à une ou deux fonctions manquantes, triées par taille ;
   une à trois corrections chacune (build de mars, `-O4`, `player_sonar` en `-O2`).
2. Grosses unités homogènes ensuite : les éditeurs de débogage restants (`TFogEditor`,
   `TCameraEditor`, `TParticleEditor`). Code simple (`njPrint`, manette, copies de structures),
   mais qui ne correspond qu'avec le plug-in R3 du 2 juin (`@compiler r3ide`).
3. Pour chaque fonction : désassemblage, export Ghidra, source, puis `mw_compare` avec les trois
   builds. Un script applique des variantes (`ancien ==== nouveau`) et garde celles qui
   correspondent ; un autre permute des lignes encadrées par `//PERM{ … //}PERM` (seul le premier
   bloc est lu : retirer les anciens marqueurs).
4. Une fonction qui résiste après une dizaine d'essais reste sans `@addr` (commentaire à sa place),
   et l'unité est marquée `@unit-partial`.
5. `TParticleEditor` en dernier, pour passer 15 % : 19 fonctions, 5 696 octets, 19/19 en quatre
   itérations (P7.17, P3.12, P8.21, puis `&particle_entries`).

## 3. Unités ajoutées

### 3.1 Complètes (`@unit`, 34)

| Unité | Build | Fonctions | Point notable |
|---|---|---:|---|
| `TParticleEditor` | r3ide | 19 (+ dtor, `print_row1/5/6/7`, `create`, `render_shadows` déjà prouvés) | 5 696 octets ; table locale de 11 pointeurs de membres (`__ptmf_scall`) ; gabarits `@N` vérifiés par `@sym` (P8.21) ; bornes en ternaire (P3.12) ; branche courte en tête (P7.17) |
| `flash_reg` | mars | 5 | accesseurs du registre flash |
| `item_scene`, `window_ctrl_system`, `serial_access_key` | mars | 3 chacune | `window_overlaps_hud_windows` veut `== 0` (P7.17) |
| `current_map_area`, `crc32_display`, `battle_score`, `snd_bgm_volume`, `npc_area_state`, `map_set_counts`, `current_area`, `dlist`, `area_object_assets`, `safe_strnlen`, `char_file_flags`, `opening_movie_mode`, `item_entry_ctors` | mars | 2 chacune | `safe_strnlen` : étiquette `_safe_strnlen` |
| `player_sonar` | mars, `-O2` | 2 | à `-O4`, la copie de structure passe par un temporaire commun |
| `online_dialing_number` | mars | 1 | tampon de format déclaré en premier |
| `make_drop_item_id` | mars | 1 | variable de résultat explicite |
| `tech_resta_heal` | mars | 1 | `float *p = …; float v = *p + (float)(level * 5);` |
| `shortcut_icon` | mars | 1 | `unsigned char *p++` |
| `user_search_result_remove` | mars | 1 | ancien blocage de la phase 15 levé : `e = user_search_results; e += i;` |
| `demo_camera_origin` | mars | 1 | rotation entière (`long roll`) |
| `map_sets_flags` | mars | 1 | deux fonctions inline identiques |
| `item_equip_effect_particle`, `spread_gun_b_effect`, `overwrite_save_notice_close`, `online_fee_notice_close`, `send_entity_stat`, `player_motion_a9`, `stat_line_part_fill`, `player_room_dist` | mars | 1 chacune | `player_room_dist` : distance dans un flottant local avant la comparaison |

### 3.2 Partielles (`@unit-partial`, 2)

| Unité | Prouvé | Manque |
|---|---|---|
| `TFogEditor` (r3ide) | 32/34 fonctions, 7 128 octets dans l'unité | `edit_table_scroll` 8C116FBC, `build_preview_table` 8C1181FC |
| `TCameraEditor` (r3ide) | 13/14 fonctions (17/18 avec les preuves existantes), 4 264 octets dans l'unité | `find_nearest_camera_set` 8C0A46F0 |

Recettes des éditeurs :

- `TFogEditor` : paramètres de brouillard de 0x40 octets (mode, couleur, densité, vitesse de
  lien, compte, 8 valeurs, 8 clés) ; éditeur de 0x840 octets. Classes de champs d'édition locales
  `vt8C26D21C` et dérivées (surcharges `v01`…`v05` déclarées pour éviter les classes abstraites ;
  la classe entière a un `format[12]`, taille 0x20). `#pragma inline_depth(3)` pour
  `button_repeat` dans `read_*` dans `edit_slider` (P3.13). Ordre des paramètres de
  `draw_diamond`/`draw_polygon` (P2.21). `GraphRange` copié en structure (4 flottants) ;
  `freq2 = width2 = 0` (ordre de l'affectation en chaîne) ; `n--; key[n] = …` et non
  `key[n - 1]` ; `rot.x = …` champ par champ.
- `TCameraEditor` : entrée de caméra de 0x60 octets (nom, paramètres de 0x48, comportement +0x5C) ;
  `TCameraBehaiv` (drapeaux +4, mode +0x34, position +0x3C, réglages +0x54…, fov +0x64, cible
  +0x6C, type +0x98, niveau +0x9C, mode d'angle +0xA0). Structure rendue par une inline
  (`target_player_pos`, P3.13) ; `move_by_dpad(&target, &pos)` reçoit une adresse non lue
  (P2.21) ; `orbit_by_pad(short x, short y)` ; `print_status` avec un tableau local de trois noms
  et un `switch` sur le mode d'angle ; `strcmp` inline dans `find_entry_by_name`.
- `TParticleEditor` : entrée de particule de 0x98 octets (nom, fonction, effet, 12 flottants,
  deux entiers, 4 + 6 + 4 flottants, 16 octets de drapeaux) ; 0x200 entrées en
  `particle_entries` (8C47FC00) ; état partagé 8C47FC04 (mode, motif, copie d'entrée).
  `print_float`/`print_int` éditent un chiffre à la fois (curseur, `powf(10, n)`) ; l'image veut
  `d *= powf(…); *v += d;` pour les flottants mais `*v += d * (long)(…)` pour les entiers.

## 4. Choix du compilateur

- Build de mars : les 33 petites unités.
- Plug-in R3 du 2 juin (`r3ide`) : les trois éditeurs. Avec mars, `TParticleEditor` donne 12/19
  (constructeur, lignes d'édition : ordonnancement des adresses).

## 5. Blocages

### 5.1 Levé

| Fonction | Recette |
|---|---|
| `user_search_result_remove_at` 8C217F8C (phase 15) | pointeur posé puis avancé en deux instructions (`e = base; e += i;`) |

### 5.2 Restants

| Fonction | Octets | Écart | Essais |
|---|---:|---|---|
| `TFogEditor::edit_table_scroll` 8C116FBC | — | `scroll.count` en +0xD0 incrémenté par la forme « pointeur » ; mwshc donne la forme directe sous 0x100 (P8.22) | plusieurs écritures du champ (typé, pointeur local, décalage brut) ; cause non trouvée |
| `TFogEditor::build_preview_table` 8C1181FC | 17 | mode 4 : registres de la largeur, de la fréquence, du compte, de la phase et de l'indice permutés | permutation automatique (20 → 20), affectations en chaîne, ordres de déclaration |
| `TCameraEditor::find_nearest_camera_set` 8C0A46F0 | 18 | `strcmp` inline : pointeur de fin (r5) et caractère courant (r4) échangés | plusieurs formes de la boucle ; la même inline correspond dans `find_entry_by_name` |
| `find_door_key_by_id` 8C082360 (`unit_8C08233C`) | 4 | registres | plusieurs écritures |
| `symbol_chat_has_corner_object` 8C21F9D8, `symbol_chat_count_corner_objects` 8C21FA68 | — | `mov.w` puis deux `extu.w` et un `extu.b` que mwshc n'émet pas | types `short`, `unsigned short`, `char` |
| `motion_point_table_get_frame` 8C119558 | — | registres de `pas * i` | plusieurs écritures |

## 6. Contradictions entre preuves et symboles

- 8C0A8D08 et 8C0A8ED8 : `functions.csv` dit `debug_menu_print_float_value` et
  `debug_menu_print_int_value` (fonctions libres) ; la preuve en fait des méthodes de
  `TParticleEditor` (`this` en r4, non lu) : `print_float(float *v, FloatField *f, long row,
  unsigned long mask)` et `print_int(long *v, IntField *f, long row, unsigned long mask)`. Signature
  à reprendre par l'agent des signatures.
- 8C0A82F4 (`update_editor`) : l'image passe `&particle_entries` (adresse de la variable pointeur,
  8C47FC00) à `save_host_file`, et non le tableau. Le code d'origine sauve donc la mauvaise zone :
  défaut du jeu, reproduit tel quel.
- 8C0A811C : le constructeur remplit les 0x200 entrées avec l'entrée par défaut (8C30F664) quand le
  compte chargé est nul ; `particle_entries_load` (8C0A98AC) divise la taille du fichier par 0x98
  avec `__l_divu`.

## 7. Auto-contrôle (20 fonctions, graine 2026)

Tirage `random.seed(2026); random.sample(lignes phase 18 de proofs.csv, 20)`, puis recompilation
du fichier et lecture de la ligne `mw_compare`.

| Adresse | Fonction (`functions.csv`) | Fichier | Build | Résultat |
|---|---|---|---|---|
| 8C116348 | TFogEditor_dtor | TFogEditor | r3ide | MATCH (8/8 relocations) |
| 8C1186C8 | TFogEditor_graph_x | TFogEditor | r3ide | MATCH (0/0) |
| 8C033ED8 | set_texture_if_present | area_object_assets | mars | MATCH (1/1) |
| 8C033EF4 | current_area_load_object_assets | area_object_assets | mars | MATCH (2/2) |
| 8C23D640 | flash_reg_get_n1 | flash_reg | mars | MATCH (1/1) |
| 8C1E7C7C | get_access_key_buffer | serial_access_key | mars | MATCH (1/1) |
| 8C115F8C | TFogEditor_create | TFogEditor | r3ide | MATCH (3/3) |
| 8C100EE8 | snd_adxt_set_effect_stream_volume | snd_bgm_volume | mars | MATCH (2/2) |
| 8C116F84 | fog_table_find_key_index | TFogEditor | r3ide | MATCH (0/0) |
| 8C1C592C | spread_gun_b_create_effect | spread_gun_b_effect | mars | MATCH (2/2) |
| 8C0A5A04 | demo_camera_set_origin | demo_camera_origin | mars | MATCH (1/1) |
| 8C23D5E0 | flash_reg_get_mt | flash_reg | mars | MATCH (1/1) |
| 8C01C440 | crc32_compute | crc32_display | mars | MATCH (0/0) |
| 8C0A9090 | TParticleEditor_print_row0 | TParticleEditor | r3ide | MATCH (2/2) |
| 8C1F1E34 | overwrite_save_notice_close | overwrite_save_notice_close | mars | MATCH (3/3) |
| 8C03C710 | current_area_release_enemy_assets | current_area | mars | MATCH (2/2) |
| 8C01C434 | display_test_is_active | crc32_display | mars | MATCH (1/1) |
| 8C04AF78 | send_update_entity_stat | send_entity_stat | mars | MATCH (1/1) |
| 8C186F5C | map_sets_clear_all_flags | map_sets_flags | mars | MATCH (2/2) |
| 8C0E9E28 | check_opening_movie_files | opening_movie_mode | mars | MATCH (3/3) |

Résultat : **20/20** à l'octet. Les noms de l'échantillon décrivent le code lu ; aucune
contradiction dans l'échantillon (les deux du §6 sont hors tirage).

## 8. Points pour l'agent principal

1. Régénérer `symbols/translation-units.csv` et la couverture (`tools/rebuild.sh`) : les 33 petites
   unités deviennent des segments prouvés ; vérifier le total (environ 563 à 564 unités complètes).
2. Fichiers `@unit-partial` de ce lot : `TFogEditor` (2 fonctions), `TCameraEditor` (1).
3. Signatures de 8C0A8D08 et 8C0A8ED8 à corriger (§6).
4. US3 : `TFogEditor.cpp` déclare localement les classes de champs `vt8C26D21C`, `vt8C26D1DC`…
   (aucun nouveau fichier `units/vt8C*.cpp`) ; l'étiquette `@addr 8C1185B4
   edit_slider__10TFogEditorFP10vt8C26D21C` contient ce nom : si la classe est renommée, mettre à
   jour la classe et l'étiquette ensemble.
5. Les symboles `@117`…`@128`, `@156`, `@302` de `TParticleEditor.cpp` dépendent de la numérotation
   de mwshc : ne pas réordonner le fichier sans relever les nouveaux numéros (P8.21).
6. Aucun téléchargement. Aucun commit.

## 9. Fichiers touchés

- `tests/mwshc/units/` : 36 nouveaux fichiers (§3).
- `symbols/proofs.csv` : 121 lignes ajoutées en fin de fichier.
- `docs/45-codegen-patterns.md` : P2.21, P3.13, P7.17, P8.21, P8.22 ajoutés ; P3.12 complété ;
  index rapide (3 lignes) ; §9 (8C217F8C résolu, quatre écarts nouveaux) ; note de bilan.
- `docs/80-units-11.md` : ce document.
