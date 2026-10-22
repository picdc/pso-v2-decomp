# 135 — Globales, neuvième lot : littéraux de chaîne, brouillard, saisie de mots, BGM, `TBoss1Dragon_bp_movement` (phase 37, US2)

_2026-10-22. Tâche T003 de `specs/036-units-globals-9/tasks.md` (SC-002). Suite de
[131](131-globals-8.md) : formats, provenance `analysis`, contrôles et règle des dumps patchés
([84](84-newserv-patched-dumps.md), [85](85-dumps-audit.md)) inchangés._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 4 041 | **4 417** (+376) |
| confiance des nouvelles | — | 376 `probable`, 0 `speculative` |
| lignes existantes retypées ou renommées | — | 3 (§ 5) |
| structures de `symbols/types/globals.h` | 43 | 43 (aucune ajoutée) |
| jetons `DAT_8c…` de l'export (hors commentaires) | 5 597 (2 849 adresses) | **4 390 (2 410 adresses)** |
| accès `DAT_` couverts (base : fin de phase 24, 45 109 jetons) | 87,6 % | **90,27 %** |
| `check_globals.py` | OK | **OK** (0 erreur) |
| `data_tables.py --check` | OK | **OK** (77 tables, aucune recouverte) |
| `ApplyGlobals.java` (copie `build/ghidra-p37-2`) | — | 4 417 appliquées, 0 ignorée |
| `ExportDecomp.java` | 0 échec | **0 échec (20 009 fonctions)** |
| échantillon (graine 2026) | — | **20/20** (§ 7) |
| `check_proofs_symbols.py` | 0 contradiction | **0 contradiction** |

SC-002 : +376 globales (≥ 250), 90,27 % des accès (≥ 90 %), deux contrôles verts, 0 échec : **atteint**.

