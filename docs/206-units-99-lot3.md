# Phase 102, lot 3 : recettes CodeWarrior sur les `near` du jeu (mwshc)

Spec : `specs/101-cw-1/`. Worktree `phase102-3`. Mission « Jeu : recettes CodeWarrior » : les 47
`near` de 15 fichiers d'unités. Chaque `near` est d'abord recompilée pour l'écart réel, puis on
applique les recettes CW01 à CW22 de l'autre décompilation de PSO Ver.2 (docs/205 ; idée seule, ni
code ni nom repris). Compilateur des fichiers : `r3ide`, `-O4`. Aucun script Ghidra. Aucun pragma
`opt_*`. Aucune valeur de dump utilisée.

## 0. Résumé

- **3 `near` deviennent `@addr`** : 8C0F5D8C (656 octets), 8C10F148 (356), 8C10EE24 (192), soit
  1 204 octets.
- **1 `near` réduite** et gardée : 8C09BB50 13 → 11 (`short s`, trouvé par permute.py).
- 22 `near` retentées sans gain ; leurs commentaires portent une ligne « Phase 102 ».
  Les 22 autres (écarts de 100 à 850 octets, souvent de taille fausse) ne sont pas retentées.
- docs/45 : **P8.2060 à P8.2062**, trois lignes d'index après celle de P8.2001.
- `symbols/proofs.csv` non touché (consigne).

## 1. Méthode

- Mesure : copie du fichier dans le brouillon, la `near` visée devient `@addr`, les autres `@addr`
  sont neutralisées, puis `tools/mw_compare.py`. Écart = octets différents donnés par l'outil.
- Variantes : remplacements textuels du corps (ou du fichier entier pour un type, une aide inline
  ou une déclaration externe), mesurées une par une. Pas de boucle massive. permute.py une seule
  fois (8C09BB50, 3 minutes, `--jobs 2`, 3 002 essais).
- Les écarts du brief (phase 94) diffèrent parfois : 8C10F148 9 (brief 12), 8C121AFC 701 (764),
  8C0CDCF0 591 (595), 8C20BA4C 835 (839) ; les `9999` sont mesurées au tableau.

## 2. Tableau des `near`

