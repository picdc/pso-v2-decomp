# 25 — Fonctions nommées par lecture du code (chantier US2 de la phase 6)

_Rédigé le 2026-10-16 (tâches T006 à T008)._

Les générateurs automatiques de la phase 5 plafonnaient à 59,7 % de fonctions nommées
([23](23-name-propagation.md) § 5). Ils l'avaient eux-mêmes signalé : les fonctions anonymes
les plus appelées, les « pivots », ne se nomment que par lecture du code. Ce chantier les lit
une à une, par nombre d'appels décroissant, et consigne chaque nom avec les indices qui le
justifient. Le fichier produit est `symbols/analysis-names.csv`.
`tools/name_functions.py` le fusionne comme sixième source de noms.

## En bref

| Mesure (copie `build/ghidra-p6-2`, critère de `tools/coverage.py`) | Avant | Après |
|---|---|---|
| Fonctions | 19 276 | 19 276 |
| Fonctions nommées | 11 500 (59,7 %) | **11 923 (61,9 %)** |
| Octets couverts par un nom | 58,7 % | **60,5 %** |
| Noms sémantiques | 9 027 | **9 450 (+423)** |
| Noms structurels | 2 473 | 2 473 |

- **449 noms par analyse** dans `symbols/analysis-names.csv` : 438 `probable` et 11 `certain`.
  Les 11 noms `certain` sont donnés par une chaîne de debug propre à la fonction (§ 3.9).
  Il n'y a aucune entrée `speculative`.
- **406 fonctions anonymes (`FUN_`) nommées** par analyse. Les 43 autres noms remplacent des noms
  générés de confiance égale : 36 `X_update…`/`X_set_state` et 7 `X_init…` de la propagation.
  S'y ajoutent les entrées `speculative` (commentaire seul) de `ctor-caller` et `string` qui
  désignaient déjà la bonne fonction.
- La propagation existante repart de ces noms : elle produit **12 enveloppes (`callgraph`) et
  5 noms propagés de plus**. Elle ne perd aucun nom de la phase 5 (§ 4.2).
- **SC-002 atteint** : ≥ 400 noms (449) et 61,9 % > 61 %. L'échantillon d'auto-contrôle donne
  20/20 (§ 6). La relecture indépendante revient à l'agent principal (T015).
- Contrôles :
  - `name_functions.py` est déterministe : deux exécutions donnent le même md5
    (`fad60788…`) ;
  - avec `--no-analysis`, la sortie est identique octet pour octet au fichier commité de la
    phase 5 ;
  - l'application est idempotente : la seconde passe donne 0 nom appliqué ;
  - le résultat est un **point fixe** : relancé sur l'export d'après application, le script
    redonne le même fichier.

## 1. Méthode

### 1.1 Choix des fonctions

Un index de l'export C (`build/decomp/*.c`) compte les sites d'appel de chaque fonction.
L'outil est `build/p6-us2/idx.py`, un fichier temporaire non versionné. Les fonctions anonymes
du texte du jeu (`8C010000–8C26C140`) ont été lues par nombre d'appels décroissant :
`8C0DCB58` (661 appels), `8C01C5F0` (344), `8C0540E0` (261), etc. Les îlots de bibliothèques
(libc Hitachi, runtime MSL, PPP/TCP, Dricas, SHC divers : lignes `range:` de
`source-layout.csv`) ont été écartés.

Trois autres viviers ont complété la lecture :
- les fonctions anonymes qui référencent une chaîne : nom de fichier, message de debug,
  étiquette de tampon ;
- les fonctions sans appel direct qui chargent les ressources d'une classe (§ 3.8) ;
- les noms génériques `X_update_<ADDR>` de petite taille (§ 3.10).

### 1.2 Lecture

Pour chaque fonction, on a relu :
- le C exporté (`build/decomp`) et, quand Ghidra perd les arguments, le désassemblage SH-4
  (`sh-elf-objdump` sur `build/baserom.bin`, base `0x8C000000`) ;
- ses appelants et ses appelés nommés, ses chaînes, ses constantes ;
- les appels SDK (Ninja, Shinobi `bu*`, CRI `ADXF_*`/`ADXT_*`, son `sd*`) ;
- les champs nommés (`classes.h`) et les globales (`globals.csv`).

Les formats de newserv (commandes 6x, `ItemData`, `ItemPMT` RootV2, `BattleParamEntry`,
drapeaux de quête) et `pso-gc` (drapeaux de `TObject`) ont servi à confirmer des rôles. Aucun
code n'en a été recopié.

