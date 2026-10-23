# 145 — Globales, onzième lot : sphères de collision, définitions de fenêtres, sprites, noms des unités (phase 42, US2)

_2026-10-22. Tâche US2 de `specs/041-units-globals-11/`. Suite de [139](139-globals-10.md) : formats,
provenance `analysis`, contrôles et règle des dumps patchés ([84](84-newserv-patched-dumps.md),
[85](85-dumps-audit.md)) inchangés._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 4 679 | **4 975** (+296) |
| confiance des nouvelles | — | 296 `probable`, 0 `speculative` |
| lignes existantes retypées | — | 3 (bornes `[?]` de [139], § 4) |
| structures de `symbols/types/globals.h` | 43 | 43 (aucune ajoutée ; `NjsTexName`, `NjsTexList`, `NjsArgb`, `TObject` réutilisées) |
| jetons `DAT_8c…` de l'export (hors commentaires) | 3 296 (2 125 adresses) | **2 651 (1 797 adresses)** |
| accès `DAT_` couverts (base : fin de phase 24, 45 109 jetons) | 92,69 % | **94,12 %** |
| `check_globals.py` | OK | **OK** (0 erreur) |
| `data_tables.py --check` | OK | **OK** (77 tables, aucune recouverte) |
| `ApplyGlobals.java` (copie `build/ghidra-p42-2`) | — | 4 975 appliquées, 0 ignorée |
| `ExportDecomp.java` | 0 échec | **0 échec (20 009 fonctions)** |
| échantillon (graine 2026) | — | **18/20 justes au premier tirage, 2 corrigées** (§ 6) |
| `check_proofs_symbols.py` | 0 contradiction | **0 contradiction** |

Objectif : ≥ 200 globales (+296), ≥ 94 % des accès, contrôles verts, 0 échec : **atteint**.

Mesure : même méthode que [139] (`scan.py`, jetons `\bDAT_8c[0-9a-f]{6}` hors commentaires, base
45 109 jetons). Départ mesuré sur `build/decomp` (fin de phase 41) : 3 296 jetons (un de plus que
le chiffre de [139], export régénéré depuis). Cible : au plus 2 706 jetons restants (94 %).

## 1. Méthode

Outils de [139] copiés sous `build/p42-us2/` (non versionnés), chemins et constantes adaptés.
Ajouts :

- `q.py ADDR…` : jetons, fonctions, recouvrement `data-tables.csv`, globale précédente, valeurs ROM
  et `pso-ram.bin`, largeurs d'accès ; `g.sh ADDR…` : lignes distinctes de l'export qui citent l'adresse.
- `fam.py` : regroupe les `DAT_` restants par fonction appelée dont ils sont l'argument. Les familles
  les plus fournies (`njDrawSprite2D`, `TWindowBase_ctor`, `window_parts_create`,
  `entity_alloc_collision_spheres`) ont été traitées en bloc.
- `coll.py` : les 73 tables passées à `entity_alloc_collision_spheres(e, src, n)` (sphères de 0x2C
  octets, recopiées par 5 paires de mots + 1, P8.95) avec leur nombre `n`.
- `win.py` : décode chaque définition de fenêtre (0x20 octets lue par `TWindowBase_init`) et chaque
  définition de parties (en-tête `{nombre, répétitions}` puis parties de taille par type, P8.98) ;
  la taille exacte vient du `switch` de `window_parts_create`.
- `cov2.py` : estimation de la couverture depuis `game.txt` avant l'export.
- `gen.py` lit `mods.txt` pour retyper des lignes existantes (§ 4).

Règle de nommage inchangée : rôle tiré du code (écrivain, lecteur, appel), sinon pas de nom.

## 2. Familles (296)

