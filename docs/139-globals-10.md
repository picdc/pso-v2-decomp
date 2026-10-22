# 139 — Globales, dixième lot : tables des techniques et des boss, statiques gardées, Kamui, PPP (phase 39, US2)

_2026-10-22. Tâche US2 de `specs/038-units-globals-10/`. Suite de [135](135-globals-9.md) : formats,
provenance `analysis`, contrôles et règle des dumps patchés ([84](84-newserv-patched-dumps.md),
[85](85-dumps-audit.md)) inchangés._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 4 417 | **4 679** (+262) |
| confiance des nouvelles | — | 262 `probable`, 0 `speculative` |
| lignes existantes retypées ou renommées | — | 0 |
| structures de `symbols/types/globals.h` | 43 | 43 (aucune ajoutée ; `LightEntry` réutilisée) |
| jetons `DAT_8c…` de l'export (hors commentaires) | 4 390 (2 409 adresses) | **3 295 (2 124 adresses)** |
| accès `DAT_` couverts (base : fin de phase 24, 45 109 jetons) | 90,27 % | **92,70 %** |
| `check_globals.py` | OK | **OK** (0 erreur) |
| `data_tables.py --check` | OK | **OK** (77 tables, aucune recouverte) |
| `ApplyGlobals.java` (copie `build/ghidra-p39-2`) | — | 4 679 appliquées, 0 ignorée |
| `ExportDecomp.java` | 0 échec | **0 échec (20 009 fonctions)** |
| échantillon (graine 2026) | — | **17/20 justes à la relecture, 3 corrigées** (§ 6) |
| `check_proofs_symbols.py` | 0 contradiction | **0 contradiction** |

Objectif : +262 globales (≥ 250), 92,70 % des accès (≥ 92 %), contrôles verts, 0 échec : **atteint**.

Mesure : même méthode que [135] (`scan.py`, jetons `\bDAT_8c[0-9a-f]{6}` hors commentaires, base
45 109 jetons). Départ : `build/decomp` (fin de phase 38), 4 390 jetons. Cible : au plus 3 608 jetons
restants (92 %). Passage intermédiaire `decomp-t1` (178 globales) : 3 546 jetons (92,14 %) ; passage
final `decomp-t5` sur le CSV final.

## 1. Méthode

Outils de [135] copiés sous `build/p39-us2/` (non versionnés), chemins et constantes adaptés (départ
4 390, cible 3 608). Ajouts :

- `dos3.sh` : dossier des adresses restantes triées par jetons, sans les zones en impasse (IME `ask`,
  modem `_dp_*`/`_vxd_*`, tables `_dp_` du SDK) ; `SCAN=scan-t1.json` pour repartir d'un passage.
- `empt.py` : candidats « chaîne vide » (octet nul cité seulement en argument) ; tous refusés (§ 7).
- `gen.py` : le premier scalaire de `LightEntry` est un octet (`_pad_0000`), la valeur citée dans la
  note est lue sur 1 octet.

Règle de nommage inchangée : rôle tiré du code (écrivain, lecteur, appel), sinon pas de nom. Les
tables `.data` constantes sont typées en tableaux (identiques à la baserom dans les 23 dumps) ; une
table écrite à l'exécution sous 8C419060 ne l'est pas (§ 7).

## 2. Familles (262)

