# 209 — Unités (phase 105), lot 1 : fonctions du jeu sans preuve

_Sous-agent mwshc du lot 1, worktree `phase105-1`. 130 fonctions sans `@addr` ni `near`.
Méthode : écriture d'après l'image, puis correction des écarts. 2026-12-04._

## Bilan

- **66 fonctions** recompilées à l'identique sur 130 (28 550 octets au total, tailles du brief).
- 58 fonctions écrites et gardées en `near`.
- 6 fonctions non abordées.
- **Patterns** : P8.2200 à P8.2219 (20, tous prouvés). La plage est pleine.
- `tools/run_proofs.sh` (worktree) : 1 368 fichiers, 0 échec, 14 498 fonctions identiques, 30 contre-épreuves.
  `check_proofs_symbols.py -v` : 0 contradiction.

## Par fichier

| Fichier | Fonctions | `@addr` | `near` | Non abordées |
|---|---:|---:|---:|---:|
| `TWindowDD.cpp` | 8 | 1 | 2 | 5 |
| `loaders.cpp` | 3 | 2 | 1 | 0 |
| `TObjEneBalClawClaw.cpp` | 3 | 3 | 0 | 0 |
| `item.cpp` | 6 | 4 | 2 | 0 |
| `TBoss3VoloptP02.cpp` | 2 | 2 | 0 | 0 |
| `TProtocol.cpp` | 2 | 2 | 0 | 0 |
| `TCharaMaking.cpp` | 10 | 10 | 0 | 0 |
| `TWindowKeyBoardSoft.cpp` | 3 | 3 | 0 | 0 |
| `TBoss2Tentacle.cpp` | 2 | 2 | 0 | 0 |
| `gap_8C0422CC.cpp` | 4 | 2 | 2 | 0 |
| `TBoss4Type1.cpp` | 2 | 2 | 0 | 0 |
| `TObjEnePackBase_8C0E3A94.cpp` | 2 | 1 | 1 | 0 |
| `TNECFontEORFunction.cpp` | 5 | 3 | 2 | 0 |
| `TWindowShortListCtrl.cpp` | 1 | 0 | 1 | 0 |
| `str_TArmorRandom.cpp` | 3 | 0 | 3 | 0 |
| `TOMine.cpp` | 1 | 1 | 0 | 0 |
| `TQuestThread.cpp` | 3 | 0 | 3 | 0 |
| `TBoss4Type3.cpp` | 1 | 0 | 1 | 0 |
| `gap_8C01E1F4.cpp` | 3 | 3 | 0 | 0 |
| `text.cpp` | 5 | 4 | 1 | 0 |
| `small_font.cpp` | 4 | 1 | 3 | 0 |
| `gap_8C26B124.cpp` | 4 | 3 | 1 | 0 |
| `TObjResultWin.cpp` | 1 | 1 | 0 | 0 |
| `TQuestVmDownLoadServer.cpp` | 4 | 1 | 3 | 0 |
| `TBoss3VoloptMonitor.cpp` | 2 | 1 | 1 | 0 |
| `quest_opcodes.cpp` | 3 | 2 | 1 | 0 |
| `TAdSerialRegister.cpp` | 2 | 2 | 0 | 0 |
| `TBoss2Mine.cpp` | 2 | 1 | 1 | 0 |
| `TObjMapCsn.cpp` | 1 | 1 | 0 | 0 |
| `TAdVMSelect.cpp` | 1 | 0 | 1 | 0 |
| `vt8C2823C4.cpp` | 1 | 0 | 1 | 0 |
| `str_can_t_create_ADXT_BGM_d.cpp` | 1 | 0 | 1 | 0 |
| `TObjHashiBase.cpp` | 3 | 0 | 3 | 0 |
| `TOVS2Wall01.cpp` | 1 | 0 | 1 | 0 |
| `nj_chunk_read_with_pof0.cpp` | 1 | 1 | 0 | 0 |
| `visual_config_code.cpp` | 2 | 0 | 2 | 0 |
| `TOMineIcon03.cpp` | 1 | 0 | 1 | 0 |
| `TGroupEnemySetEditor.cpp` | 2 | 1 | 1 | 0 |
| `TTecPlayerInfluence.cpp` | 1 | 0 | 1 | 0 |
| `TOTrap.cpp` | 1 | 0 | 1 | 0 |
| `TDebugListWindow.cpp` | 2 | 2 | 0 | 0 |
| `status_window_draw_number.cpp` | 1 | 0 | 0 | 1 |
| `TObjCMHexTile.cpp` | 1 | 0 | 1 | 0 |
| `TAdPSOPlay.cpp` | 1 | 1 | 0 | 0 |
| `TBoss3VoloptHiraisin.cpp` | 1 | 0 | 1 | 0 |
| `TBoss1DragonColli_C.cpp` | 1 | 0 | 1 | 0 |
| `TObjPlayerEnding.cpp` | 1 | 0 | 1 | 0 |
| `unit_8C18EFA0.cpp` | 1 | 0 | 1 | 0 |
| `TContainerAncient01.cpp` | 1 | 0 | 1 | 0 |
| `TItemWpnThunderCane.cpp` | 1 | 0 | 1 | 0 |
| `TWindowSubShortCutList.cpp` | 1 | 0 | 1 | 0 |
| `TObjBoss2RaftSplash.cpp` | 1 | 0 | 1 | 0 |
| `TObjRaderCol.cpp` | 1 | 0 | 1 | 0 |
| `TWindowComCard.cpp` | 1 | 0 | 1 | 0 |
| `unit_8C0C3A68.cpp` | 1 | 0 | 1 | 0 |
| `draw_network_wait_indicator.cpp` | 1 | 1 | 0 | 0 |
| `TWindowSubStatus_8C087974.cpp` | 1 | 0 | 1 | 0 |
| `TWindowMessageInfomation.cpp` | 1 | 0 | 1 | 0 |
| `TItemObjMoonAtomizer.cpp` | 1 | 0 | 1 | 0 |
| `TItemWpnOnRocketPunch.cpp` | 1 | 0 | 1 | 0 |
| `str_prime_prs.cpp` | 1 | 1 | 0 | 0 |
| `TWindowOptionCtrl.cpp` | 1 | 1 | 0 | 0 |
| **Total** | **130** | **66** | **58** | **6** |