| Adresse | Fonction | Fichier | Écart du brief | Mesuré | Après | Recettes essayées |
|---|---|---|---:|---:|---:|---|
| 8C11133C | `TNpcPlayer_send_attack` | TNpcPlayer | 2 | 2 | 2 | CW21, CW17, CW22, casts |
| 8C10F148 | `_npc_collect_nearby_enemy_spheres` | TNpcPlayer | 12 | 9 | **MATCH** | CW18 : `j` en tête du bloc de `k` (P8.2061) |
| 8C10EE24 | `TNpcPlayer_evaluate_hp` | TNpcPlayer | 16 | 16 | **MATCH** | CW18 : `lost` déclaré en premier (P8.2062) |
| 8C10DB58 | `TNpcPlayer_choose_attack` | TNpcPlayer | 24 | 24 | 24 | CW18, CW19 |
| 8C10FCD4 | `npc_find_detour` | TNpcPlayer | 131 | 131 | 131 | non retentée |
| 8C111048 | `npc_players_send_stop_at_6x3E` | TNpcPlayer | 183 | 183 | 183 | non retentée |
| 8C10F630 | `npc_target_list_partition` | TNpcPlayer | 187 | 187 | 187 | non retentée |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | TNpcPlayer | inconnu | 8 | 8 | CW18 (locales flottantes) : 6, non gardé |
| 8C110E3C | `TNpcPlayer_set_mode` | TNpcPlayer | inconnu | 204 | 204 | non retentée |
| 8C09C04C | `chara_proportion_blend_vertices` | TCMCharacter | 561 | 561 | 561 | non retentée |
| 8C09B4FC | `cm_character_parts_reset` | TCMCharacter | inconnu | 122 | 122 | non retentée |
| 8C09BB50 | `state_update_parts__12TCMCharacterFv` | TCMCharacter | inconnu | 13 | 11 | `short s` (permute.py) ; CW18 sans gain |
| 8C09BC58 | `chara_making_set_preview_motion` | TCMCharacter | inconnu | 62 | 62 | non retentée |
| 8C09BF70 | `chara_proportion_cell_models` | TCMCharacter | inconnu | 63 | 63 | non retentée |
| 8C09CA88 | `chara_model_cache_request` | TCMCharacter | inconnu | 37 | 37 | CW18 dans les aides inline |
| 8C1B4E78 | `add_radar_markers__11TBoss4Type1Fv` | TBoss4Type1 | 46 | 46 | 46 | CW18, CW03 |
| 8C1B4324 | `draw_model__11TBoss4Type1Fv` | TBoss4Type1 | inconnu | 268 | 268 | non retentée |
| 8C1B5074 | `choose_attack__11TBoss4Type1Fv` | TBoss4Type1 | inconnu | 298 | 298 | non retentée |
| 8C1B53A8 | `adjust_camera_near_points__11TBoss4Type1Fv` | TBoss4Type1 | inconnu | 318 | 318 | non retentée |
| 8C1B5A54 | `update_move_stand_pos__11TBoss4Type1Fv` | TBoss4Type1 | inconnu | 38 | 38 | CW18, aide inline |
| 8C20B6C0 | `_word_select_layout_func_quads` | TWindowDD | 25 | 25 | 25 | CW18, CW03 |
| 8C213130 | `open_list__9TWindowDD` | TWindowDD | 78 | 78 | 78 | CW18 |
| 8C20ACA0 | `_word_select_build_frame_uvs` | TWindowDD | 84 | 84 | 84 | non retentée |
| 8C20B644 | `_word_select_layout_hslice` | TWindowDD | 110 | 110 | 110 | non retentée |
| 8C20BA4C | `_word_select_append_word` | TWindowDD | 839 | 835 | 835 | non retentée |
| 8C1383A0 | `__ct__12TBoss3VoloptFPv` | TBoss3VoloptCore | 7 | 7 | 7 | CW14, CW17, CW21 |
| 8C13B130 | `state_ram_player__16TBoss3VoloptCoreFv` | TBoss3VoloptCore | 19 | 19 | 19 | CW17, CW18 |
| 8C13A18C | `volopt_shuffle_monitor_order` | TBoss3VoloptCore | 79 | 79 | 79 | CW18 |
| 8C13B8C8 | `volopt_core_sector_slot` | TBoss3VoloptCore | inconnu | 192 | 192 | non retentée |
| 8C02DF90 | `cmd_0E_handler__9TProtocolFP12StartGamePkt` | TProtocol | 6 | 6 | 6 | CW18, écriture morte |
| 8C02EDF8 | `send_chara_data_v2` | TProtocol | inconnu | 259 | 259 | non retentée |
| 8C02EF5C | `send_update_chara_data_v2` | TProtocol | inconnu | 261 | 261 | non retentée |
| 8C030110 | `cmd_02_handler__9TProtocolFP13ServerInitPkt` | TProtocol | inconnu | 335 | 335 | non retentée |
| 8C0F491C | `_TObjEneDf2Bringer_load_assets` | TObjEneDf2Bringer | inconnu | 10 | 10 | operator new à locale, CW18, écriture morte |
| 8C0F5D8C | `_TObjEneDf2Bringer_state_approach` | TObjEneDf2Bringer | inconnu | 4 | **MATCH** | globale relue sans locale `mv` (P8.2060) ; CW18/CW17 sans gain |
| 8C0F74F4 | `_TObjEneDf2Bringer_render_edit_mode` | TObjEneDf2Bringer | inconnu | 106 | 106 | non retentée |
| 8C1B84D8 | `draw__11TBoss4Type3FPlf` | TBoss4Type3 | 43 | 43 | 43 | non retentée (2 841 essais avant) |
| 8C1B7F50 | `run_task__11TBoss4Type3Fv` | TBoss4Type3 | 61 | 61 | 61 | non retentée |
| 8C1BA168 | `update_homing_attack__11TBoss4Type3Fv` | TBoss4Type3 | inconnu | 848 | 848 | non retentée |
| 8C0CE0CC | `_TObjEneDubchik_load_assets` | TObjEneDubchik | 5 | 5 | 5 | CW18, locale de bloc, écriture morte |
| 8C0CDCF0 | `__ct__14TObjEneDubchik` | TObjEneDubchik | 595 | 591 | 591 | non retentée |
| 8C121AFC | `run_task__8TFogCtrlFv` | TFogCtrl | 764 | 701 | 701 | non retentée |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | TPhotonLine | 5 | 5 | 5 | CW18 (déclarations en tête), formes du test |
| 8C1B195C | `draw_model__11TBoss4Type2Fv` | TBoss4Type2 | inconnu | 274 | 274 | CW18 (décalage 0x3D8 nommé), CW17 |
| 8C0D1594 | `_TObjEneRe7Berura_load_assets` | TObjEneRe7Berura | inconnu | 740 | 740 | non retentée |
| 8C15231C | `_TBoss3VoloptP02_load_assets` | TBoss3VoloptP02 | 12 | 7 | 7 | CW18 (décalage nommé), CW19 |
| 8C016340 | `_TLobby_make_team_handle_input` | TLobby | 29 | 29 | 29 | CW20, types de `diff` |