| Famille | Nombre | Exemples |
|---|---|---|
| tables constantes du jeu | 36 | `TTec*_tier_effects` `u32[3][2]` (12 classes de techniques, P8.83), `boss4_type1_anim_table` `u32[15][8]`, `boss4_type2_anim_table` `u32[10][4]`, `boss4_type{1,2,3}_part_models`, `chara_model_class_table` `u32[14][11]`, `chara_model_file_counts`/`_bases` `u32[14]`, `chara_proportion_cells` `u32[8][3]` et `_grid_points` `f32[9][2]`, icônes VMU (`char_file_vmu_icon` `u8[512]` et palette `u16[16]`, idem carte de guilde et quêtes), `area_direct_compile_buffer_sizes` `u32[18]`, `default_light_entry` `LightEntry` |
| statiques locales gardées (P4.17) | 11 | `panbara_dying_window` (0.7) et `_guard`, `panarms_*`, `lobby_quest_list_title` (« Down Load ») et `_guard`, `lobby_game_list_title` (« Information Counter »), `slime_anim_*_guard` |
| états du jeu (lobby, quêtes, objets, ennemis, éditeurs, son) | 147 | `enemy_kill_sent_flags` `u32[128]`, `award_item_index`, `quest_masterkey_on`, `quest_kill_score` … `quest_enemy_death_score` (`f32`, `qop_F84*`), `offline_start_area`, `snd_listener_pos` `f32[3]`, `volopt_cage_id`, `gyaranzo_missile_nodes` `void *[22]`, `server_redirect_address`/`_port` (paquet 0x19), `hw_register_entry_mode`, `start_menu_second_confirmed` |
| bibliothèques : Kamui/Ninja, middleware, PPP/DNS/DHCP/TCP, Shinobi, BIOS | 68 | `kmi_list_dma_select`, `kmi_flip_requested`, `kmi_ta_end_of_list`, `mw_mng_{server,vsync,start_frame,idle}_funcs` `u32[16][2]`, `mw_mng_err_message` `char[256]`, `ppp_trace_buffer`/`ppp_tx_trace_buffer` `u8[8192]`, `pp_chap_challenge_len` `u16`, `adns_server_addrs` `u32[2]`, `bu_icon_data_sizes`/`bu_visual_data_sizes` `u32[4]`, `syscall_gdrom_vector` (8C0000BC), `syscfg_sound_mode` (8C00007E) |

Par type : 87 `u32`, 78 tableaux, 36 pointeurs, 17 `s32`, 16 `u8`, 10 `char[]`, 9 `f32`, 5 `u16`,
3 `s16`, 1 `LightEntry`.

## 3. Contraintes de `check_globals.py` rencontrées

| Globale | Erreur | Correction |
|---|---|---|
| 2 chaînes vides (8C2EEAC7 des `TLobby_*_list_handle_input`, 8C334AF8 de `TAdStartMenu_ctor`) | `char[1]` : « pas une chaîne de 0 caractères » | retirées (impasse, § 7) |
| `team_name_text` 8C34D6A4 `char[16]` | `.data` réécrit à l'exécution (22/23 dumps) | retirée (impasse) |
| `komorebi_model` `TBinModel *` | relation TBinModel refusée dans 13 dumps patchés | `void *` |
| `fog_editor_active`, `dte_callback_active` | accès 8 bits | `u8` |
| `pp_chap_challenge_len` | lecture 16 bits | `u16` |
| `volopt_cage_id_2` | accès 32 bits | `u32` |
| `mw_mng_idle_funcs` | audit : aucun nom de fonction reconnu dans la note | adresses de code citées (8C362932, 8C3629B4) |
| `default_light_entry` | valeur de note lue sur 4 octets | `gen.py` lit 1 octet (§ 1) |
| `mwply_sfd_fx_work` (memset 0x1CC) et `mwsfd_err_func` | chevauchent `mwsfd_obj_pool` déjà nommée | retirées |

## 4. Bornes

Bornes établies : boucles (`TTec*` 3 niveaux lus dans la table, `boss4_*_part_models` boucles < 6,
< 2, < 3, `gyaranzo_missile_nodes` < 0x16, `gyaranzo_child_nodes` < 0xD, `city_season_event_flags`
< 6, `enemy_kill_sent_flags` < 0x80 avec `mov.l` et `shll2`, `effect_nt_ids` < 0x37), tailles de
`memset` (`bu_fbr_work` 0x1AF8, `mw_mng_err_message` 0x100, `ppp_*trace_buffer` 0x2000,
`dns_query_buffer` 0x800, `dricas_*` 0x40, `quest_board_entries` 0xD8 = 6 × 0x24,
`lobby_game_list_name` 0x11), bornes de parcours (`mw_mng_*_funcs` : `p < suivante`), contenu
(`boss4_type1_anim_table` : 15 lignes jusqu'à `boss4_type1_push_factors` ; `chara_model_class_table` :
14 × 0x2C jusqu'à 8C3017F0 ; `chara_proportion_grid_points` : 9 points indexés par 0..8 ;
`area_direct_compile_buffer_sizes` : 18 tailles avant 8C28FC70 ; `game_tex_memlist` : 0x400 entrées
de 0x44 comme `_nj_texmemlist` ; `choice_search_results` : un mot puis `__construct_array` de 0x20
× 0xD4), icônes VMU (`icon_num` 1, 0x200 octets, palettes de 0x20 qui se suivent).