| Famille | Nombre | Exemples |
|---|---|---|
| sphères de collision | 73 | `TOFenceAncient03_collision_spheres` `u32[8][11]`, `TBoss3VoloptP02_collision_spheres` `u32[5][11]`, `mine_trap_collision_spheres` (TOMineIcon01..04, TOMineTrap) |
| définitions de fenêtres et de parties | 81 | 37 `*_window_def` `u32[8]` (x, y, largeur, hauteur, priorité, parties en +0x14, drapeaux en +0x1C), 44 tables de parties (`TWindowSubStatusDisp_build_resist_page_parts` `u32[226]`, `symbol_chat_window_parts` `u32[254]`) |
| sprites (P8.97) | 5 | `demo_sprites`, `ad_back_sprites`, `sega_logo_sprites`, `sonic_logo_sprites` `u32[8][8]`, `title_screen_sprites` `u32[12][8]` |
| noms proposés par les unités ([138], [140], [142]) | 37 | `bgm_col_places`, `TObjBgmCol_name`, `now_loading_dir`, `ending_tex_*`/`ending_texlist_*`, `uso_tower_pos`, `df_hand_offset`, `darkfalz_captured_point_b`, `player_motion_buffers`, `quest_list_online_*_pos/_size`, `TFileServer_name`, `snd_fade_frames`/`snd_fade_range`, `npc_template`, `npc_saved_template`, `demo_texnames`, `demo_texlist`, `demo_*_fog`, `npc_player_char_file` |
| états et tables du jeu | 62 | `cm_body_eval_list` … `cm_head_part_eval_lists` `u32[7][65][2]`, `boss4_spawn_record`, `boss2_tunnel_*`, `boss2_tentacle_node_pos` `f32[12][3]`, `player_slot_data` `u8[12][640]`, `death_drop_items`, `npc_texts` `char[25][64]`, `cmode_grave_rates`, `lobby_ball_param_table` `u32[10][21]`, `fog_editor_button_masks` |
| bibliothèques (ADX, cvFs, VMS, pad, Kamui/Ninja, TCP/PPP, SSL) | 38 | `adxf_ldpt_buf`, `cvfs_devices` `u32[32][4]`, `vmsfs_drive_work` `u8[8][76]`, `vmsfs_file_handles` `u8[8][72]`, `pd_trigger1_latched` `u8[24]`, `os_buffers` `u32[5][39]`, `tcp_api_send_waits` `u32[8][3]`, `vs_ppp_context`, `ssl_ca_cert_buf` `u8[1024]`, `kmi_vertex_isp_tsp` |

Par type : 252 tableaux, 15 `u32`, 8 `f32`, 8 `void *`, 4 `NjsTexList`, 3 `s32`, 2 `u8 *`, 2 `NjsArgb`,
1 `u8`, 1 `u16 *`.

Noms des unités non appliqués : `bgm_col_names` 8C330790, `area_gsl_file_names` 8C32F8B4,
`select_bgm_archives` 8C328E98 et `snd_jingle_names` 8C3168D8 sont dans `data-tables.csv` (jamais
ajoutés) ; `gsl_name` 8C4F0364, `snd_bgm_names` 8C4E5D90 et `gsl_index` 8C4ED360 sont des `.data`
réécrites à l'exécution (règle de [139] § 7) ; `random_enemy_types`, `demo_texture_files`, tables
d'objets des PNJ, `unit_name_tables`, `snd_bgm_partition_buf`, 8C325CD0 : borne non établie.

## 3. Contraintes de `check_globals.py` rencontrées

| Globale | Erreur | Correction |
|---|---|---|
| `str_newline_304F` (« \n ») | `char[2]` : pas une chaîne d'un caractère imprimable | `u8[2]` |
| `target_marker_model`, `custom_enemy_model` | `NjsCnkObject` inconnu (`sdk.h` hors en-têtes du contrôle) | `u32[13]` (0x34 octets) |
| `nj_user_clip_min`/`_max` `f32[2]` | `.data` réécrit à l'exécution (15 et 23 dumps) | scalaires `nj_user_clip_x0`, `nj_user_clip_x1` |
| `nj_cnk_simple_vertex_func` `void *` | valeur 1 hors de la RAM dans 21 dumps | `u32` |
| 8C527ECC (`lobby_ball_params`) | accès de 16 bits ; chevauche `lobby_ball_bounce_restitution` | retirée (impasse) ; la table source `lobby_ball_param_table` est gardée |
| `cvfs_err_func` `void *[2]`, `camera_user_clip_rect` `f32[4]`, `ssl_memfiles` | chevauchent des globales existantes (`gen.py`) | `cvfs_err_obj` `u32`, `camera_user_clip_x0` `f32` ; 8C5178A0 retirée (§ 7) |
| `cvfs_device_names` 8C55D824 | chevauche `cvfs_default_device` | base réelle 8C55D820 : `cvfs_devices` `u32[32][4]` ({table, nom de 12 octets}) |
| `pp_pap_reply_msg` `u8[256]` | chevauche `slhc_decode_hdr` | `u8[74]` (écart) |