## 3. Fonctions prouvées

| Adresse | Fonction | Octets | Forme nouvelle |
|---|---|---:|---|
| 8C0F5D8C | `TObjEneDf2Bringer_state_approach` | 656 | `chaos_bringer_bp_movement->…` relu aux deux usages, sans locale `mv` : le temporaire de la CSE prend r12 (registre de la constante 0x448 morte) comme l'image (P8.2060) |
| 8C10F148 | `npc_collect_nearby_enemy_spheres` | 356 | `long j;` déclaré en tête du bloc de la boucle `k`, avant `Entity *e` : `k` en r13, `j` en r12 (CW18, P8.2061) |
| 8C10EE24 | `TNpcPlayer_evaluate_hp` | 192 | `short lost;` déclaré avant `pl`, affecté plus bas : r1/r3 comme l'image (CW18, P8.2062) |

Les autres preuves des unités restent justes : `TNpcPlayer.cpp` 57/57, `TObjEneDf2Bringer.cpp`
26/26, `TCMCharacter.cpp` 22/22 (`mw_compare.py` sur le fichier).

## 4. Bilan recette par recette

| Recette | Essais (fonctions) | Résultat |
|---|---|---|
| CW18 ordre des déclarations, locale déclarée là où l'image la charge | 8C10F148, 8C10EE24, 8C09BB50, 8C168A54, 8C02DF90, 8C10DB58, 8C1B5A54, 8C20B6C0, 8C1B4E78, 8C13A18C, 8C213130, 8C09CA88, 8C0F491C, 8C0CE0CC | **2 MATCH** (P8.2061, P8.2062) ; sans effet ailleurs, souvent aucun octet ne bouge |
| CW18 décalage ou constante dans une locale nommée | 8C15231C (`off = i << 2`), 8C13B130 (0x3B8), 8C1B195C (0x3D8), 8C0F5D8C (0x448) | sans gain : mwshc normalise (même code) ou garde `this + off` au lieu du décalage (pire) |
| CW01/CW21 copie dans un bloc dont on prend l'adresse | 8C11133C (`c`), 8C1383A0 (`this`) | pire (73, 112) : la copie part en pile, l'image n'en a pas |
| CW03 constante nommée | 8C20B6C0 (`const float half`), 8C1B4E78 (`-r`) | sans gain (25) ou pire (58) |
| CW19 barrière de cast | 8C15231C, 8C10DB58 | pire (609) ou sans effet (24) |
| CW17 pointeur local vers un champ | 8C0F5D8C, 8C11133C, 8C1383A0, 8C13B130, 8C1B195C | sans gain ou pire |
| CW12 flottant avant entier | aucune candidate : les prototypes visés n'ont pas de paramètre flottant après un entier mal placé | — |
| CW14 `extern` lié | 8C1383A0 (`extern Vec3f` au lieu de `float[3]` + cast) | même code (7) |
| CW15 champ plutôt qu'octets | déjà la forme des sources ; essai inverse en 8C11133C (42) | — |
| CW10 décalage non signé | aucune candidate (pas de `* 8` dans les `near` retentées) | — |
| CW20 cast `(unsigned char)` explicite | 8C016340 | sans gain (29) |
| CW22 `if` valide, `!=` | 8C11133C (if vide/else, `!(a == b)`, goto) | sans gain (2) |
| Écriture morte `if (0) g = 1;` | 8C0CE0CC, 8C02DF90, 8C0F491C | sans effet (aucun octet ne bouge) ; aucune n'est gardée |
| Hors recettes : globale relue au lieu d'une locale | 8C0F5D8C | **MATCH** (P8.2060) |