### 1.3 Règles de nommage

- Une méthode d'une classe identifiée a la forme `Classe_methode`. Sinon, le nom est en
  `snake_case` : `<objet>_<action>`.
- Un nom de bibliothèque n'est donné que si la bibliothèque est certaine. La note l'indique
  alors (§ 5).
- Pas de nom vague (`helper`, `process`) : une fonction dont le rôle reste incertain n'est pas
  nommée (§ 7).
- Chaque note cite les indices concrets : adresses, chaînes, champs, constantes, appelants.
- `certain` exige une chaîne de debug qui nomme la fonction elle-même. Sinon, le nom est
  `probable`.
- Collision avec un nom existant : suffixe `_<ADDR>`, par exemple
  `vec3_dist_sq_xz_8C03F3E4`, copie de `vec3_dist_sq_xz`.

## 2. Fusion dans `tools/name_functions.py` (T007)

La nouvelle source `source_analysis` (n° 6 du docstring) lit `symbols/analysis-names.csv`.
Elle passe après les sources par tables (`create-table`, `data-ref`) et avant les sources
heuristiques (`ctor-caller`, `string`, `callgraph`, propagation). Pour chaque ligne :

- elle est ignorée si la confiance n'est ni `probable` ni `certain`, ou si le nom n'est pas
  un identificateur C ;
- elle est ignorée si l'adresse est une méthode de `method-names.csv`, ou si son nom Ghidra
  n'est pas modifiable par le script : `USER_DEFINED`, `IMPORTED`, signature SDK ou fichier de
  labels (`Code.candidate`) ;
- elle est ignorée si une source précédente a donné un nom `certain` et que le nom par analyse
  ne l'est pas ;
- elle est ignorée si la fonction est une enveloppe triviale d'une cible
  `USER_DEFINED`/`IMPORTED`, car la source `callgraph` lui donnerait un nom `certain` ;
- sinon, elle remplace l'entrée éventuelle et marque l'adresse comme prise. Les sources
  suivantes la sautent : elle prime sur `ctor-caller`, `string` (même `speculative`),
  `callgraph` non certain et toute propagation, y compris `update-state` (`X_update_<ADDR>`).

Les noms par analyse sont des **noms établis** pour la suite :
- les enveloppes peuvent les prendre pour cible (`draw_object_tree_with_wrap`) ;
- la propagation s'en sert pour calculer le propriétaire d'une fonction par ses appelants
  (`main_sequence_loop_close_sound_ports`).

**Rôle de la propagation.** Pour le *rôle* d'une fonction, la propagation compte les appelés
nommés par analyse, et les enveloppes de ces noms, comme anonymes (`role_name`). Sans cette
précaution, la première version perdait 83 noms de la phase 5 : 58 `sdk-draw`, 21 `spawn`, 2
`send` et 2 `sdk-sound`. Par exemple, `draw_model_8C01CC90` appelait désormais une fonction
nommée non graphique, si bien que le test « que des appels graphiques » échouait. Avec cette
précaution, aucun nom n'est perdu. Le sens des règles reste celui qui a été échantillonné en
phase 5 ([23](23-name-propagation.md) § 3).

Options : `--no-analysis` ignore le fichier. La sortie est alors identique au fichier commité
de la phase 5, ce qui a été vérifié avec `cmp`. `--sample N --per-source` inclut la provenance
`analysis`.

## 3. Familles de noms

Effectifs approximatifs, regroupés par préfixe.

### 3.1 Fenêtres (`TWindowBase`, `TWindowMenu`, messages ; environ 75 noms)