Deux fonctions sont rangées dans un autre fichier que celui du brief, où leur classe existe déjà. Les
chiffres ci-dessus suivent le brief. Voir « Points à vérifier ».

## Fonctions recompilées

« Écrite d'après l'image » : aucune forme particulière à noter.

| Adresse | Fonction | Taille | Forme |
|---|---|---:|---|
| 8C01E1F4 | `keyboard_get_pressed_char` | 184 | écrite d'après l'image |
| 8C01E2FC | `debug_text_field_init` | 46 | écrite d'après l'image |
| 8C01E32C | `debug_line_edit_update` | 592 | bornage par conditionnelles imbriquées avec `<` |
| 8C02CC88 | `TProtocol_ctor` | 792 | P8.2219 |
| 8C02D368 | `TProtocol_handle_command` | 1382 | P8.2211 (146 → 0) |
| 8C032C3C | `list_window_parse_csv` | 204 | P8.2201 (8 → 0) |
| 8C032D18 | `list_window_parse_lines` | 170 | P8.2201 (8 → 0) |
| 8C034618 | `chara_making_scene_init` | 312 | chaînes réelles par une table statique de noms |
| 8C034A70 | `load_platex_afs_tables` | 136 | chaînes réelles par une table statique de noms |
| 8C034CFC | `vec2_reset_if_outside_unit` | 44 | écrite d'après l'image |
| 8C034D28 | `chara_model_resolve_part_files` | 234 | écrite d'après l'image |
| 8C034E20 | `visual_config_validate` | 492 | P8.2202 |
| 8C035028 | `TObjPlayer_init_model_textures` | 208 | écrite d'après l'image |
| 8C0351F0 | `draw_object_with_alpha` | 180 | trois sauvegardes d'abord, puis `(x & ~0x20) | 0x81C` |
| 8C03530C | `name_to_section_id` | 56 | accumulateur et modulo dans la même variable |
| 8C0353EC | `char_name_is_valid` | 156 | P8.2200, P8.2201 |
| 8C0354CC | `chara_preview_model_init` | 252 | écrite d'après l'image |
| 8C03D6A4 | `TBinModel_load_file_list` | 594 | un `long i` par boucle |
| 8C03E670 | `LoadBmlExec` | 1434 | P8.2206, taille lue dans une locale avant l'appel |
| 8C042CAC | `accel_profile_init` | 250 | P8.2208 |
| 8C042DC8 | `accel_profile_get_distance` | 106 | P8.2207 |
| 8C04B1F0 | `font_init` | 508 | accumulateurs explicites, ordre des déclarations |
| 8C04B5AC | `draw_text` | 308 | écrite d'après l'image |
| 8C04B9F4 | `font_glyph_merge_bitplanes` | 64 | P8.2209 |
| 8C0875C4 | `small_font_text_width` | 200 | ordre des déclarations |
| 8C08F778 | `TGroupEnemySetEditor_select_nearest_block` | 164 | P8.2204 (20 → 0) |
| 8C0E5360 | `pack_enemy_update_near_target_flag` | 186 | P8.2202 |
| 8C0FE70C | `TOMineTrap_run_task` | 1004 | écrite d'après l'image |
| 8C125E40 | `TObjEneBalClawBody_state_attack` | 1134 | P8.2216, taille juste dès la première écriture (4 → 0) |
| 8C126464 | `TObjEneBalClawBody_state_rush_attack` | 762 | P8.2216 (120 → 0) |
| 8C126EB8 | `TObjEneBalClawBody_state_launch_claws` | 852 | P8.2216 (1 011 → 8), puis ordre des déclarations (8 → 0) |
| 8C1338D4 | `nj_chunk_read_with_pof0` | 420 | P8.2217 (310 → 28 → 0) |
| 8C142410 | `TBoss2Tentacle_ctor` | 322 | résultat flottant → `long` dans une locale avant le champ |
| 8C1428C4 | `TBoss2Tentacle_run_task` | 1440 | P8.2205 |
| 8C1517DC | `TBoss3VoloptMonitor_run_task` | 494 | P8.2202 |
| 8C15345C | `TBoss3VoloptP02_state_cage_attack` | 1348 | P8.2210 ; paramètre `unsigned long` qui reçoit un `unsigned short` ; un `long i` par boucle (28 → 0) |
| 8C155308 | `TBoss3VoloptP02_state_pillar_spiral` | 1144 | un `long i` par boucle (19 → 0) |
| 8C166078 | `TBoss2Mine_state_explode` | 212 | champ relu par le pointeur local déjà pris (156 → 0) |
| 8C16D6E8 | `qop_50_message` | 224 | borne de boucle en locale avant `i` |
| 8C16DB88 | `qop_5C_mesend` | 188 | borne de boucle en locale avant `i` |
| 8C19A5AC | `text_label_set_state` | 10 | écrite d'après l'image |
| 8C19A5BC | `text_label_update_color` | 62 | P8.2213 |
| 8C19A604 | `text_width_overflow_160` | 24 | écrite d'après l'image |
| 8C19A624 | `window_draw_frame_quads` | 624 | écrite d'après l'image |
| 8C1A19AC | `TObjMapCsn_init` | 546 | `long c = *idx++;` avant l'appel, ordre des déclarations |
| 8C1B3BAC | `TBoss4Type1_ctor` | 764 | P8.2218 (689 → 96 → 33 → 11 → 0) |
| 8C1B46CC | `TBoss4Type1_push_players_from_points` | 696 | un `long i` par boucle (32 → 0) |
| 8C1C93B8 | `item_test_usage_flags` | 800 | P8.2203, ordre des déclarations |
| 8C1C9980 | `item_encode_v2_data` | 724 | P8.2203, `#pragma inline_depth(1)` |
| 8C1C9C98 | `item_decode_v2_data` | 534 | `#pragma inline_depth(1)` |
| 8C1C9FDC | `srank_weapon_build` | 288 | `w & 0xFF` pour l'octet bas |
| 8C1DF814 | `TWindowKeyBoardSoft_update_8C1DF814` | 1636 | `break` ou `return` en fin de branche ; `(page + col)[row * 16]` |
| 8C1E0158 | `TWindowKeyBoardSoft_find_mode_key_cell` | 150 | ordre des déclarations |
| 8C1E01F8 | `TWindowKeyBoardSoft_find_shift_key_cell` | 130 | ordre des déclarations |
| 8C20B718 | `TWindowDD_WS_String_draw_texture` | 326 | composition de fonctions déjà prouvées, développées |
| 8C2279E8 | `system_file_get_udp_setting` | 30 | P8.2207 |
| 8C228584 | `draw_network_wait_indicator` | 122 | P8.2215 (107 → 11 → 0) |
| 8C22D9CC | `vm_quest_file_check_crc` | 128 | ordre des déclarations |
| 8C23D98C | `serial_char_descramble` | 72 | P8.2200 |
| 8C264804 | `TObjResultWin_build_time_text` | 680 | P8.2214 (193 → 0), **relecture `volatile` artificielle** |
| 8C266354 | `TAdPSOPlay_build_convert_file_text` | 300 | P8.2212 (24 → 0) |
| 8C26705C | `serial_register_screen_handle_serial_input` | 290 | P8.2200 |
| 8C2672C8 | `serial_register_screen_handle_access_key_input` | 302 | P8.2200 |
| 8C26B268 | `hack_check_vmu_cheat_files` | 352 | unité ordonnée appelant avant appelée (P8.2216) |
| 8C26B3E8 | `hack_check_peripherals` | 110 | unité ordonnée appelant avant appelée (P8.2216) |
| 8C26B464 | `lobby_name_request` | 52 | unité ordonnée appelant avant appelée (P8.2216) |