## 5. Impasses

- **Temporaire d'un `new` en r14 dans l'image, r13 ici** (8C0CE0CC, 8C0F491C) : même écart dans deux
  unités. Ni l'ordre des locales, ni une locale de bloc, ni un `operator new` inline à locale, ni
  une écriture morte, ni les compilateurs `mars` et `r3` (pires) ne le déplacent.
- **Copie de `Vec3f` : registre du décalage ou du premier mot** (8C1383A0, 8C13B130, même unité) :
  toutes les formes (pointeurs, décalage nommé, `extern` typé) donnent le même code.
- **Rapport `tp / max_tp`** (8C10ECC4, 8C10DB58) : avec des locales flottantes, l'ordre des
  lectures devient celui de l'image mais fr1/fr2 restent permutés (6 et 21) ; non gardé pour
  8C10ECC4 (la forme à locales n'est pas plus naturelle et l'écart reste).
- **`cmp/eq` aux opérandes inversés** (8C11133C, 2 octets) : vingt formes du test, aucune.
- **Rotation r12/r13/r14 dans des aides inline partagées** (8C09CA88) : changer l'aide `has` casse
  une fonction prouvée de l'unité.

## 6. Points à vérifier par l'agent principal

- P8.2062 (déclarer en premier une locale affectée plus bas) n'a marché qu'une fois sur huit
  essais : à essayer aux lots voisins sur des échanges de registres de travail.
- La « globale relue » (P8.2060) est proche de P8.2001 et P8.1965 ; une fusion des trois est
  possible à la clôture.
- 8C09BB50 : `short s` vient de permute.py (forme plausible : `part_index` est `short`) ; écart 11.
- Les mesures à fort écart (100 à 850 octets) viennent surtout de tailles fausses ; non retentées.

## 7. Auto-contrôle (graine 2026)

20 lignes du tableau tirées au hasard (`random.seed(2026)`, `random.sample` sur les 47 lignes du
brief), remesurées après les modifications : 8C11133C (2), 8C10EE24 (MATCH), 8C10DB58 (24),
8C10F630 (187), 8C10ECC4 (8), 8C09C04C (561), 8C09CA88 (37), 8C1B4E78 (46), 8C1B5A54 (38),
8C20B6C0 (25), 8C13B130 (19), 8C13B8C8 (192), 8C02EF5C (261), 8C030110 (335), 8C0F74F4 (106),
8C1B84D8 (43), 8C1BA168 (848), 8C0CE0CC (5), 8C121AFC (701), 8C0D1594 (740). **20/20** conformes
à la colonne « Après ».