Mesure : même méthode que [131] (`scan.py`, jetons `\bDAT_8c[0-9a-f]{6}` hors commentaires, base
45 109 jetons). Départ : `build/decomp` (fin de phase 36), 5 597 jetons, identique à la fin de
[131]. Cible : au plus 4 510 jetons restants (90 %). Passage `decomp-t1` (4 417 globales) : 4 390 jetons, 90,27 % (estimation `est.py` 4 407, l'écart vient des 16 jetons de `buProgMaxTbl` retypée).

## 1. Méthode

Outils de [131] copiés sous `build/p37-us2/` (non versionnés), chemins, phase et document adaptés.
Ajouts :

- `strgen.py` : littéraux de chaîne cités par le code (§ 3) ; `strs.py` les compte.
- `dl.sh` : toutes les lignes de l'export qui citent une liste d'adresses, avec la fonction
  englobante (plus rapide que la fiche `cdos.py` pour trancher un rôle).
- `est.py` et `cov.py` : constantes remises au départ de la phase (5 597 jetons, cible 4 510).
- `verify.py` : le tirage ne prend que les lignes **nouvelles** (absentes de `globals-orig.csv`),
  pas les lignes retypées qui portent aussi `docs/135`.

Choix des cibles : grappes de jetons restants triées par poids (`cdos.py`), lecture des fonctions
qui écrivent ou bornent. Règle de nommage inchangée : rôle tiré du code (écrivain, lecteur,
appel), sinon pas de nom.

## 2. Contraintes de `check_globals.py` rencontrées

| Globale | Erreur | Correction |
|---|---|---|
| 15 littéraux avec `\n`, `\t` ou `\r` (`"\n"`, `"\tC4"`, `"\r\n\r\n"`…) | `char[N]` exige N-1 caractères imprimables | retirés (impasse, § 8) |
| `icon_line_def_name` (8C334CE0) `void *` | valeur hors RAM dans 22/23 dumps (bloc `.data` réécrit) | `u32` |
| `dl_type_handlers` (8C5D1988) `void *[2]` | pointeurs de rappel refusés dans 15/23 dumps | `u32[2]` (adresses) |
| `ppp_ctx_state` (8C337F58) `u32` | lu une fois en 16 bits (`ppp_call_get_status`) | `u32[1]` : début d'un bloc passé par adresse à `PP_fsm_reset` et aux moniteurs ; la note le dit |

## 3. Familles (376)

| Famille | Nombre | Exemples |
|---|---|---|
| littéraux de chaîne cités en argument | 158 | `str_addrawlinetask_dot_prs`, `str_pct_08x` (`"%08X"`), `str_dot_dot` (`".."` de `gdFsChangeDir`), `str_spsd`, `str_riff`, `str_cn_eq_quote` (`x509_parse_attribute`) |
| saisie de mots (`TWindowDD`, `WS`) | 34 | `word_select_active_rect` `f32[4]`, `_inactive_rect`, `_left_rect`, `_right_rect`, `word_select_number_max` `s32[6]`, `ws_scrollbar_*` (16 coordonnées) |
| brouillard | 12 | `fog_ctrl_slots` `u32[4][22]`, `fog_ctrl_slot_ptrs` `void *[4]`, `fog_density_tables` `u32[1024]`, `fog_blend_from/_to/_next` |
| son : BGM à parties | 13 | `snd_bgm_archive_mode`, `snd_bgm_next_part`, `snd_bgm_afs_index` `s32[2]`, `snd_bgm_play_frames` `s32[2]`, `snd_bgm_archive_name` `char[32]` |
| jeu : lobby, caméra, objets, combat, quêtes VMU, éditeurs | 105 | `radar_markers` `u32[64][5]`, `shop_equipment_list` `u32[16][5]`, `city_season_texlists` `void *[6]`, `cm_character_part_slots` `u32[10][2]`, `battle_alive_flags` `s32[4]`, `vm_quest_file1_done`, 10 vecteurs `*_camera_eye/_target` `f32[3]` |
| bibliothèques : DHCP, PPP/slhc, TCP/IP, modem, cvFs, Sofdec, SSL, Ninja | 54 | `dhc_subnet_mask`, `dhc_domain_name` `char[256]`, `slhc_tstate` … `slhc_recv_current` (ordre de la `slcompress` de Van Jacobson), `dl_if_entries` `u8[4][48]`, `bl_dial_digits` `char[41]`, `cvfs_default_device` `char[9]`, `sflib_num_handles`, `ssl_md5_t_table` `u32[65]` |

Par type : 168 `char[]` (158 littéraux, 10 tampons), 49 autres tableaux, 56 `u32`, 42 `f32`,
23 pointeurs, 18 `u8`, 14 `s32`, 6 `u16`.

**Littéraux de chaîne.** Une adresse est retenue si la baserom y porte une chaîne imprimable
terminée par 0, identique dans `pso-ram.bin`, hors table de `data-tables.csv`, et si **chaque**
citation de l'export est un argument d'appel (`f(…, &DAT_x, …)`) ou une entrée de menu
(`= (u32)&DAT_x`). Les chaînes d'un ou deux caractères indexées comme tableaux (`(&DAT_x)[i]`,
`*(int *)(&DAT_x + …)`) sont des tables de nombres et sont écartées (43 candidates). Nom :
`str_` puis le texte translittéré (`%` → `pct`, `.` → `dot`, `:` → `colon`…), suffixé par l'adresse
basse en cas de doublon. Ces chaînes sont des littéraux anonymes dans la source ; le nom ne sert
qu'à la lecture de l'export.

## 4. Contrôles

`tools/check_globals.py` :

```
[2] globals.csv: 4417 globales (certain 52, probable 4365, speculative 0), 0 erreurs de format
[3b] relations entre globales: 2505 verifications, 0 erreurs (dumps vierges: 87 verifications, 0 erreurs; dumps patches: 2418, 0)
check_globals: OK (0 erreurs)
```

`python3 -I tools/data_tables.py --check` : `data_tables --check: OK` (77 tables, aucune
globale dans leur étendue).

Pipeline (`build/p37-us2/apply.sh t1`) : `ApplyGlobals: 4417 appliques {certain=52, probable=4365}, 0 ignores` ; types : 379 créés ; `ExportDecomp: 20009 decompiled, 0 failed, 54 files`. Après le passage, seules les notes de quatre lignes ont changé dans le CSV (`bgm_col_hit` et les trois lignes du § 5) : l'export n'en dépend pas.