- **`vt8C272C30` est `TWindowBase`.** Sa fonction d'initialisation `8C0DC770`, appelée par le
  ctor, écrit `"TWindowBase"` dans `m_name`. Les drapeaux `+0x34` se lisent ainsi :
  - bit 1 : fenêtre ouverte ;
  - bit 2 : transition en cours ;
  - bit 4 : bascule demandée ;
  - bit 0x10 : détruire après fermeture ;
  - bit 0x20 : silencieux.

  Noms : `TWindowBase_open` (son `0x50003`), `TWindowBase_close` (son `0x50004`),
  `TWindowBase_close_and_destroy` (le pivot `8C0DCB58`, 661 appels),
  `TWindowBase_update_open_close`, `TWindowBase_animate_rect`, `TWindowBase_snap_rect`,
  `TWindowBase_set_priority`, `TWindowBase_assign_depth`…
  De même, `vt8C281D98` est `TWindowMenuIconLine`, `vt8C275420` est `TWindowAddition` et
  `vt8C282858` est `TWindowMenuInfomation` (orthographe d'origine). **Ces quatre noms de classe
  sont à reporter dans `class-hierarchy.csv`** par le chantier concerné.
- **Parties de fenêtre** (`window_parts_create/update/render/destroy`) et texte
  (`window_text_set_string`).
- **`TWindowMenu`** : `create`, `create_yes_no`, `add_item`, `add_item_color`, `fit_size`,
  `layout_items`, `set_cursor`, `get_selected_value`, `confirm`, `cancel`, `draw_cursor`.
- **`TWindowMessage` et `TWindowMessagePage`** : `set_text`, `set_text_color`,
  `skip_animation`, `is_text_shown`, `scroll_text`, `next_page`, `is_done`. Les comptoirs
  utilisent les fonctions `shop_message_*` et `shop_text_*`, qui développent les balises par
  la table `8C3429C0` des fonctions `text_tag_*`.
- **`TKeyBoardControl`** : `is_entered`, `is_cancelled`, `get_text_copy`, `set_*_position`,
  `suspend`, `resume`.
- **Étiquettes** : `text_label_init`, `text_label_set_state`, `text_label_update_color`.
- **Validation et annulation** (19 noms, § 3.10).

### 3.2 Entités, collisions, mouvements (environ 45 noms)

- **`entity_list`**, l'annuaire trié par identifiant :
  - `entity_list_insert` et `entity_list_remove` (dichotomie, compteurs
    `num_players`/`num_enemies`) ;
  - `entity_assign_id`, `entity_register`, `entity_list_clear` ;
  - `get_entity_by_id` (261 appels), `get_enemy_by_id`.
- **Sphères de collision `+0xDC`** (0x2C octets par sphère) :
  `entity_alloc_collision_spheres`, `entity_free_collision_spheres`,
  `entity_update_collision_spheres`, `entity_set_collision_flags`…, et les tests
  `entity_collide_with_players`, `entity_collide_with_enemies`, `entity_collide_with_objects`.
- **`TObjMotion`** (champs `+0xE8…+0x130`) : `advance_motion` (344 appels),
  `change_motion`, `set_motion`, `frame_reached`, `get_motion_data`.
- **Divers** : `TObjEnemy_set_phase` (méthode virtuelle `+0x17C` avec 5/4, champ `phase`) et
  `player_set_phase`, `player_phase_dispatch`.
- **Mathématiques** : `angle_approach`, `angle_diff_abs`, `vec3_dist_sq`, `vec3_dist_sq_xz`,
  `vec3_normalize_safe`, `entity_rand_float` (rand hors ligne, `PSOV2Encryption_next` sinon),
  `entity_rand_symmetric`.
- **Collisions de la carte**, d'après les étiquettes de debug : `csnVector`, `csnVecterUnder`,
  `csnVectorUnder`, `csnLookAt` (§ 3.9) ; `entity_find_floor`, `entity_move_with_floor`.

### 3.3 Données du jeu (environ 35 noms)

- **`BattleParamEntry.dat` / `_on.dat`.** Quatre tables de 0x60 entrées : statistiques
  (0x24 octets), attaque (0x30), résistances (0x20), mouvement (0x30). Noms : `battle_param_init`,
  `battle_param_load`, `battle_param_get_stats/attack_data/resist_data/movement_data`, et les
  `battle_param_override_*` des opcodes de quête F891–F895 (newserv
  `set_enemy_physical_data`…).
- **`ItemPMT`**, selon la structure `RootV2` de newserv : `item_pmt_load`/`unload`,
  `item_pmt_get_weapon`, `_armor_or_shield`, `_unit`, `_tool`, `_mag`, `_weapon_kind`,
  `_photon_color`, `_weapon_range`, `_sale_divisor`, `_mag_feed_entry`, `_star_value`,
  `_special`, ainsi que `item_get_pmt_entry`.
- **Objets** : `ItemData_clear` (156 appels ; disposition `ItemData` de newserv),
  `get_item_by_id`, `alloc_item_id`, `floor_item_find_by_id`, `floor_item_remove_by_id`,
  `item_get_display_name`.
- **Drapeaux** : `quest_flag_get` (1 024 drapeaux par difficulté), `switch_flag_get`,
  `switch_flag_is_set`, `switch_flag_clear` (en lien avec `sub6x05_handler`).
- **Zones** : `get_current_map_area` (242 appels ; table de variantes `8C4F2450`),
  `is_boss_area`, `is_current_area_field`, `is_ultimate_difficulty`, `is_online_game`,
  `is_battle_mode`.

### 3.4 Fichiers et ressources (environ 50 noms)

- **`TGStream` et archives GSL** : `TGStream_open`, `_read`, `_close`, `_align`,
  `_load_file`, `_load_file_alloc`, `TGStream_gsSctLoadFile` (§ 3.9), `gsl_open_archive`,
  `gsl_close_archive`, `gs_get_file_size`.
- **Tampon temporaire** : `TmpBufUseReq` et `TmpBufRelease` (§ 3.9), `TmpBuf_is_free`.
- **Formats** :
  - `prs_decompress`, le décompresseur PRS (bit de contrôle, copie courte ou longue, fin
    sur mot nul) ;
  - `load_rel_file`, avec la table de relocation du pied ;
  - `load_pr2_pr3`, `load_language_text`, `load_file` ;
  - `TBinModel_load_bml`, `TBinModel_load_file_list`, `TBinModel_release`,
    `TBinModel_finish_if_loaded` ;
  - `LoadBmlExec`, `LoadPvmFileTls`, `psoLoadTexture`, `psoLoadTexturePvmFile` ;
  - `load_texture_prs_pvm`, `load_pvm_into_texlist`.
- **Scène** : `scene_load_area_files`, `scene_load_collision_rel` (« c.rel »), et
  `scene_load_n_rel`/`_d_rel`/`_t_rel`, nommés d'après leur suffixe sans interpréter le
  contenu. Fichiers de placement : `load_object_set_file` et `load_enemy_set_file`.
- **VMU** : `vmu_find_drive_with_file`, `vmu_find_drive_with_space`, `vmu_save_file`,
  `vmu_load_system_file`, `vmu_save_system_file`, `vmu_load_guild_card_file(_v2)`,
  `guild_card_build_vmu_image`, `main_data_build_vmu_image`.

### 3.5 Entrées, séquences, réseau

- **Manette et clavier** : `pad_check_repeat`, `_dpad`, `_dir`, `pad_pressed_dir`,
  `pad_held_dir`, `pad_pressed_ok` (A), `pad_pressed_cancel` (B), `pad_states_clear`,
  `input_pressed`, `keyboard_keys_to_buttons`, `keyboard_key_down`, `keyboard_modifiers_match`.
- **Boucle principale** : `main_sequence_loop` (table `{init, boucle, fin}` en `8C2EECB0`),
  `get_current_sequence` (0x0F hors ligne, 0x10 en ligne), `change_sequence`,
  `set_next_sequence`, `goto_next_sequence`.
- **Commandes 6x** :
  - `send_subcommand` (231 appels), `send_or_dispatch_subcommand`, `dispatch_subcommand`,
    `dispatch_received_subcommands`, `dispatch_queued_subcommands` ;
  - `send_dark_falz_actions` (6x19), `TBoss2DeRolLe_set_phase_and_send` (6x13/6x14),
    `player_send_release_hold` (6x2D) ;
  - `TPacket_open_for_client`, `send_logout_if_connected`.
- **Configuration réseau** : `isp_config_*`, `net_config_*`, `make_dricas_mail_address`.

### 3.6 Son

`snd_play_bgm`, `snd_stop_bgm`, `snd_set_bgm_archive`, `snd_play_adx_effect` (second flux ADX :
« kaijo.adx »), `snd_play_city_event_bgm` (Jinglebell, Valentine, Easter…), `play_levelup_jingle`,
`snd_set_se_pitch`, `snd_pitch_last_se_ultimate`, `remap_enemy_se_id`.

**Hypothèse.** `snd_set_se_pitch` repose sur l'identification de `8C3526F0` comme
`sdShotSetPitch` : c'est une fonction `sdShot*` entre `sdShotServer` et `sdShotStop`. Les
valeurs ±0x100 et −0x300, cette dernière appliquée en Ultimate, vont dans ce sens, sans le
prouver.

### 3.7 Texte, debug, divers

- **Tampon de texte** : `text_buffer_reset`, `text_buffer_append`, `_append_int`,
  `_append_int_padded`, `_append_hms`, `_append_page`, `int_to_decimal_string`,
  `text_get_max_line_width`, `safe_strnlen`, `filename_with_suffix`.
- **Debug** :
  - `debug_print_stub` et `debug_printf_stub_*` sont des fonctions vides `rts; nop` qui
    reçoivent des messages formatés : traces retirées de la version commerciale ;
  - `debug_draw_heap_stats`, `debug_dump_task_tree`, `debug_int_field_init`,
    `debug_float_field_init`, `is_edit_mode`, `editor_list_add`.
- **Caméra et objets 3D** : `camera_set_mode`, `camera_restore_player_mode`, `draw_object_tree`,
  `draw_object_tree_with`, `set_object_node_callback`, `object_tree_get_node`,
  `cnk_model_set_texture_id`.

### 3.8 Chargeurs de ressources par classe (54 noms `X_load_assets`)

Ces fonctions n'ont aucun appel direct dans l'export : elles sont atteintes par un pointeur de
fonction. Chacune charge les fichiers d'une classe (`bm_ene_bm1_shark_a.bml`,
`fe_obj_door.pvm`…) par `TBinModel_load_bml` et `LoadPvmFileTls`, puis range les pointeurs dans
des globales.