## 4. Bornes

Établies : boucles (`cm_*_eval_lists` < 5, < 7, < 0x41 ; `boss2_common_models` < 7 ;
`derolle_joint_*` < 10 ; `boss2_tentacle_*` < 0xC ; `volopt_p02_pillar_timers` < 3 ; `cvfs_devices`
< 0x20 ; `npc_texts` `i < 0x19` ; `item_name_buffers` != 2 ; `monitor_machine_tex_ids` < 2),
arguments (`entity_alloc_collision_spheres` n, `__construct_array` 9 × 0x1C et 8 × 8), parcours
jusqu'à une globale nommée (`os_buffers` 5 × 0x9C jusqu'à `os_critical_saved`, `vmsfs_*` 8 × 0x4C et
8 × 0x48), égalité de taille (`player_motion_buffers` 12 × 0x1000 finit exactement à
`player_slot_data`, qui finit à 8C43B880 avec 12 × 0x280), décodage (`*_window_parts`), contenu
(`boss2_tunnel_flash_frames` terminé par -1 ; `boss2_tunnel_colors` 8 × 0x10).

Bornes `[?]` (écart, non prouvé) : `tcp_socket_table` `void *[8]`, `award_item_text_ids` `u32[8]`,
`db_print_buffer` `char[256]`, `access_key_string` `char[64]`, `serial_number_string` `char[64]`,
`pp_pap_reply_msg` `u8[74]`, `ssl_ca_cert` `u8[876]`, `adxf_ldpt_buf` `u8[8296]`,
`vs_ppp_context`/`vs_tcpip_context` `u32[20]` (= `vs_main_context` `u8[80]`), `npc_base_stats`
`u32[9]`, `npc_variant_params` `f32[7]`.

Bornes `[?]` de [139] : 3 confirmées ou corrigées. `eor_task_root`, `vsync_task_root` et
`dialing_task_root` sont des `TObject` statiques (`TObject_ctor(&x, 0)` puis
`__register_global_object(x, TObject_dtor)` dans `sinit_main_task` 8C28D4A4 et
`sinit_TAdDialing_global_object`) : retypées `TObject` (0x20 octets ; avant `u32[8]` confirmé,
`u32[10]` et `u32[11]` corrigés). `heap_monitor_object` (`THeapMonitor`, vtable en +0x18) : taille
de la classe inconnue, inchangé. Les 17 autres ne sont pas revues.

## 5. Patterns versés dans docs/45

- **P8.97** : éléments d'un tableau de structures à indice constant (`mov.l B,r4 ; add #k,r4`) :
  Ghidra crée un `DAT_` par élément ; typer la base les couvre tous (sprites, sphères, `npc_texts`).
- **P8.98** : définition de longueur variable lue par un `switch` qui avance d'une taille par type :
  la borne se calcule en rejouant le `switch` sur la ROM (définitions de parties de fenêtre).

## 6. Auto-contrôle : 20 globales tirées au hasard (graine 2026)

`random.Random(2026).sample` des lignes nouvelles portant `docs/145`, triées par adresse
(`build/p42-us2/verify.py`).

