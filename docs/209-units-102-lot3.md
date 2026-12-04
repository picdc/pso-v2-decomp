# 209 — Unités (phase 105), lot 3 : anciennes impasses du jeu

_Sous-agent mwshc du lot 3, worktree `phase105-3`. 141 fonctions sans preuve ni `near`, 51 838 octets.
La structure d'abord, puis les formes de la phase 104, puis les lectures mortes. 2026-12-04._

## Bilan

- **+101 fonctions** sur 141 recompilées à l'identique (38 512 octets d'après les tailles du brief).
- **2 anciennes `near`** hors brief levées au passage : 8C062018 et 8C063E68 (`TObjEneBm5Wolf.cpp`).
- **32 `near`** nouvelles, avec l'écart et les formes essayées. **8 impasses** sans source C.
- **Patterns** : P8.2240 à P8.2259 (20). Ils lèvent ou réfutent P8.398, P8.465, P8.469 et P8.1201.
- `tools/run_proofs.sh` (worktree) : 1 367 fichiers, 0 échec, 14 535 fonctions identiques, 30 contre-épreuves. `check_proofs_symbols.py -v` : 0 contradiction.
- Trois fichiers créés : `gap_8C206CE0.cpp`, `is_edit_mode.cpp`, `lobby_sync_clock_from_rtc.cpp`.

## Par fichier

Entre parenthèses : octets d'écart mesurés par `tools/mw_compare.py`.