La classe est celle dont les méthodes lisent ces globales. Le calcul est fait par
`build/p6-us2/loaders.py`, et la note cite les deux premières méthodes lectrices. Exemple :
`8C03769C` écrit `8C4732E0…E8`, que lisent `TObjEneShark_ctor` et `TObjEneShark_v91`.

Trois noms prennent un préfixe partagé par plusieurs classes sans classe de base nommée :
`TObjLazerFence`, `TOContainerAncient` et `TOHangceilingCave01`. Le dernier est déjà employé
par `TOHangceilingCave01_create`. Les fonctions de libération symétriques n'ont pas été
trouvées par la même méthode, car elles ne remettent pas les globales à zéro par une constante.

### 3.9 Noms `certain` (chaîne de debug propre à la fonction)

| Adresse | Nom | Chaîne |
|---|---|---|
| 8C011214 | `csnVector` | `"csnVector()"` (étiquette passée à la sonde de debug) |
| 8C011290 | `csnVecterUnder` | `"csnVecterUnder()"` (orthographe d'origine) |
| 8C011308 | `csnVectorUnder` | `"csnVectorUnder(Use Buffer)"` |
| 8C0113BC | `csnLookAt` | `"csnLookAt()"` |
| 8C03E670 | `LoadBmlExec` | `"LoadBmlExec: %s cannot open."` + étiquette `"LoadBmlExec"` |
| 8C03F054 | `TmpBufUseReq` | `"TmpBufUseReq:%s: can't use"` |
| 8C03F0B4 | `TmpBufRelease` | `"TmpBufRelease:%s: Bad Release"` |
| 8C1188F0 | `LoadPvmFileTls` | `"LoadPvmFileTls:%s load error."` + étiquette `"LoadPvmFileTls"` |
| 8C118B48 | `psoLoadTexture` | `"psoLoadTexture:%s load error."` |
| 8C118BAC | `psoLoadTexturePvmFile` | `"psoLoadTexturePvmFile:%s file not found."` |
| 8C1A8878 | `TGStream_gsSctLoadFile` | `"TGStream::gsSctLoadFile Malloc Failed."` |

Les quatre noms de la source `string` restaient `speculative`, parce que les messages étaient
partagés entre fonctions voisines. La lecture les départage : chaque fonction porte son propre
message.

### 3.10 Noms génériques remplacés (43)

- **Validation et annulation des menus** (19) : `X_confirm` joue `0x50001`, pose le bit
  « validé » et met l'étiquette dans l'état 2 ; `X_cancel` joue `0x50016` et pose le bit
  « annulé ». `TWindowMenu_confirm` joue `0x50006` (son d'erreur) sur un élément désactivé,
  et `TWindowMenu_get_selected_value` lit ensuite le bit 2. Cela confirme la piste
  « confirm/cancel » de [23](23-name-propagation.md) § 4.
- **Point central des ennemis** (13) : `X_update_center_point` calcule le centre `+0x324`
  (`center_x`…, champ nommé par US3) à partir de la position avec un décalage de hauteur, puis
  le recopie en `+0x78`. `X_copy_center_point` ne fait que la recopie.
- **Autres** : `TWindowMessage_scroll_text`, `TNpcPlayer_set_mode`,
  `TTecPlayerInfluence_apply_to_targets`, `TWindowTimer_smooth_position`,
  `TWindowOptionCtrl_play_jukebox`, `TWindowKeyBoardSoft_cancel_input`.
- **Initialiseurs de membres** (signalés par le chantier US1, confirmés par lecture). La
  propagation `ctor-init` les rattachait à la classe, alors qu'ils travaillent sur un petit
  membre :
  - `8C01E5C0` → `vec3_clear` ;
  - `8C03C3C8` → `byte4_clear` ;
  - `8C03C0B8` → `countdown_tick` ;
  - `8C252B78` → `tech_levels_clear` (19 octets à 0xFF, le tableau que lit
    `get_technique_level`) ;
  - `8C25EA04` → `clear_entries_8x5` ;
  - `8C0DB294`/`8C0DB27C` → `s16x2_u32_clear`/`_ctor` ;
  - `8C1380EC` → `clear_bytes_1C_1D`.

  La règle `ctor-init` de la propagation reste inchangée. Sa nuance était déjà documentée
  ([23](23-name-propagation.md) § 3) : « les initialiseurs de membres sont en réalité les
  constructeurs d'un petit type embarqué ». **À décider par l'intégration** : exiger que r4
  soit `this` lui-même, et non un membre, retirerait ces cas de la règle.

## 4. Mesure (T007)

### 4.1 Commandes

```sh
python3 tools/name_functions.py --stats          # écrit symbols/function-names.csv (~20 s)
python3 tools/name_functions.py --no-analysis --out /tmp/x.csv && cmp /tmp/x.csv <fichier de la phase 5>
S=build/p6-us2
/opt/ghidra/support/analyzeHeadless build/ghidra-p6-2 psov2 -process baserom.bin -noanalysis \
  -scriptPath "$PWD/tools/ghidra" \
  -postScript ExportFunctions.java $PWD/$S/before.csv \
  -postScript ApplyFunctionNames.java "$PWD/symbols/function-names.csv" \
  -postScript ExportFunctions.java $PWD/$S/after.csv \
  -postScript ApplyFunctionNames.java "$PWD/symbols/function-names.csv"
python3 tools/name_functions.py --functions $S/after.csv --out $S/fn2.csv --quiet
cmp symbols/function-names.csv $S/fn2.csv                 # point fixe
```

**Couverture.** `tools/coverage.py` lit `symbols/functions.csv`, l'export Ghidra du dépôt. Il
a été lancé sans modification dans un répertoire temporaire (`build/p6-us2/cov`) : copie de
`tools/coverage.py`, `match_candidates.py`, `sh4feat.py` et `symbols/*.csv`, avec l'export
`before.csv` ou `after.csv` placé en `symbols/functions.csv` et l'option `--no-append`. Le
calcul direct du critère `named` (`source != DEFAULT`) sur les mêmes exports donne les mêmes
chiffres.

### 4.2 Résultats

```
ApplyFunctionNames: 475 appliqués, 41 ignorés (41 confiance speculative (commentaire seul));
  1495 déjà nommés, 0 fonctions créées, 52 noms ANALYSIS remplacés, 475 commentaires ajoutés
(seconde passe) ApplyFunctionNames: 0 appliqués, ...; 1970 déjà nommés, 0 ... remplacés, 0 commentaires
before: functions 19276 named 11500 named_pct 59.7 named_bytes_pct 58.7 semantic 9027 structural 2473
after:  functions 19276 named 11923 named_pct 61.9 named_bytes_pct 60.5 semantic 9450 structural 2473
name_functions.py : deux exécutions -> md5 fad607886581e41f72171a98639bd54b ; point fixe vérifié
```

**Différence avec le fichier de la phase 5** (`git show HEAD:symbols/function-names.csv`) :

| Mouvement | Effectif |
|---|---|
| Entrées gagnées | 423 : 406 `analysis`, 12 `callgraph`, 3 `spawn`, 2 `release` |
| Entrées perdues | 0 |
| Noms générés remplacés par analyse | 43 |
| Noms propagés retouchés | 9 |

Les neuf noms propagés retouchés se répartissent ainsi :
- **suffixe retiré** : quatre noms perdent leur suffixe, parce que le nom sans suffixe s'est
  libéré (`TWindowMessage_update`) ;
- **nouveau propriétaire** : `snd_close_sound_ports` devient
  `main_sequence_loop_close_sound_ports`, son seul appelant étant désormais nommé ;
- **enveloppes** : trois `draw_model_8C0C3C…` deviennent des enveloppes
  `draw_object_tree_with_wrap…`, ce qui est exact (`mov.l #8C0C473C ; jmp`).

## 5. Fonctions de bibliothèque repérées hors des plages connues

Ce sont des fonctions de la libc Hitachi SHC (`libsh4nlfzn`) situées juste avant ou juste
après la plage `range:8C12B44C-8C1306AE` de `source-layout.csv`. Elles ont reçu leur nom de
bibliothèque, avec une note explicite :

| Fonction | Nom | Indice |
|---|---|---|
| 8C12B388 | `sqrtf` | `fsqrt`, puis `errno` 0x44C/0x44D |
| 8C12B3C8 | `srand` | écrit la graine que lit `rand` (signature sdk-exact) |
| 8C12B3D4 | `sscanf` | `_fmtin(1, …)` |
| 8C12B410 | `sprintf` | `_fmtout(1, …)` |
| 8C12B954 | `floorf` | appelle `_in_floors` |
| 8C12B9A4 | `frexpf` | exposant − 0x7E, mantisse dans [0,5 ; 1) |
| 8C12BA18 | `log10f` | appelle `_in_log10s` |
| 8C12BA68 | `logf` | appelle `_in_logs` |
| 8C12BC7C | `modff` | appelle `_in_modfs` |
| 8C12BCD8 | `powf` | appelle `_in_pows` |
| 8C1306B8 | `abs` | `labs` est indiscernable |
| 8C1306C8 | `acosf` | appelle `_in_acoss` |
| 8C130718 | `atan2f` | appelle `_in_atan2s` ; 223 appels |
| 8C130774 | `ceilf` | appelle `_in_ceils` |
| 8C1307C4 | `cosf` | appelle `__in_coss` |

`8C4EA500` est `errno`. Les valeurs 0x44C et 0x44D sont `EDOM` et `ERANGE` de SHC.

**À reporter** : la plage `range:` de la libc devrait commencer vers `8C12B388` et finir vers
`8C130810`. Ces fonctions sortiraient alors des cibles de la propagation, et `gen_sources.py`
les rangerait avec la libc.

Restent anonymes et sont signalées :
- `8C13064E`, l'arrondi interne de `_xtostr`, et `8C12D960`, la lecture de caractère de
  `_fmtin` : fonctions internes de la libc au nom inconnu ;
- `8C3526F0`, `8C35263C` et `8C3527A4`, trois `sdShotSet*` du SDK son (Pan, Pitch ou Vol),
  non départagés.

## 6. Échantillon d'auto-contrôle (graine 2026, 20 noms tirés dans le CSV)

| Adresse | Nom | Verdict |
|---|---|---|
| 8C02A6D4 | `TObjPlayer_is_active` | ✔ non nul, bit 4 de `player_flags` libre, parent `tl_03` |
| 8C030CC8 | `scene_load_t_rel` | ✔ lit `nom + "t.rel"` (rôle du fichier non interprété) |
| 8C04C7A4 | `load_language_text` | ✔ `"TextJapanese"`… selon la langue |
| 8C065928 | `TBoss1Dragon_load_assets` | ✔ `bm_boss1_dragon_a.bml`, globales lues par `TBoss1Dragon_*` |
| 8C0E1F6C | `window_parts_update` | ✔ méthode `+0xC` de chaque partie après l'ouverture |
| 8C114334 | `TOKeyAncient02_load_assets` | ✔ `o_key_ancient02.pvm`, globales lues par la classe |
| 8C119A54 | `TWindowMessage_create_fit_height` | ✔ lignes = (h − 26) / 20 |
| 8C11A0C0 | `TWindowMessage_is_text_shown` | ✔ ouverture finie, défilement atteint, aucune ligne en cours |
| 8C1306B8 | `abs` | ✔ `cmp/pl; neg` (`labs` est équivalent) |
| 8C1307C4 | `cosf` | ✔ `__in_coss` + `errno` |
| 8C143560 | `TBoss2DeRolLe_load_assets` | ✔ `bm_boss2_de_rol_le_a.bml` |
| 8C1575D8 | `TWindowMenu_get_selected_value` | ✔ valeur de l'élément sous le curseur `+0x88` |
| 8C158590 | `item_pmt_get_mag` | ✔ `RootV2 +0x14 mag_table`, entrées de 0x14 octets |
| 8C17302C | `float_step_toward` | ✔ ajoute le pas, borne à la cible |
| 8C19B5BC | `get_current_vmu_drive` | ✔ passé à `buGetDiskFree`/`buStat` |
| 8C1C833C | `ItemData_clear` | ✔ 12 + 4 + 4 octets, id = 0xFFFFFFFF |
| 8C1CDBB8 | `TWindowMenuIconLine_add_item` | ✔ remplit l'élément suivant si la capacité le permet |
| 8C1DC634 | `TWindowMenuInfomation_init` | ✔ écrit `"TWindowMenuInfomation"` dans `m_name` |
| 8C22C114 | `TWindowSoundBalance_confirm` | ✔ son `0x50001` + bit « validé » |
| 8C252B78 | `tech_levels_clear` | ✔ 19 octets à 0xFF en `+0x48` |

**20/20**. C'est un auto-contrôle, pas la relecture indépendante exigée par FR-005.

## 7. Impasses et limites

**Pivots non nommés : rôle non établi.**

| Fonction | Appels | Lecture | Raison du renoncement |
|---|---|---|---|
| `8C1AD128` | 158 | construit deux tableaux de 4 éléments de 4 octets | membre de joueur au rôle inconnu |
| `8C04A798` | 123 | projection au sol avec seuils `+0x31C` | rôle exact non établi |
| `8C075BF0` | 105 | point d'attache d'une arme (méthode `+0x138` du porteur ou matrice d'os) | classe porteuse `vt8C26E5CC` anonyme |
| `8C05A254` | 86 | écrit `+0x394` des ennemis | sens du champ inconnu |
| `8C0A75E0`, `8C0A79A0` | 57 chacune | bits de `+0x30` des particules | sens des bits inconnu |
| `8C05C130`, `8C05C4E0` | | calculs sur `+0x3AC` des ennemis | rôle non établi |
| `8C0420DC`, `8C044310`, `8C04467C` | | angles et trajectoires | rôle exact non établi |
| `8C244718` | | accesseur de la structure de règles `8C42D95C` (famille `8C24472C…8C2448D0`) | correspondance avec les `BattleRules` de newserv non prouvée |

**Fonctions de zone.** `8C033EF4`, `8C033F3C`, `8C03C6F0` et `8C03C710` sont les initialisations
et libérations communes de chaque zone ([12](12-function-names.md) § 2.2). Ce sont des
enveloppes de `8C033F14`, `8C033F5C`, `8C03C730` et `8C03C758`, appliquées à la zone courante.
Leur contenu n'a pas été lu : pas de nom.

**Préfixes douteux.** Un nom comme `TObjEneMoja_*`, quand la fonction sert aussi à d'autres
ennemis, a été évité : les fonctions partagées reçoivent un nom `entity_*` ou `TObjEnemy_*`.
`8C05B4C8`, `TObjEneBm3FlyNest_v95` signalé par US1, est un nom structurel posé par
`ApplyMethodNames` sur un slot partagé par une quinzaine de vtables. Il ne vient pas de
`method-names.csv`. Il n'a pas été renommé : c'est le nom de la première vtable de la famille,
et le corrige-t-on, il faudrait corriger la règle de `pso_gc_match.py`.

**Hypothèses non prouvées** :
- l'identification de `8C3526F0` comme `sdShotSetPitch` (§ 3.6) ;
- `is_battle_mode`, qui suppose que l'octet 0 de `8C42D95C` vaut 1 en mode bataille ;
- `TKeyBoardControl_is_cancelled` (bit 0x40) ;
- les noms `scene_load_*_rel`, qui décrivent le suffixe et non le contenu du fichier.

**Grandes fonctions.** Les machines à états de plus de 400 octets (IA, menus) ne sont pas
nommées par une simple lecture, sauf message propre (`LoadBmlExec`).

## 8. Fichiers

- `symbols/analysis-names.csv` : 449 lignes, `address,name,provenance,confidence,note`,
  triées par adresse.
- `tools/name_functions.py` : source `analysis` (`load_analysis`, `source_analysis`), option
  `--no-analysis`, `role_name` dans la propagation.
- `symbols/function-names.csv` : régénéré, 2 011 entrées.
- Outils temporaires non versionnés : `build/p6-us2/idx.py` (index, rang, appelants),
  `add.py` (ajout validé au CSV), `loaders.py` (§ 3.8), `dis.sh`.