| Globale | Relecture | OK |
|---|---|---|
| 8C318298 `npc_texts` | `npc_text_set` borne `i < 0x19` : 25 × 0x40, pas 4 ; &x[18] et &x[21] cités à part | **type corrigé** `char[4][64]` → `char[25][64]` |
| 8C337CF4 `TWindowComCard_window_parts` `u32[44]` | pointée en +0x14 par la définition 8C337DA4 ; 6 parties décodées | oui |
| 8C4EAD2C `boss2_tentacle_node_objects` | `= boss2_tentacle_nodes[i][7]`, boucle < 0xC | oui |
| 8C4F2D90 `boss4_spawn_record` | 8 paires copiées depuis l'enregistrement dans le ctor | oui |
| 8C3164E8 `mine_trap_collision_spheres` | n = 1 dans les 5 ctor | oui |
| 8C3267FC `TWindowSubStatusDisp_build_battle_page_parts` | 16 parties, 114 mots | oui |
| 8C576EBA `pd_trigger2_latched` `u8[24]` | `(&x)[device]` ; écart de 0x18 avec 8C576EA2 | oui |
| 8C3459EC `TWindowSubMagPhoton_window_parts` | 5 parties, 62 mots | oui |
| 8C5B9794 `arp_queue_buffer_busy` | 1 par `arp_alloc_queue_buffer`, 0 par `_free_` et `ARP_Init` | oui |
| 8C54ADEC `adxf_ldpt_afs_header` | `memcmp(x, "AFS", 3)`, nombre en +4 | oui |
| 8C47FC04 `particle_editor_select_mode` | 0 ou 1, testé et remis à 0 | oui |
| 8C34BF4C `battle_result_window_parts` | 19 parties, 140 mots | oui |
| 8C32893C `TOCtrlDubchik_collision_spheres` | n = 1 | oui |
| 8C290000 `defense_status_flash_color` | `TLightFlash_ctor(…, (NjsArgb *)&x, …)` | oui |
| 8C31500C `TOMonumentAncient02_collision_spheres` | n = 1 | oui |
| 8C316A60 `rader_map_alpha_max` | plafond de l'alpha (+0.08 par image) | oui |
| 8C3355C4 `TWindowHelpItem_show_resist_lines_parts` | 7 parties, 31 mots | oui |
| 8C3162F8 `TWindowLockOn_build_enemy_parts` | 7 parties, 71 mots | oui |
| 8C40C158 `cvfs_err_obj` | la note disait « &cvfs_err_func passé » : c'est l'adresse de x qui est chargée | **note corrigée** |
| 8C292F20 `TObjQuestColALock_collision_spheres` | n = 1 | oui |

**18/20** justes au premier tirage (seuil 18/20 atteint), 2 corrigées (une borne, une note). La
classe d'erreur « borne d'un tableau de textes » a été relue sur les autres tampons de texte
(`online_idle_text` 0x80 par `TWindowMessage_set_text`, autres bornes laissées en `[?]`, § 4).

## 7. Impasses

- **Vtables anonymes** 8C27DD44 (lecteur AFS), 8C271578, 8C27156C, 8C27B6E4 (sous-objet inventaire
  de `TPlyItem`) : absentes de `vtables.csv`, nombre de méthodes non établi ; non nommées.
- **`ssl_memfiles`** : la table de 16 descripteurs de 0x10 octets commence en 8C5178A0 (drapeau en
  +0, `ssl_memfile_init` jusqu'à `sha1_a`), la ligne existante commence en 8C5178A8 `u32[15][4]`.
  Décalage de 8 octets à corriger par l'agent principal (renommage d'adresse hors de `gen.py`).
- **8C527ECC** : premier champ (gravité) des paramètres de la balle du salon ; les champs suivants
  sont déjà nommés un à un et le profil voit des accès de 16 bits : non nommé.
- **Chaînes vides et `.data` réécrites** : 8C3252D9 et 8C3253CC (nom de jeu VMU copié sur 16
  octets depuis une chaîne vide), 8C324BD7, 8C32464F, `gsl_name`, `snd_bgm_names` : inchangé ([139]).
- **Kamui** : 8C5B90E4, 8C5B908C/84/88, 8C5B91B8..D0, 8C5B9014, 8C5B9270, 8C5B9080, 8C410824/28,
  8C4107E8 : inchangé. **Modem** (8C51532C, 8C515362/65, 8C410F49/4A, `dl_*` 8C5D1A20) : inchangé.
- 8C58D7A0 (surface de texture de `njInitPrint`) : taille de `KMSURFACEDESC` non établie.
- Tables sans borne : `TPhotonMagicSquare` 8C321158, `TObjDoor` 8C30AB7C, `TWindowDD` 8C341860,
  `window_draw_frame_quads` 8C292E08, segments du tunnel 8C320EE4/8C320EFC, `TLensFlare` 8C2FBB0C :
  inchangé.
- Données écrites seulement à 0 (8C4809DC, 8C428D4C) : rôle inconnu.

## Fichiers

- `symbols/globals.csv` : +296 lignes (`analysis`, `probable`, note `docs/145`) ; 3 lignes retypées.
- `docs/45-codegen-patterns.md` : P8.97, P8.98 (+2 lignes d'index).
- `docs/145-globals-11.md` : ce document.
- Non modifié : `symbols/types/globals.h`.
- Travail non versionné : `build/p42-us2/` (outils, `game.txt`, `mods.txt`, `skip.txt`,
  `globals-orig.csv`, exports `decomp-t1`, `decomp-t2`, `ghidra-pristine`).