| Fichier | Lot | Passées | Reste (`near` ou impasse) |
|---|---:|---:|---|
| `TPlayerBattleCtrl.cpp` | 6 | 6 | — |
| `TObjEneBm5Wolf.cpp` | 3 | 3 | — |
| `TObjBoss1MokoHill_SoloM.cpp` | 7 | 6 | 8C0CC604 (30) |
| `TWindowFukidasi.cpp` | 3 | 1 | 8C0DF510 (143), 8C0E0E2C (236) |
| `TObjWarpBoss_8C1E7C88.cpp` | 9 | 8 | 8C1EB5B0 (15) |
| `TBoss4Type2.cpp` | 3 | 3 | — |
| `TWindowKeyBoardBase.cpp` | 8 | 8 | — |
| `TFogCtrl.cpp` | 4 | 3 | 8C121E6C (290) |
| `TObjCMAssignMenu.cpp` | 2 | 1 | 8C09A294 (14) |
| `vt8C26C9D0.cpp` | 2 | 2 | — |
| `TObjEneGyaranzo.cpp` | 2 | 2 | — |
| `TDeadSpot.cpp` | 2 | 1 | 8C107B18 (415) |
| `TBoss4DarkFalz.cpp` | 4 | 4 | — |
| `TItemDrop.cpp` | 5 | 4 | 8C21A4C0 |
| `TWindowHelpItem.cpp` | 5 | 4 | 8C1D74F8 (10) |
| `TObjLight.cpp` | 1 | 1 | — |
| `gap_8C206CE0.cpp` | 4 | 3 | 8C206E48 (140) |
| `TObjEneLappy.cpp` | 2 | 2 | — |
| `TObjEnemyCustom.cpp` | 2 | 2 | — |
| `TChallenge.cpp` | 2 | 2 | — |
| `TWindowDD_WS_ScrollBar.cpp` | 1 | 0 | 8C2159D0 (688) |
| `TOContainerAncientEnemy.cpp` | 4 | 4 | — |
| `TWindowDuelResult.cpp` | 2 | 2 | — |
| `TObjEneBeast.cpp` | 1 | 1 | — |
| `TObjEneNanoDrago.cpp` | 1 | 0 | 8C0BFBC8 (38) |
| `scif.cpp` | 5 | 0 | 8C2063AC, 8C2063E0, 8C2064CC, 8C20656C, 8C206654 |
| `TObjEneMoja.cpp` | 1 | 1 | — |
| `TAdGuideButton.cpp` | 1 | 1 | — |
| `str_csnVector.cpp` | 1 | 1 | — |
| `TObjTombstone.cpp` | 1 | 0 | 8C252DE4 (540) |
| `TOTrapAncient02R.cpp` | 2 | 2 | — |
| `TFontSmallHelp.cpp` | 1 | 1 | — |
| `TODoorMachine01.cpp` | 1 | 0 | 8C162400 (173) |
| `TObjEneDD_ST_8C05C01C.cpp` | 2 | 0 | 8C05C54C (9), 8C05C638 (9) |
| `slime_anim.cpp` | 1 | 0 | 8C1001B8 (378) |
| `TRelFileHolder.cpp` | 2 | 1 | 8C105264 (19) |
| `TOMineIcon02.cpp` | 1 | 1 | — |
| `TGroupSetEditor.cpp` | 2 | 2 | — |
| `TObjEneMe1CanadinLeader.cpp` | 2 | 2 | — |
| `TOExplosiveMachine.cpp` | 2 | 2 | — |
| `unit_8C05F9CC.cpp` | 1 | 0 | 8C0600D8 (68) |
| `TEffFreeze.cpp` | 1 | 1 | — |
| `TWindowSubCustomSelect.cpp` | 1 | 0 | 8C19962C (9) |
| `TPhotonYoulla.cpp` | 1 | 1 | — |
| `TWindowChallengeResult.cpp` | 1 | 0 | 8C259390 (34) |
| `TTcpSocket.cpp` | 1 | 1 | — |
| `TBoss2Joint.cpp` | 1 | 1 | — |
| `TOKurage.cpp` | 1 | 1 | — |
| `lobby_sync_clock_from_rtc.cpp` | 1 | 0 | 8C088000 (216) |
| `TCameraEditor.cpp` | 1 | 0 | 8C0A46F0 (18) |
| `TWindowMenuIconLine.cpp` | 2 | 2 | — |
| `TTecLuker.cpp` | 1 | 0 | 8C0B4758 (2) |
| `subcommand_handlers_8C1951DC.cpp` | 2 | 0 | 8C19547C (3), 8C1957F4 (3) |
| `TWindowMainMenu.cpp` | 1 | 0 | 8C18D240 (4) |
| `gap_8C0C526C.cpp` | 5 | 0 | 8C0C52F4 (41), 8C0C532C (11), 8C0C5344 (44), 8C0C5648 (5), 8C0C5658 (14) |
| `unit_8C09ED28.cpp` | 1 | 0 | 8C09ED28 (19) |
| `TWindowSubComCard.cpp` | 1 | 1 | — |
| `TItemProUnit.cpp` | 2 | 2 | — |
| `THeap.cpp` | 1 | 1 | — |
| `TWindowMenuInfomation.cpp` | 1 | 1 | — |
| `TItemShootGun.cpp` | 1 | 1 | — |
| `gap_8C23A0D4.cpp` | 2 | 0 | 8C23A0D4, 8C23A114 |
| `is_edit_mode.cpp` | 1 | 1 | — |

## Fonctions essayées

« structure » : source réécrite d'après le désassemblage, sans forme particulière notée.