Bornes `[?]` (écart jusqu'à l'adresse suivante citée, plafonné à 256 éléments) : `tcp_packet_queue`,
`lan_dhcp_context`, `dhc_lease_params`, `ppp_pap_fsm`, `ppp_chap_fsm`, `pp_slhc_buffer`,
`pp_hdlc_tx_frame`, `eor_task_root`, `vsync_task_root`, `heap_monitor_object`, `dialing_task_root`,
`received_guild_card`, `dubchik_part{0,1,2}_nodes`, `ssl_ca_store_path`, `adns_init_name`,
`quest_dat_file_name`, `lobby_connection_lost_text`, `lobby_burst_game_text`,
`lobby_burst_game_flags`. Les mesures n'en dépendent pas (jetons tous sur la première adresse).

## 5. Patterns versés dans docs/45

- **P8.83** : table `{pointeur, nombre}` indexée ; un littéral T et `add #4` ; Ghidra crée
  `PTR_DAT_T` et `DAT_T+4`. Typer T en `u32[n][2]` couvre les deux (8C2907F0, 8C0ACD46).
- **P8.84** : deux statiques voisines lues comme une donnée de 8 octets (`DAT_x._0_4_`,
  `._4_4_`) ; typer les deux adresses (8C47935C `snd_listener_pos`, 8C479368).

Les gardes de statiques locales relèvent de P4.17 (déjà au guide).

## 6. Auto-contrôle : 20 globales tirées au hasard (graine 2026)

`random.Random(2026).sample` des lignes nouvelles portant `docs/139`, triées par adresse
(`build/p39-us2/verify.py`).

| Globale | Relecture | OK |
|---|---|---|
| 8C40CAA0 `bu_icon_data_sizes` `u32[4]` | 0, 0x200, 0x400, 0x600 indexés par `icon_num & 3` (3 fonctions `bu*`) | oui |
| 8C4EC480 `wpn_hand_drawing_parts` | 1 puis 0 dans `TItemWpnHand_draw_parts`, testé par `_on_draw_node` | oui |
| 8C5CF904 `tcp_timer_count` | `= TIMER_GetCounter()` dans `TcpIntervalTimerTaskFunc` | oui |
| 8C3479A4 `quest_enemy_give_score` | écrit par `qop_F84A`, copié en +0x40 par `battle_rules_apply_quest_rules` | oui |
| 8C47BB44 `chara_proportion_cell` | `= chara_proportion_grid_cell(arg1)`, indexe 8C30D1EC | oui |
| 8C515240 `pp_slhc_buffer` `u8[32]` | `pp_slhc_encode(&x)` ; fin à `PP_MdmExtTxBufPtr` | oui |
| 8C5848B0 `nj_vsync_chain_handle` | aussi écrit par `njSetVSyncFunction` (`syChainAddHandler`) | **note corrigée** |
| 8C527F38 `lobby_ball_missile_sound` `u8` | `= cmd->use_missile_sound` (6x79), lu 8 bits | oui |
| 8C480240 `enemy_kill_sent_flags` `u32[128]` | `mov.l` + `shll2`, boucle < 0x80 | oui |
| 8C0000BC `syscall_gdrom_vector` | `(*x)(0, n)` des `gdGdc*` | oui |
| 8C320170 `chara_model_file_bases` `u32[14]` | 0, 14, 28… ajouté par `chara_model_file_index_first` | oui |
| 8C405230 `kmi_ta_end_of_list` | `kmiMemCopy4(dst, &x, 4)` copie **un** mot (`n >> 2`) | **type corrigé** `u32[8]` → `u32` |
| 8C4EA64C `fog_collision_request_mode` | `= arg2`, 1 par le reset, testé par le gestionnaire | oui |
| 8C34799C `quest_kill_score` | `qop_F84C`, copié en +0x14 | oui |
| 8C528224 `tombstone_stone_drawn` | 0 par `_run_task`, testé puis 1 par `_draw_stone` | oui |
| 8C2907F0 `TTecBarta_tier_effects` | `{8C290790, 4}` ×3, `__nwa(n * 4)` (8C0ACD46) | oui |
| 8C4EC158 `award_item_index` | posé par les deux `TQuestThread*`, indexe 8C291B88 | oui |
| 8C4792FC `snd_se_owner_screen_pan` | l'écrivain est `snd_play_se_for_owner_screen_pan` ; remis à 0 par `snd_play_se_for_owner` | **nom corrigé** (`_screen_pos`) |
| 8C50B0C0 `ppp_pap_fsm` | `PP_fsm_sendreq(&x)`, `PP_pap_monitor(&x)` | oui (borne `[?]`) |
| 8C48087C `berura_motion_points` | créée par `_load_assets`, lue par `_state_slap`, détruite par `_release_assets` | oui |