`check_proofs_symbols.py` : 0 contradiction.

## 5. `TBoss1Dragon_models` tranchée, lignes existantes retypées

| Adresse | Avant | Après | Indice |
|---|---|---|---|
| 8C47941C | `TBoss1Dragon_models` `void *[3]` | `TBoss1Dragon_bp_movement` `BattleParamMovement *[3]` | voir ci-dessous |
| 8C516E40 | `vm_quest_dat_buffer` `void *` | `vm_quest_file2_done` `u32` | `vm_quest_file_chunk_received` fait `ppvVar3 = &x` puis `*ppvVar3 = 1` quand le dernier bloc (< 0x400) de `vm_quest_file2_entry` arrive ; aucun écrivain n'y range de tampon (0 par `vm_quest_download_init`, `vm_quest_file_open_received`, `TQuestVmDownLoadServer_free_buffers`). Ses deux voisines (8C516E44, 8C516E48) sont les drapeaux des deux autres fichiers |
| 8C40C95C | `buProgMaxTbl` `u32` | `buProgMaxTbl` `u32[4][20]` | table indexée `buVmsDrive[d][1] * 0x50` par 11 fonctions `vmsfs_*` (mots +4 à +0x48 copiés en `buVmsDrive[d][0xD]`) ; 4 lignes de 0x50 (17, 30, 57, 124 en +4) ; nom SDK gardé |

**`TBoss1Dragon_models` (8C47941C).** `TBoss1Dragon_load_assets` remplit les trois entrées par
`battle_param_get_movement_data(TBoss1Dragon_bp_movement_ids[i])` (boucle `< 3`, juste après les
boucles `get_stats`, `get_attack_data`, `get_resist_data`). Les lectures confirment la structure
`BattleParamMovement` (`fparam[6]` puis `iparam[6]`, déjà dans `globals.h`) :
`TBoss1Dragon_update_collision_spheres` lit `+0x18`, `+0x1C`, `+0x20` **en entier** puis les
convertit en flottant (rayons des sphères : `iparam[0..2]`) ; `boss1_crater_attack_power` lit `+4`
en flottant (`fparam[1]`), d'autres lectures `+0xC`, `+0x10`, `+0x14` en flottant. Ce ne sont pas
des modèles : docs/133 avait raison. Nom aligné sur `TBoss1Dragon_bp_stats/_attack/_resist`.

Les trois indices voisins 8C3088B4, 8C3088C8, 8C3088DC (`TBoss1Dragon_bp_stats_slot`,
`_attack_slot`, `_resist_slot`) choisissent l'entrée passée à `TObjEnemy_init_battle_params`.

**Renommage et copie incrémentale.** `ApplyGlobals.java` garde un nom `IMPORTED` déjà posé : sur
`build/ghidra-p37-2` (copie de la fin de phase 36), l'export montre encore
`TBoss1Dragon_models` et `vm_quest_dat_buffer` (« nom conserve » dans le journal). La
reconstruction complète (`tools/rebuild.sh`, import neuf) prend le nom du CSV. La mesure n'en
dépend pas (adresses déjà nommées).

## 6. Bornes des tableaux (relues avant le tirage)