| Adresse | Fonction | Résultat | Forme |
|---|---|---|---|
| 8C24DBC4 | `TPlayerBattleCtrl_state_announce` | identique | structure |
| 8C24DFE0 | `TPlayerBattleCtrl_state_result` | identique | structure |
| 8C24E8E0 | `battle_rules_apply_quest_rules` | identique | structure |
| 8C24F1F8 | `battle_compute_rankings` | identique | structure |
| 8C24F77C | `TPlayerBattleCtrl_mode_init` | identique | structure |
| 8C24FDB0 | `battle_show_score_and_start` | identique | P8.2256 |
| 8C0623C8 | `TObjEneBm5Wolf_state_circle_target` | identique | P8.2255 |
| 8C062D00 | `TObjEneBm5Wolf_state_charge` | identique | structure |
| 8C063214 | `TObjEneBm5Wolf_state_stalk` | identique | structure |
| 8C0CC604 | `boss1_mound_mesh_build` | 30 octets | 30 octets, registres de la derniere boucle. Essayes : ordre des declarations, boucles separees, compteurs propres, pointeurs (80 a 90 formes), permute.py 3 minutes. |
| 8C0CCB60 | `mound_belt_scroll_uv` | identique | P8.2249 |
| 8C0CCC20 | `mound_solo_scroll_uv` | identique | P8.2249 |
| 8C0CCD04 | `TObjBoss1MokoHill_Belt_run_task` | identique | P8.2259 |
| 8C0CCEE4 | `TObjBoss1MokoHill_Belt_render` | identique | P8.2249 |
| 8C0CD1A0 | `TObjBoss1MokoHill_SoloM_run_task` | identique | P8.2253 |
| 8C0CD610 | `TObjBoss1MokoHill_Solo_ctor` | identique | structure |
| 8C0DF510 | `TWindowFukidasi_draw_tail` | 143 octets | 143 octets, ordonnancement du premier sommet. Essayes : ordre des ecritures, aide offset_tail, locales flottantes (14 formes), permute.py (88 octets). |
| 8C0E078C | `TWindowFukidasi_try_place_around_owner` | identique | structure |
| 8C0E0E2C | `TWindowFukidasi_try_place_opposite_side` | 236 octets | 236 octets, ordonnancement des flottants apres les quatre bornes. Essayes : locales flottantes, calcul en deux temps, ordre des declarations (35 formes), permute.py (70 octets, avec un pragma interdit). |
| 8C1E978C | `sub6x3E_handler` | identique | structure |
| 8C1EB5B0 | `TObjPlayer_process_attack_hits` | 15 octets | 15 octets, r12 et r13 permutes (entree de la liste, sous-objet d'attaque). Essayes : ordre des declarations, accesseurs, aides inline, pointeur propre a la boucle, lectures mortes (35 formes). |
| 8C1EBDB4 | `player_phase_attack2_local_update` | identique | structure |
| 8C1EC02C | `player_phase_attack2_enter` | identique | P8.2251 |
| 8C1EC268 | `player_phase_attack3_local_update` | identique | structure |
| 8C1EC4B8 | `player_phase_attack3_enter` | identique | P8.2251 |
| 8C1EF9DC | `Player_state_enter_dead_A` | identique | P8.2258 |
| 8C1F105C | `player_phase_set_position_enter` | identique | structure |
| 8C1F12BC | `Player_state_enter_dead_B` | identique | P8.2258 |
| 8C1B10DC | `TBoss4Type2_ctor` | identique | structure |
| 8C1B2A98 | `TBoss4Type2_update_beam` | identique | structure |
| 8C1B2FE4 | `TBoss4Type2_update_tenchu_furu` | identique | structure |
| 8C1E1938 | `TWindowKeyBoardBase_draw_conversion_segments` | identique | P8.2252 |
| 8C1E1B68 | `ime_convert_romaji_tail` | identique | P8.2251 |
| 8C1E1E3C | `ime_resize_segment_right` | identique | P8.2250 |
| 8C1E1F08 | `ime_resize_segment_left` | identique | P8.2250 |
| 8C1E1FD4 | `ime_next_segment` | identique | P8.2250 |
| 8C1E23AC | `ime_load_reading` | identique | P8.2252 |
| 8C1E261C | `ime_reading_has_voicing_marks` | identique | P8.2252 |
| 8C1E2A2C | `ime_commit_conversion` | identique | P8.2252 |
| 8C1216FC | `fog_system_init` | identique | structure |
| 8C121E6C | `fog_entry_animate` | 290 octets | 290 octets, registres flottants des interpolations. Essayes : ordre des declarations, variables reutilisees, aides inline, composantes calculees en place (50 formes), permute.py 3 minutes. |
| 8C12252C | `fog_select_entry` | identique | structure |
| 8C1225BC | `fog_transition_active` | identique | structure |
| 8C099360 | `TObjCMHairMenu_render` | identique | structure |
| 8C09A294 | `TObjCMProportion_render` | 14 octets | 14 octets, place d'une adresse dans l'ordonnancement. Essayes : copies de y, ordre des ecritures, lectures mortes (17 formes). |
| 8C031C98 | `TScene_update_section_visibility` | identique | P8.2257 |
| 8C031F34 | `TScene_update_section_visibility_with_lod` | identique | P8.2257 |
| 8C108AF0 | `TObjEneGyaranzo_ctor` | identique | P8.2240 |
| 8C10A294 | `TObjEneGyaranzo_launch_missiles` | identique | structure |
| 8C107B18 | `TDeadSpot_ctor` | 415 octets | 415 octets, registres des produits flottants. Essayes : produits en place (`ax *= s`), ordre des declarations (9 formes), permute.py (114 octets, avec un pragma interdit). |
| 8C1081E4 | `TDeadSpot_Dark_ctor` | identique | structure |
| 8C1AD40C | `darkfalz_compile_effect_models` | identique | P8.2245 |
| 8C1AD660 | `TBoss4DarkFalz_draw_model` | identique | structure |
| 8C1AD904 | `sub6x19_handler` | identique | structure |
| 8C1AD9E8 | `TBoss4DarkFalz_ctor` | identique | P8.2244 |
| 8C2191AC | `item_drop_rand_in_byte_range` | identique | P8.2251 |
| 8C219308 | `item_drop_generate_weapon` | identique | structure |
| 8C21979C | `item_drop_generate_common_variances` | identique | structure |
| 8C219B04 | `item_drop_generate_enemy_item` | identique | structure |
| 8C21A4C0 | `system_restore_bios_vectors_disabled` | impasse | voir plus bas |
| 8C1D63AC | `TWindowHelpItem_set_equipped_item` | identique | structure |
| 8C1D6438 | `TWindowHelpItem_set_item` | identique | structure |
| 8C1D74F8 | `TWindowHelpItem_show_mag_stats_page` | 10 octets | 10 octets, registre du texte centre (r10 au lieu de r12) et dernier appel. Essayes : blocs separes, tableau relu, lectures mortes (19 formes). |
| 8C1D7A7C | `TWindowHelpItem_show_mag_photon_blast_page` | identique | structure |
| 8C1D7BFC | `TWindowHelpItem_show_technique_disk_page` | identique | P8.2249 |
| 8C0EDDEC | `TObjLight_run_task` | identique | structure |
| 8C206CE0 | `lzss_decode` | identique | P8.2249 |
| 8C206E48 | `word_filter_apply` | 140 octets | 140 octets, registres des indices de la double boucle. Essayes : compteurs propres, ordre des declarations, pointeur sur la ligne (17 formes), permute.py (109 octets). |
| 8C206F9C | `text_contains_banned_word` | identique | structure |
| 8C206FF4 | `chat_find_keyword_in_text` | identique | structure |
| 8C04FE4C | `TObjEneLappy_ctor` | identique | structure |
| 8C0516EC | `TObjEneLappy_on_death` | identique | P8.2240 |
| 8C0C3220 | `enemy_steer_toward_point_avoiding_walls` | identique | structure |
| 8C0C38A8 | `enemy_pick_point_around_target` | identique | structure |
| 8C243C0C | `cmode_show_stage_result` | identique | P8.2252 |
| 8C243DB0 | `cmode_show_total_result` | identique | P8.2254 |
| 8C2159D0 | `TWindowDD_WS_ScrollBar_render` | 688 octets | 688 octets, coordonnees flottantes et decalage du pool. Essayes : ordre des declarations, quads propres a chaque bloc, aides inline (25 formes), permute.py (91 octets, avec un pragma interdit). |
| 8C1E44B8 | `TOContainerAncientItem_ctor` | identique | P8.2245 |
| 8C1E4A38 | `TOContainerAncientItemRare_ctor` | identique | structure |
| 8C1E4D30 | `TOContainerAncientEnemy_ctor` | identique | structure |
| 8C1E5408 | `TOContainerAncientEnemyRare_ctor` | identique | structure |
| 8C2597FC | `battle_result_window_build` | identique | P8.2249 |
| 8C259A58 | `TWindowDuelResult_show_results_page` | identique | P8.2240 |
| 8C0E54AC | `TObjEneBeast_ctor` | identique | P8.2240, P8.2244 |
| 8C0BFBC8 | `TObjEneNanoDrago_ctor` | 38 octets | 38 octets, lecture de l'entree du modele. Essayes : accesseurs d'entree, copies chainees, lectures mortes (28 formes), permute.py 3 minutes. |
| 8C2063AC | `scif_set_baud_rate` | impasse | voir plus bas |
| 8C2063E0 | `scif_rxi_handler` | impasse | voir plus bas |
| 8C2064CC | `scif_txi_handler` | impasse | voir plus bas |
| 8C20656C | `scif_eri_handler` | impasse | voir plus bas |
| 8C206654 | `scif_bri_handler` | impasse | voir plus bas |
| 8C038448 | `TObjEneMoja_ctor` | identique | P8.2240, P8.2244 |
| 8C1B031C | `TAdGuideButton_ctor` | identique | structure |
| 8C011B94 | `csn_under_test_cell_polys` | identique | P8.2243 |
| 8C252DE4 | `cmode_apply_char_template` | 540 octets | 540 octets, ordre des registres des deux adresses de palette et de -1. Essayes : constructeurs de membres, aides inline, ordre des ecritures (25 formes), permute.py 3 minutes. |
| 8C14D834 | `TOTrapAncient02R_ctor` | identique | P8.2244 |
| 8C14E310 | `TOTrapAncient02R_init_level` | identique | P8.2246 |
| 8C1ABB80 | `TFontSmallHelp_render` | identique | P8.2248 |
| 8C162400 | `TODoorMachine01_render` | 173 octets | troisieme panneau, 11 lignes (adresse du tableau chargee en r1 avant l'indice dans l'image). Essayes : drapeau propre a chaque panneau, frere lu apres, aide inline, lectures mortes (14 formes), permute.py (25 octets, avec un pragma interdit). |
| 8C05C54C | `TObjEneDD_ST_check_target_visible` | 9 octets | 9 octets, r11 et r12 permutes dans le second test d'entite deplie. Essayes : test ecrit a la main, aide separee, resultat en locale (18 formes), permute.py 3 minutes. |
| 8C05C638 | `TObjEneDD_ST_check_target_visible_or_any` | 9 octets | 9 octets, meme ecart que 8C05C54C, depliee ici. |
| 8C1001B8 | `slime_anim_set` | 378 octets | 378 octets, ordre des lectures de la table d'animation. Essayes : ordre des ecritures, pointeur sur l'entree, accesseurs (11 formes), permute.py (138 octets, avec un pragma interdit). |
| 8C105264 | `load_rel_file` | 19 octets | 19 octets, r13 et r14 permutes (objet et taille). Essayes : ordre des declarations, aide inline, lectures mortes (16 formes). |
| 8C1054A0 | `MallocLoadFilePrc` | identique | structure |
| 8C13E1F8 | `TOMineIcon02_ctor` | identique | P8.2245 |
| 8C08D1A4 | `TGroupSetEditor_select_nearest_block` | identique | P8.2249 |
| 8C08DC98 | `floor_object_sets_find_nearest` | identique | P8.2249 |
| 8C095BD4 | `TObjEneMe1CanadinLeader_can_attack_target` | identique | structure |
| 8C095C8C | `TObjEneMe1CanadinLeader_update_orders` | identique | structure |
| 8C1C0D68 | `TOExplosiveMachine01_create` | identique | P8.2245 |
| 8C1C0EDC | `TOExplosiveMachine02_create` | identique | P8.2245 |
| 8C0600D8 | `snd_play_se_for_owner` | 68 octets | 68 octets ; l'image copie owner en r9 au premier test, mwshc des l'entree. Essayes : locale pour owner ou id, recherche ecrite en place, suite de la fonction en aide inline, lecture morte (9 formes ; docs/172), permute.py (53 octets). |
| 8C178634 | `TEffFreeze_ctor` | identique | P8.2240 |
| 8C19962C | `TWindowSubCustomSelect_draw_palette_icons` | 9 octets | 9 octets, r11 et r13 permutes (entree et type). Essayes : indice au lieu du pointeur, type et icone en tete, copie de l'entree, aide inline, lectures mortes (14 formes), permute.py 3 minutes. |
| 8C174C54 | `TPhotonYoulla_ctor` | identique | P8.2240 |
| 8C259390 | `TWindowChallengeResult_ctor` | 34 octets | 34 octets, parametres et locales de r10 a r14. Essayes : ordre des declarations, variable commune, suite en methode inline (16 formes), permute.py 3 minutes. |
| 8C0105B4 | `TSocket_resolve_domain` | identique | P8.2241 |
| 8C175144 | `TBoss2Joint_init_battle_params` | identique | P8.2247 |
| 8C1232B4 | `TOKurage_create` | identique | P8.2245 |
| 8C088000 | `lobby_sync_clock_from_rtc` | 216 octets | 216 octets, registres des produits entiers. Essayes : chiffres par aide inline, calcul en place ou en une expression, ordre des declarations (30 formes), permute.py 3 minutes (36 octets, mais calcul faux). |
| 8C0A46F0 | `TCameraEditor_find_nearest_camera_set` | 18 octets | 18 octets, r4 et r5 permutes (fin de table et caractere du strcmp deplie). Essayes : borne hors du for, indice, ordre des declarations, locale pour le nombre (14 formes), permute.py 3 minutes. |
| 8C1CD728 | `TWindowMenuIconLine_scroll_to_cursor` | identique | P8.2243 |
| 8C1CD80C | `TWindowMenuIconLine_center_scroll_on_cursor` | identique | P8.2243 |
| 8C0B4758 | `TTecLuker_open_telepipe` | 2 octets | 2 octets, identifiant du lanceur en r13 au lieu de r12. Essayes : types, aide inline, locale des deux new, lectures mortes (14 formes), permute.py 3 minutes. |
| 8C19547C | `sub6x60_handler` | 3 octets | 3 octets, etage lu par la copie de cmd dans l'image. Essayes : pointeur V3, pointeur avance de 20, lectures mortes (13 formes), permute.py 3 minutes. |
| 8C1957F4 | `item_id_from_set_or_new` | 3 octets | 3 octets, compteur en r0 au lieu de r3. Essayes : increment differe, aide inline, copie, lectures mortes (15 formes), permute.py 3 minutes. |
| 8C18D240 | `TWindowMainMenuCommand_create` | 4 octets | 4 octets, this et l'etiquette echangent r13 et r14. Essayes : etiquette par aide inline, membre relu, ordre des declarations, lectures mortes (9 formes), permute.py 3 minutes. |
| 8C0C52F4 | `angle_approach` | 41 octets | l'image etend le premier angle par and 0xFFFF (mwshc : extu.w). Meme ecart que 8C0C5648. |
| 8C0C532C | `angle_midpoint` | 11 octets | l'image etend le premier angle par and 0xFFFF (mwshc : extu.w). Meme ecart que 8C0C5648. |
| 8C0C5344 | `angle_smooth_step` | 44 octets | l'image etend le premier angle par and 0xFFFF (mwshc : extu.w). Meme ecart que 8C0C5648. |
| 8C0C5648 | `angle_diff_s16` | 5 octets | l'image etend le premier angle par and 0xFFFF (mwshc : extu.w). Essayes : masque en locale, % 0x10000, aide inline, 64 bits, lectures mortes (16 formes). |
| 8C0C5658 | `angle_diff_abs` | 14 octets | l'image etend le premier angle par and 0xFFFF (mwshc : extu.w). Meme ecart que 8C0C5648. |
| 8C09ED28 | `build_set_flags_snapshot` | 19 octets | 19 octets, registres de la seconde boucle (m r4, e r6 dans l'image). Essayes : compteurs propres ou communs, ordre des declarations, decalage en locale, lectures mortes (16 formes), permute.py 3 minutes. |
| 8C1D49F4 | `TWindowSubComCard_show_search_result_info` | identique | P8.2242 |
| 8C17BAE0 | `TItemProUnit_update_equipped` | identique | P8.2240 |
| 8C17BBBC | `TItemProUnit_get_item_data` | identique | P8.2240 |
| 8C122B3C | `THeap_heap_free` | identique | P8.2243 |
| 8C1DC788 | `TWindowMenuInfomation_animate_scroll` | identique | P8.2243 |
| 8C1AC5D4 | `TItemShootParticle_set_particle` | identique | P8.2248 |
| 8C23A0D4 | `tm_format_asctime` | impasse | voir plus bas |
| 8C23A114 | `vsGetTickCount_wrap_wrap` | impasse | voir plus bas |
| 8C03D67C | `is_edit_mode` | identique | P8.2254 |

## Fonctions non abordées et impasses

- `scif.cpp` (8C2063AC, 8C2063E0, 8C2064CC, 8C20656C, 8C206654) : non réessayées. Le pool est partagé par deux
  fonctions ; c'est probablement une bibliothèque (docs/171-units-65-lot4.md). Fichier non créé.
- `gap_8C23A0D4.cpp` (8C23A0D4, 8C23A114) : non réessayées. Code compilé par SHC (littéraux `mov.w` ; docs/102,
  docs/147). Fichier non créé.
- 8C21A4C0 (`TItemDrop.cpp`) : assembleur écrit à la main (`clrt`, `ocbp`, lectures de 0xA00007C0).
- 8C243FBC (`TChallenge.cpp`, ancienne `near` hors brief) : réessayée, toujours 9 octets.

## Points à vérifier

- P8.2241 (`long c = *p; (void)c;`) devrait lever le `exts.b` de `_ctype` ailleurs : 8C1E73E4, 8C1E764C,
  8C26705C, 8C2672C8, et peut-être 8C23D98C. Non essayé : hors de ce lot.
- P8.2242 (`(long)&global`) remplace `opt_propagation off` pour 8C1D49F4. À essayer sur les autres cas de P8.326.
- `tests/mwshc/lzss_p35.cpp` (hors lot) dit encore 8C206CE0 « non prouvé ».
- Les lectures mortes sont signalées par un commentaire. Elles imitent un effet de la source d'origine, qui
  reste inconnue.

## Écarts aux consignes

- 8C0CC604 : 80 à 90 variantes, au lieu d'une cinquantaine.
- `pkill -f tools/permute.py` lancé une fois par erreur : un `permute.py` d'un autre lot a pu être interrompu
  (non vérifié).
- Un fichier vide `c6` créé par erreur hors du worktree, supprimé.

## Auto-contrôle (graine 2026)

20 fonctions du brief tirées au hasard (`random.seed(2026)`, `random.sample`), chacune recompilée par
`mw_compare.py` (la `near` passée en `@addr` dans une copie) : **20/20 conformes** au tableau. 15 identiques :
8C1B2FE4, 8C2597FC, 8C1F105C, 8C21979C, 8C095C8C, 8C03D67C, 8C1D6438, 8C24DBC4, 8C1B10DC, 8C0C38A8, 8C1EF9DC,
8C0105B4, 8C24E8E0, 8C1E5408, 8C1AD904. 5 écarts identiques : 8C0C5344, 8C09ED28, 8C18D240, 8C19962C, 8C1EB5B0.