## Fonctions en `near`

Texte repris du commentaire `// near` du source (écart mesuré, formes essayées).

| Adresse | Fonction | Écart et formes |
|---|---|---|
| 8C03D954 | `TBinModel_load_bml` | 14 octets d'ecart (registres r13 et r14 de e et du compteur echanges, taille exacte) ; essais : ordres et portees de declaration, type de e, ordre des increments (33 formes, permute 3 min sans gain) |
| 8C042630 | `screenshot_filter_pixel` | 322 octets d'ecart (taille exacte, registres des sommes et des pointeurs) ; essais : aides a parametre ushort/ulong/reference, `& 0xFF` a l'ecriture (bonne taille), tableau, somme en deux temps, ordres de declaration (17 formes) |
| 8C0427E4 | `screenshot_save_to_vmu` | 29 octets d'ecart (registres r9 a r14 de deux boucles, taille exacte) ; essais : ordres de declaration en tete ou locaux, `count` en pointeur separe, compteur ushort (34 formes, permute 3 min sans gain) |
| 8C04B924 | `font_cache_render_glyph` | 49 octets d'ecart (taille exacte, registres conserves permutes : g et e, src et v) ; essais : u et v en long ou ushort, ordre de src et de u, declarations en tete dans les deux sens (17 formes) |
| 8C04BC38 | `text_get_max_line_width` | 230 octets d'ecart (taille 264 au lieu de 256 : mwshc sort la constante -33 de la boucle) ; essais : type du resultat, while, do et goto, continue (11 formes) |
| 8C08747C | `small_font_glyph_quad` | 131 octets differents sur 140 ; mwshc sauve r13/r14, l'image garde r4 pour c - 32 ; copie long de c, ordre u/v/glyphe, c -= 32 (129), aide inline, 12 formes |
| 8C087508 | `small_font_glyph_rect` | 147 octets differents sur 152 ; meme ecart que small_font_glyph_quad ; 3 formes |
| 8C0876B0 | `small_font_draw_string` | 126 octets differents sur 336 ; corps de small_font_glyph_quad developpe, meme ecart ; 1 forme |
| 8C087E68 | `get_internet_time_beats` | 8 octets differents sur 144 ; constante 60 en r4 au lieu de r3 (corps de get_internet_time_frames developpe) ; non repris en phase 105 |
| 8C0902EC | `floor_enemy_sets_find_nearest` | 57 octets differents sur 272 ; registres et ordre des chargements de la distance ; 2 formes |
| 8C09AB58 | `TObjCMHexTile_ctor` | 39 octets differents sur 352 ; constantes flottantes chargees dans un autre ordre au deuxieme tirage ; tirage en locale (48 -> 39), aides inline, conversions en deux temps, 7 formes |
| 8C09AF10 | `visual_config_encode_color_code` | 57 octets differents sur 72 ; l'image garde v->color dans r4, mwshc dans r7 ; couleur en locale, &#124;= successifs, aide inline a trois arguments (57), 13 formes |
| 8C09AFD0 | `visual_config_verify_color_code` | 268 octets differents sur 352 ; meme formule que visual_config_encode_color_code, developpee dans la boucle ; 1 forme |
| 8C0B6120 | `tech_collect_targets_pvp` | 15 octets differents sur 432 ; registres de la boucle des joueurs ; 9 formes (21 -> 15) |
| 8C0C3CFC | `motion_player_bind_motion` | 124 octets differents sur 168 ; masque et facteur 4 gardes en registres dans l'image (mul.l), decales par mwshc ; facteur en locale, sizeof, n + n, 3 formes |
| 8C0E404C | `TObjEnePackBase_update` | 21 octets differents sur 1536 ; seul l'appel entity_wander_around_home differe : l'image lit wander_radius avant params->turn_speed ; pointeur local, aides inline, une vingtaine de formes |
| 8C1009F8 | `snd_bgm_update_variant_switch` | 101 octets differents sur 544 ; ordre des blocs et registres du choix de variante ; non repris en phase 105 |
| 8C11A6C8 | `TObjHashi_create` | 15 octets differents sur 176 ; ordre des copies d'arguments avant le constructeur ; 1 forme |
| 8C11A8CC | `TObjHashiVersus1_create` | 17 octets differents sur 212 ; meme ecart que TObjHashi_create ; 1 forme |
| 8C11AAF4 | `TObjHashiVersus2_create` | 29 octets differents sur 236 ; meme ecart que TObjHashi_create ; 1 forme |
| 8C129310 | `TContainerAncient01_ctor` | 60 octets differents sur 276 ; registres du bloc modele/textures et de r / 2 ; quotient en locale, en deux instructions, 2 formes |
| 8C13E4E4 | `TOMineIcon03_ctor` | 51 octets differents sur 548 ; mwshc charge le 0 de phase avant les copies du modele, donc un registre de plus ; accesseurs, aides inline, zero en locale, ordre des pointeurs, 12 formes |
| 8C140734 | `TObjCMLoadPlDataReq_state_request_textures` | 15 octets differents sur 424 ; resultat du new en r10 (r12 dans l'image), attentes en r12 ; une quinzaine de formes ; fichier hors du lot, laisse tel quel |
| 8C150810 | `TBoss3VoloptHiraisin_init` | 48 octets differents sur 388 ; registres des copies de PV, adresse d'entity_register chargee plus tot ; aides inline reset_hp et register_drop, ordre, 3 formes |
| 8C1516EC | `TBoss3VoloptMonitor_load_assets` | 5 octets differents sur 208 ; base de la table et des noeuds permutees (r4/r5) ; 2 formes |
| 8C165AA0 | `TBoss2Mine_init` | 27 octets differents sur 520 ; place de f_03C8 = 0 et des arguments de run_phase ; run_phase(0, 4), affectations chainees, ordre inverse, 4 formes |
| 8C172388 | `qop_F8A6_set_symbol_chat_collision` | 75 octets differents sur 244 ; registres r1/r3/r4/r5 permutes pour toute la lecture ; inline quest_label_addr (unsigned short, long), base en locale ou relue, pointeur de liste, une quinzaine de formes |
| 8C173400 | `quest_script_create` | 15 octets differents sur 600 ; r12 et r13 (ou r14) permutes entre les donnees et la taille du constructeur en ligne ; ordre et types des parametres, copies locales, une dizaine de formes |
| 8C173B54 | `TQuestThread_create_floor_handler` | 28 octets differents sur 208 ; r12/r13/r14 permutes entre l'etage, l'objet et les donnees ; if positif (155 -> 28), objet en locale, etage relu, 5 formes |
| 8C17464C | `TObjItemNameSelect_ctor` | 298 octets differents sur 364 ; r13 garde l'adresse des chaines hors de la boucle dans mwshc, l'image la relit ; non repris en phase 105 |
| 8C185E2C | `TObjBoss2RaftSplash_ctor` | 9 octets differents sur 204 ; ordre de chargement des arguments flottants ; 9 formes |
| 8C18F270 | `text_buffer_append_hms` | 98 octets differents sur 248 ; r13/r14 permutes ; quotient avant le reste, reste dans t (201), 1 forme |
| 8C18F490 | `shop_generate_armor_frames` | 6 octets differents sur 452 ; memes six octets que shop_generate_armor_units : i en r13 et -1 en r12, l'inverse dans l'image |
| 8C18F654 | `shop_generate_armor_shields` | 6 octets differents sur 448 ; memes six octets que shop_generate_armor_units : i en r13 et -1 en r12, l'inverse dans l'image |
| 8C18F814 | `shop_generate_armor_units` | 6 octets differents sur 364 ; i en r13 et la constante -1 en r12, l'inverse dans l'image ; une quarantaine de formes, permute.py 3 000 essais sans gain |
| 8C198E88 | `TBoss1DragonColli_C_ctor` | 8 octets differents sur 300 ; l'image charge 0x20003 avant la copie du rayon ; ordre des ecritures et des declarations, 2 formes |
| 8C19A560 | `text_label_draw_at_window` | 11 octets differents sur 76 ; r4 et r1 permutes pour les adresses de l'etat et de la largeur, r4 charge en dernier ; locales, copie du parametre, 4 formes |
| 8C19B5C8 | `vmu_drive_select_move_cursor` | 216 octets differents sur 560 ; cas 1 : l'image range list[i] en pile et le curseur en r12, mwshc l'inverse ; non repris en phase 105 |
| 8C1B798C | `TBoss4Type3_ctor` | 594 octets differents sur 1124 ; seul ecart : le compilateur laisse un nop apres le bra de la premiere boucle, l'image y met l'ecriture d'anim_frame (tout le reste est aligne, decale de 2 octets) ; boucles for/while, aides inline, ordre des ecritures, une vingtaine de formes |
| 8C1C47C4 | `TObjRaderCol_run_task` | 90 octets differents sur 188 ; un bra vers la fin suivi d'un nop, jamais execute, en plus dans l'image ; 4 formes |
| 8C1C9900 | `item_get_encoded_v2_type` | 9 octets differents sur 72 ; les deux retours nuls de la fin sont echanges (image : rts ; mov #0 pour le cas 2, mov #0 ; rts ; nop pour les autres) ; default dans le switch, ternaire, type dans une locale, ordre des cas, environ 14 formes |
| 8C1C9F14 | `srank_name_decode` | 38 octets differents sur 140 ; octet bas par w & 0xFF avant le decalage de hi (97 -> 38) ; test de name en tete, pointeur local, &#124;= separe, hi long, environ 27 formes, permute.py 3 minutes (81 au mieux) |
| 8C1D5E64 | `TWindowPartIconRow_draw` | 19 octets differents sur 548 ; adresse de icon_uv chargee avant le test n < 10 dans l'image, apres dans mwshc ; ordre, conditionnelle, 3 formes |
| 8C1F1F30 | `TWindowComCard_create_for_guild_card` | 9 octets differents sur 188 ; l'image garde la carte dans r13 et la fenetre dans r14, mwshc l'inverse ; 4 formes |
| 8C210D28 | `word_select_update_player_words` | 28 octets differents sur 376 ; w en r14 et n en r13, l'inverse dans l'image ; indices de la troisieme liste permutes ; ordre des declarations, deux compteurs, i++ avant les ecritures (91 -> 28), 14 formes |
| 8C215664 | `TWindowDD_WS_Func_render` | 4 octets differents sur 592 ; ordre de deux instructions avant la boucle (i = 0 et la constante 0xFF000000) ; aides inline, conditionnelles, ordre des tests, une quinzaine de formes |
| 8C21CE58 | `TWindowSubShortCutList_create` | 14 octets differents sur 260 ; ordre des ecritures de pos et size ; 2 formes |
| 8C21F124 | `TObjPlayerEnding_ctor` | 6 octets differents sur 312 ; l'image lit pos.x et pos.y avant de charger la constante 0x378 ; pointeur sur place ou sur pos, 4 formes |
| 8C226054 | `TWindowMessageLog_scroll_to_current` | 39 octets differents sur 108 ; lignes en r6/r1 et ordre des lectures flottantes ; calcul en deux temps, pointeur, une expression, 4 formes |
| 8C22C74C | `TAdRicoRing_ctor` | 232 octets differents sur 252 ; this en pile, decalage 80 hisse en r7 par mwshc ; non repris en phase 105 |
| 8C22CD70 | `window_pair_begin_fade_in` | 17 octets differents sur 148 ; r5/r6 permutes entre l'anneau et le masque ; methodes inline, masque en locale, 12 formes |
| 8C22CE04 | `window_pair_begin_fade_out` | 16 octets differents sur 164 ; r6/r7 permutes entre l'anneau et le masque ; affectation chainee z = y = x (30 -> 16), declarations en tete, 7 formes |
| 8C2403FC | `TWindowShortListCtrl_run_task` | 20 octets differents sur 1500 ; registres d'un bloc de dessin ; 3 formes |
| 8C24BE90 | `TItemWpnThunderCane_on_attack` | 12 octets differents sur 236 ; r3 et r5 permutes pour la liste source et la destination ; 3 formes |
| 8C25809C | `sub6x86_handler` | 16 octets differents sur 512 ; registres de la boucle des cibles ; 8 formes |
| 8C259210 | `TItemObjMoonAtomizer_effect` | 12 octets differents sur 112 ; l'image fait add #4 puis mov.w @r0 ; pointeur sur slot, short en locale, copie de la structure, 3 formes |
| 8C25D010 | `TItemShootRocketPunchON_ctor` | 5 octets differents sur 104 ; l'image charge la texture dans r3 et le modele dans r1, mwshc l'inverse ; 3 formes |
| 8C26B124 | `tails_tail_wave_vertices` | 3 octets differents sur 212 ; l'image decale le mot d'entete dans r12 (mov.l, shlr16, exts.w sur place), mwshc passe par r0 ; locale, deux temps, short, aide inline, 12 formes |

## Fonctions non abordées

| Adresse | Fonction | Raison |
|---|---|---|
| 8C20BFE0 | `word_select_build_text_jp` | grand `switch` de composition de texte, 1,8 à 4,6 Ko |
| 8C20C89C | `word_select_build_text_en` | grand `switch` de composition de texte, 1,8 à 4,6 Ko |
| 8C20D7D0 | `word_select_build_text_es` | grand `switch` de composition de texte, 1,8 à 4,6 Ko |
| 8C20E8B4 | `word_select_build_text_de` | grand `switch` de composition de texte, 1,8 à 4,6 Ko |
| 8C20FAD8 | `word_select_build_text_fr` | grand `switch` de composition de texte, 1,8 à 4,6 Ko |
| 8C087800 | `status_window_draw_number` | corps de `small_font_glyph_quad` développé, bloqué par le même écart de registres |

## Impasses

- **Registres r13 et r12 des fonctions d'armure** (8C18F490, 8C18F654, 8C18F814) : `i` et la constante -1
  sont permutés. Une quarantaine de formes et un `permute.py` sans gain.
- **Police réduite** (8C08747C, 8C087508, 8C0876B0) : mwshc garde le caractère en r13 ou r14, l'image en r4.
- **`nop` après un `bra`** (8C1B798C) : l'image remplit le créneau, mwshc non. Tout le reste est aligné.
- **`permute.py`** : quatre passages de 3 minutes (8C0427E4, 8C03D954, 8C1C9F14, 8C18F814), aucun gain retenu.
- **Plusieurs `near` n'ont reçu qu'une à quatre formes** (voir le tableau) : elles restent ouvertes.

## Points à vérifier

- `symbols/proofs.csv` n'est pas mis à jour.
- **Relecture `volatile`** dans `TObjResultWin.cpp` (8C264804) : artificielle, signalée par un commentaire.
- Deux paramètres factices du constructeur `TQuestData` (`TQuestThread.cpp`) évitent un conflit de surcharge.
- `TProtocol.cpp` : `__construct_array` appelé explicitement, et `HwIdBytes`, vue de `this`.
- `TInitRec` (`TBoss4Type1.cpp`, `TBoss4Type3.cpp`) : classe de conversion pour atteindre un slot virtuel.
- 8C1338D4 : défaut d'origine. Le cas 0xC0 du bloc POF0 lit un pointeur que seul le cas 0x80 initialise.
- 8C26705C appelle `serial_register_check_code` (8C23D9E4), et non sa jumelle 8C23DA74.
- Constructeur de TOMineIcon03 (8C13E4E4) : dans `TOMine.cpp`.
- 8C140734 : le brief la place dans `TOTrap.cpp`, mais son code est dans `TObjCMLoadPlDataReq.cpp`, hors du
  lot. Ce fichier est laissé tel quel : l'agent principal y posera la ligne `near` (texte ci-dessus).
- Hors du lot, à reprendre : `vt8C283468.cpp` (8C1E73E4, 8C1E764C) avec P8.2200, et `str_TToolRandom.cpp`
  (8C1901C0, 8C190350) avec les formes de `str_TArmorRandom.cpp`.
- `TWindowDD.cpp` 8C20B6C0 : `near` ancienne, hors du lot. Son commentaire dit 25 octets, la mesure
  donne 21, déjà avant cette phase.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi 127 (`@addr` nouvelles, et `near` à écart chiffré des fichiers touchés),
recompilées une par une : **19/20 conformes**. L'écart est 8C20B6C0, ci-dessus. Tirage : 8C03530C,
8C0B6120, 8C166078, 8C26705C, 8C16D6E8, 8C19B5C8, 8C22CD70, 8C035028, 8C23D98C, 8C04B9F4, 8C2403FC,
8C198E88, 8C19A5BC, 8C185E2C, 8C1338D4, 8C20B6C0, 8C18F490, 8C17464C, 8C2279E8, 8C1C9F14. Le contrôle
masque les relocations ; `run_proofs.sh` les vérifie.