Chaque borne vient d'une boucle, d'une adresse de fin dans le code, d'une taille de `memset` ou
`strncpy`, ou de la globale suivante : `fog_ctrl_slots` (boucle `< 4`, pas 0x16 mots, fin au
tableau de pointeurs 8C4E928C), `fog_density_tables` (boucle `< 0x400`, fin 8C4EA2D0),
`fog_slot_flags` (boucle `< 8`, fin `fog_entries`), `radar_markers` (`radar_marker_count < 0x40`,
pas 0x14, fin `radar_marker_count`), `shop_equipment_list` (`i < 0x10`, pas 5 mots),
`city_season_texlists` (boucle `< 6`), `cm_character_part_slots` (fin au second tableau
8C47F68C passé au même appel), `word_select_number_max` (6 plafonds, fin `ws_scrollbar_arrow_y`),
`word_select_*_rect` (x, y, largeur, hauteur posés en `target_*`), `dl_if_entries` (4 × 0x30
jusqu'à `if_table_num`), `bl_dial_digits` (au plus 0x28 chiffres plus le terminateur),
`dhc_domain_name` (`memset 0x100`), `lan_dhcp_domain_name` (fin au DNS 8C4726E4),
`snd_bgm_archive_name` (`strncpy 0x20`), `chara_making_name` (`strncpy 0xC` puis terminateur en
+0xC), `user_search_current_*` (`memset 0x11`, trois textes de 0x11 octets jusqu'à 8C515D94),
`battle_ready_flags` `u8[4]` (fin `battle_win_pfx_enabled`), `battle_alive_flags` `s32[4]` (fin
8C528080), `battle_respawn_sets` `s16[4]` (fin `battle_team_numbers`), `cvfs_default_device`
(`memset 9`), `ssl_md5_t_table` (index `i + 1`, T[1..64] de la RFC 1321), `dricas_ua_query_params`
(9 mots jusqu'au tampon 8C472CD0), `player_sub6x02_state` (`client_id * 0x10`, 12 joueurs),
`snd_bgm_afs_index`, `snd_bgm_play_frames`, `snd_bgm_num_samples` (deux flux ADXT, boucle `< 2`
de `snd_adxt_init`), `title_press_start_emitters` (trois émetteurs). Bornes `[?]` (écart jusqu'à
l'adresse suivante citée) : `radar_player_colors`, `api_accept_slots`, `dpd_types`, `editor_list`,
`camera_screen_saved`.

## 7. Auto-contrôle : 20 globales tirées au hasard (graine 2026)

`random.Random(2026).sample` des lignes nouvelles portant `docs/135`, triées par adresse
(`build/p37-us2/verify.py`).

| Globale | Relecture | OK |
|---|---|---|
| 8C2ED1CC `str_comma_sp` `char[3]` | `", "` passé à `x509_name_append` par `x509_parse_name` | oui |
| 8C3375A0 `str_colon_75a0` `char[2]` | `":"` passé à `font_draw_string_clipped` par `TWindowPartNumber_draw` | oui |
| 8C4794B4 `boss1_dragon_pad_control` | 1 par `boss1_dragon_enable_pad_control`, 0 par `_load_assets`, testé par `_update_leader` | oui |
| 8C47FACA `camera_target_player` `u16` | accès 16 bits ; 0 par `camera_system_init`/`_release`, changé par `camera_cycle_target_player` | oui |
| 8C502EDC `dhc_dns_primary` | première adresse de l'option 6 de l'ACK (`dhc_parse_ack`), rendue par `dhc_get_domain_dns` | oui |
| 8C2ECF10 `str_addrawlinetask_dot_prs` | nom de fichier passé par `draw_line_task_load` | oui |
| 8C32123C `str_dot_dot_123c` | `gdFsChangeDir("..")` de `quest_dat_load` et `_from_file` | oui |
| 8C4EBD50 `area_items_created` | 0 par `item_system_init`, testé puis 1 par `area_create_item_objects` | oui |
| 8C4F2544 `bgm_col_hit` | 1 par `TObjBgmCol_run_task` (transition 0 ou 1), 0 par `TObjBgmColCtrl_run_task` | oui (note précisée) |
| 8C4E5DB0 `snd_bgm_archive_name` `char[32]` | `strncpy(x, snd_bgm_archive, 0x20)` ; premier octet à 0 par `snd_adxt_init` | oui |
| 8C4007A0 `str_spsd` | `"SPSD"` comparé par `ADXB_CheckSpsd` | oui |
| 8C4E92C0 `fog_blend_to` | = `fog_ctrl_transition` (mode 2 de `TFogCtrl_run_task`), mélangé par `fog_blend_ratio` | oui |
| 8C4E5D60 `snd_bgm_afs_index` `s32[2]` | `ADXT_StartAfs(handle, 0xBE, x[i])` ; deux flux | oui |
| 8C5D5438 `dte_rx_transfer` `u32[3]` | bloc rendu par `_dteSetRxBuffer` (mots 0, 1 à 0 ; mot 2 testé puis 1) | oui |
| 8C4793C8 `bm5wolf_list_head` | `dlist_push_front(node, &head, &tail)` par `TObjEneBm5Wolf_ctor` | oui |
| 8C4EB104 `boss2_tunnel_door_node_b` | = `node_a[0xC]` (+0x30) par `boss2_tunnel_reset_flags`, +8 = -ouverture | oui |
| 8C410D1C `njcnk_direct_scale_g` | multiplie `(couleur >> 8) & 0xFF` dans `njCnkDirectPolygonD8` | oui |
| 8C32523C `str_dot_dot_523c` | `gdFsChangeDir("..")` de `dp_program_locate` | oui |
| 8C2910F0 `slime_one_scale_z_min` | 2.5 : `body_scale_z = (1 - x) * t + x` | oui |
| 8C4EC760 `load_ctrl_task` | = `this` par `TLoadCtrl_create_for_mode`, testé par `_finish_for_mode` | oui |

**20/20** (seuil 18/20). Une note précisée (`bgm_col_hit`), sans changement de nom ni de type.

## 8. Impasses

- **Littéraux avec caractères de contrôle** (`"\n"` de `battle_score_add_kill` : 8 jetons,
  `"\tC4"`, `"\r\n\r\n"`, 15 adresses) : refusés par le contrôle `char[N]` ; un type `u8[N]`
  cacherait que ce sont des chaînes.
- **Kamui** : 8C5B9080..8C5B90E8 (`kmiInitNTSC/PAL/VGA`), 8C5B9190..8C5B91D0, 8C410AB0..8C410AC8,
  8C410C98..8C410CC0 : inchangé ([131] § 8).
- **IME japonais** 8C4F4200..8C4F424C et 8C501360..8C501374 (`ask_*`) : inchangé.
- **Modem** : 8C5D633E/45 (`_dp_analyzer`), 8C5D4040, 8C5D63EB.., 8C5D6DAA.. : bornes non vérifiées.
- **Données de `.data` réécrites** : marques `flash_reg` (8C345F78/7C), statiques
  `TWindowDD_WS_*` (8C341A10..8C341A8C) — l'une d'elles (8C341A7C..88) est la copie de
  `word_select_active_rect` faite par `sinit_TWindowDD_WS_Word_metrics`, mais un tableau y est
  refusé et des scalaires y seraient sans rôle propre ; table de pointeurs du Tekker.
- `camera` 8C47FAE8 : rectangle passé à `njUserClipping(2, …)` qui chevauche `camera_viewport_x`
  (8C47FAEC) déjà nommée : non nommé.
- Tables d'octets de `TAdQuestVM_run_task` (8C3458F4..8C34593D), de
  `TWindowSubCustomEquip_*` (8C292DF0), coordonnées de `window_draw_frame_quads` (8C292E08) :
  bornes non établies.
- `TObjBgmCol`/`TCameraModeDemo` : `demo_camera_fov` reçoit `frames` de `demo_camera_set_params`
  (nom repris du champ `fov` qu'il impose) ; `demo_camera_saved_b4` n'a pas de rôle plus précis
  que « mot +0xB4 sauvé ».

## Fichiers

- `symbols/globals.csv` : +376 lignes (`analysis`, `probable`, note `docs/135`), 3 lignes
  retypées ou renommées (§ 5).
- `docs/135-globals-9.md` : ce document.
- `docs/45-codegen-patterns.md` : P8.78 ajouté (vecteur local initialisé par une constante de `.data` : un seul `DAT_` dans Ghidra), avec sa ligne d'index.
- Non modifié : `symbols/types/globals.h` (aucune structure ajoutée).
- Travail non versionné : `build/p37-us2/` (outils, `game.txt`, `mods.txt`, `dt.txt`,
  `globals-orig.csv`, export `decomp-t1`, `ghidra-pristine`).