**17/20** justes, 3 corrigées (une note, un nom, un type), sous le seuil de 18/20 de [135] : les
corrections sont faites et la classe d'erreur (taille d'une copie `kmiMemCopy4`, nom d'appelant
tronqué par le dossier) a été relue sur les autres lignes concernées (`snd_*`, `kmi_*`). Avant le
tirage, la relecture des types a aussi fusionné `snd_listener_x/_y/_z` en `snd_listener_pos`
`f32[3]` (copie de vecteur à 8C05FD6E).

## 7. Impasses

- **Chaînes vides** (8C2EEAC7, 8C334AF8, 8C32464F, 8C324BD7, 8C2F8E05, 8C348038…) : `char[1]` refusé
  par le contrôle (chaîne de 0 caractère) ; environ 25 jetons.
- **`.data` réécrit à l'exécution** : `team_name_text` 8C34D6A4 (nom d'équipe, 9 jetons), table des
  poignées ADXT 8C40B9F0 (`memset 0x520`, 8 × 0xA4 ; un `AdxTalk[8]` demanderait la structure dans
  `globals.h`), `flash_reg` 8C345F78, Tekker 8C329058.. : inchangé ([131], [135]).
- **Blocs d'une structure de configuration** : 8C472824, 8C472948, 8C472A6C (pas 0x124 =
  `0x49` mots) et 8C47281C/8C472820 : champs d'un tableau de 3 entrées ISP, non nommés en scalaires.
- **Kamui** : 8C5B90E4, 8C5B9014, 8C5B9270, 8C5B908C/84/88, 8C5B91B8..D0 (rôles proches, un seul
  écrivain), 8C410824/28 : non nommés.
- **IME `ask`**, **modem** (`_dp_*`, `_vxd_*`, `v25ter`, `_Monitor*`), 8C51532C : inchangé.
- Tables sans borne prouvée : `window_draw_frame_quads` 8C292E08, `TWindowDD` 8C341860, couleurs
  `TObjDoor` 8C30AB7C, `TPhotonMagicSquare` 8C321158, `TLensFlare` 8C2FBB0C, saisie au clavier
  8C2FD9A8, masques de sous-commandes 8C2F8E18, outils de boutique 8C292AF0, `map_variations`
  8C294238, sockets UDP 8C2ED988.
- 8CFA2AE0 (adresse de pile passée en `local_c`) et 8CF4C2E0 : hors des données statiques.
- Données écrites seulement à 0 (8C4809DC, 8C428D4C, 8C42D828/838, 8C45C900) : rôle inconnu.

## Fichiers

- `symbols/globals.csv` : +262 lignes (`analysis`, `probable`, note `docs/139`).
- `docs/45-codegen-patterns.md` : P8.83, P8.84 (+2 lignes d'index).
- `docs/139-globals-10.md` : ce document.
- Non modifié : `symbols/types/globals.h`.
- Travail non versionné : `build/p39-us2/` (outils, `game.txt`, `skip.txt`, `dt.txt`,
  `globals-orig.csv`, exports `decomp-t1` à `decomp-t5`, `ghidra-pristine`).
