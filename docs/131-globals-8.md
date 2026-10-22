# 131 — Globales, huitième lot : blocs statiques des bibliothèques, cutscenes, tables de quêtes, impasse 8C47A594 (phase 35, US2)

_2026-10-22. Tâche T003 de `specs/034-units-globals-8/tasks.md` (SC-002). Suite de
[127](127-globals-7.md) : formats, provenance `analysis`, contrôles et règle des dumps patchés
([84](84-newserv-patched-dumps.md), [85](85-dumps-audit.md)) inchangés._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 3 591 | **4 041** (+450) |
| confiance des nouvelles | — | 450 `probable`, 0 `speculative` |
| lignes existantes retypées | — | 3 (§ 5) |
| structures de `symbols/types/globals.h` | 43 | 43 (aucune ajoutée) |
| jetons `DAT_8c…` de l'export (hors commentaires) | 7 681 (3 794 adresses) | **5 597 (2 849 adresses)** |
| accès `DAT_` couverts (base : fin de phase 24, 45 109 jetons) | 83,0 % | **87,6 % (39 512 jetons)** |
| `check_globals.py` | OK | **OK** (0 erreur) |
| `data_tables.py --check` | OK | **OK** (77 tables, aucune recouverte) |
| `ApplyGlobals.java` (copie `build/ghidra-p35-2`) | — | 4 041 appliquées, 0 ignorée |
| `ExportDecomp.java` | 0 échec | **0 échec (20 009 fonctions)** |
| échantillon (graine 2026) | — | **20/20** après correction d'une borne (19/20 au premier tirage, § 7) |
| `check_proofs_symbols.py` | 0 ouverte | **0 contradiction** |

SC-002 : +450 globales (≥ 250), 87,6 % (39 512 jetons) des accès (≥ 87 %), deux contrôles verts, 0 échec : **atteint**.

Mesure : même méthode que [127] (`scan.py`, jetons `\bDAT_8c[0-9a-f]{6}` hors commentaires, base
45 109 jetons). Départ : `build/decomp` (fin de phase 34), 7 681 jetons, identique à la fin de
[127]. Passage intermédiaire `decomp-t1` (3 987 globales) : 5 812 jetons, 87,12 %, conforme à
l'estimation de `cov.py` (87,12 %). Passage final `decomp-t2` (4 041 globales) : 5 597 jetons, 87,59 % (estimation 87,59 %).

## 1. Méthode

Outils de [127] copiés sous `build/p35-us2/` (non versionnés), chemins, phase et document adaptés
(`gen.py`, `scan.py`, `profile.py`, `cdos.py`, `free.py`, `fn.sh`, `cov.py`, `verify.py`,
`apply.sh`). Ajouts et corrections :

- `dt.py` : étendues de `symbols/data-tables.csv` (via `tools/data_tables.py`, types et tailles du
  dépôt) dans `dt.txt` ; `gen.py` refuse toute ligne qui recouvre une table (règle de la phase 33).
  Aucune ligne refusée : les grappes travaillées n'en touchent aucune.
- `csum.py` : résumé des grappes de jetons restants (étendue, jetons, fonctions).
- `gen.py`, bornes `[?]` : la borne automatique est l'écart jusqu'à la prochaine adresse **citée
  comme littéral**. La version de [127] comptait aussi les accès `littéral + décalage` du profil :
  un champ intérieur coupait la table (§ 7). Corrigé ; seules les tables `qop_ba_*` en
  dépendaient (bornes désormais explicites).
- `mods.txt` : trois lignes existantes retypées (§ 5).

Choix des cibles : grappes de jetons restants triées par poids, une fiche par grappe (`cdos.py`),
lecture des fonctions qui écrivent ou bornent. Règle de nommage inchangée : rôle tiré du code
(écrivain, lecteur, appel), sinon pas de nom.

## 2. Types

Aucune structure ajoutée à `symbols/types/globals.h`. Les blocs statiques sont typés en tableaux
sur leur étendue exacte (§ 6). `NjsTexName` (déjà dans `globals.h`) type deux noms de textures
et les 13 noms de l'écran titre ; `TBinModel *` type le modèle du Dark Gunner.

Contraintes de `check_globals.py` rencontrées en route :

| Globale | Erreur | Correction |
|---|---|---|
| `flash_reg_data` `u32[8]` (8C345F78) | tableau de `.data` réécrit à l'exécution | trois `u32` `flash_reg_mt/_s1/_s2_value` ; marques 8C345F78/7C laissées (lectures 16 bits et écritures 32 bits) |
| `njcnk_easy/simple_material_diffuse` `f32[4]` | idem | huit `f32` `njcnk_*_diffuse_a/r/g/b` |
| `arp_send_buff` retypé `u8[28]` | la note cite une valeur 16 bits d'un dump | `u16[14]` |
| `scc_tx_prio_buf`, `tcp_recv_slots` | contenu non nul seulement dans des dumps patchés | marque `dumps-patched` dans la note ; nom tiré du code seul |
| `lobby_ball_gravity` (8C527ECC) | lectures 16 bits par `TAreaClock_run_task` | ligne retirée |
| `v25ter_output_mode` | trois accès 8 bits | `u8` |

## 3. Familles (450)

| Famille | Nombre | Exemples |
|---|---|---|
| ennemis, boss, cutscenes, joueurs (`.data` et `.bss`) | 158 | `boss2_tentacle_nodes` `u32[14][13]`, `boss4_type1_*` (24), `boss4_type3_anim_table` `u32[10][5]`, `panbara_*` (11), `df_demo0..5_*`, `boss1_dragon_camera_*`, `volopt_p02_*`, `player_motion_ids_a` `s16[7][15]` et `_b` `s16[12][15]` |
| jeu : interface, lobby, quêtes, objets | 163 | `particle_editor_field_descs` `u32[382]`, `title_sprites` `u32[15][8]`, `title_screen_texnames` `NjsTexName[13]`, `lobby_players_data` `u8[12][1084]`, `cmode_player_records` `u32[4][41]`, `qop_ba_*_values` (14), `quest_download_*_entry`, `vm_quest_*_entry`, `hot_eye_line_*` |
| modem, PPP, TCP/IP, DNS, DHCP | 41 | `dns_slots` `u8[8][3108]`, `mdm_scif_*`, `mdm_open_params`, `line_mon_flags` `u8[6]`, `scc_msr_events` `u8[4][8]`, `ppp_info_block` `u32[18]`, `tcp_send_slots`, `tcp_recv_slots`, `lan_*` |
| Ninja, Kamui, Shinobi, VSync | 50 | `bu_pending_mount_mask`, `bu_pending_remove_mask`, `kd_*_count`, `syfbr_switch_ctx`, `syintchk_dump_regs`, `nj_loadtexreq_*`, `kmtex_vq_table_a..f`, `njcnk_*` |
| Sofdec, MPV, SSL et heure | 18 | `mwply_sfd_err_codes` `s32[16]`, `mwply_sfd_work_sizes`, `mpvlib_work_state`, `wave_localtime_tm` `u32[9]`, `wave_gmtime_tm`, `ssl_heap_*` |
| lumières, brouillard, son du jeu, polices | 20 | `light_direction`, `light_cnk_*`, `fog_params`, `snd_system_state`, `font_texinfo`, `bios_font_*` |

Par type : 278 tableaux, 63 pointeurs, 55 `u32`, 35 `f32`, 11 `s32`, 5 `u8`, 2 `NjsTexName`
(dont un tableau), 1 `u16`.

## 4. Contrôles

`tools/check_globals.py` :

```
[2] globals.csv: 4041 globales (certain 52, probable 3989, speculative 0), 0 erreurs de format
[3b] relations entre globales: 2505 verifications, 0 erreurs
check_globals: OK (0 erreurs)
```

`python3 -I tools/data_tables.py --check` : `data_tables --check: OK` (77 tables, aucune
globale dans leur étendue).

Pipeline (`build/p35-us2/apply.sh t2`) : `ApplyGlobals: 4041 appliques {certain=52, probable=3989}, 0 ignores` ; types : 453 créés ; `ExportDecomp: 20009 decompiled, 0 failed, 54 files`.

`check_proofs_symbols.py` : 0 contradiction, 0 ouverte.

## 5. Lignes existantes retypées et impasse 8C47A594

| Adresse | Avant | Après | Indice |
|---|---|---|---|
| 8C47A590 | `dark_gunner_assets` `u32[2]` | `dark_gunner_assets` `f32` | la preuve `TObjEneDarkGunnerBeam.cpp` déclare `extern float dark_gunner_assets` (vitesse `fparam[3]`) ; le nom est gardé |
| 8C5152E4 | `mdmDcb` `u8` | `mdmDcb` `u8[12]` | `mdmOpen` remplit 12 octets jusqu'à 8C5152F0 (2, 3, 0x33 en +1, +2, +6), même disposition que l'état série de `mdm_scif_init` (8C515330, 12 octets avant `mdm_scif_opened`) |
| 8C5B976C | `arp_send_buff` `u16` | `arp_send_buff` `u16[14]` | paquet ARP de 0x1C rempli champ par champ par `arp_send_request` (type 0x800 en +2, longueurs en +4 et +5, opération en +6, adresses ensuite) |

**Impasse 8C47A594 tranchée.** `TObjEneDarkGunner_load_assets` alloue 0x440 octets
(`syMalloc_wrap`), y charge `bm_ene_darkgunner.bml` (`TBinModel_load_bml`) et range le pointeur en
8C47A594 ; `TObjEneDarkGunner_release_assets` le libère ; `ene_eff_hamon_init_textures` lit
l'entrée 3 (+0x38, +0x3C). Nouvelle ligne `TObjEneDarkGunner_model` `TBinModel *`. Le nom local
`boss1_eff_model` de `TEneEffHamon.cpp` décrit l'usage par l'onde, pas le fichier chargé : il n'est
pas repris. `check_proofs_symbols.py` reste à 0 contradiction.

## 6. Bornes des tableaux (relues avant le tirage)

Chaque borne vient d'une boucle, d'une adresse de fin dans le code, d'une taille de `memset`, de la
globale suivante, ou (bornes `[?]`) de l'adresse suivante citée comme littéral. Exemples :
`boss2_tentacle_nodes` (boucles `< 0xC` et `< 0xE`, fin 8C4EAC84), `photon_effect_list` (32 × 3
mots jusqu'à `photon_effect_count`), `photon_chain_slots` (boucles `< 4`, 9 mots, fin
`pm_mdl_model`), `dns_slots` (boucle `< 8`, pas 0x612 demi-mots), `cmode_rank_entries` (`a <= 2`,
fin 8C346E53 dans `cmode_set_rank`), `cmode_player_records` (`b < 4`, fin `cmode_time_records`),
`lobby_players_data` (12 × 0x43C jusqu'à 8C42C7DC), `player_spawn_points` (12 × 0x14 jusqu'à
`player_array`), `offline_char_inventory_items` (boucle `< 0x1E`), `hot_eye_line_*` (boucles
`< 0xC`), `boss4_type3_anim_table` (10 lignes avant la table pointée en 8C333578),
`particle_editor_field_descs` (dernier descripteur en 8C30FF1C, chaîne `particleentry.dat` en
8C30FF44), `player_motion_ids_a/_b` (lignes de 15 numéros, `attack_power_table` et zéros en
8C2F2F98), `quest_download_*_entry` et `vm_quest_*_entry` (`memset` 0x3C moins la taille et le
tampon déjà nommés), `qop_ba_*_values` (`v < N` de chaque `qop_F8xx`), cutscenes (`< 5`, `< 6`,
`< 3`, `< 8`), tables de la cité (`< 5`, `< 10`).

## 7. Auto-contrôle : 20 globales tirées au hasard (graine 2026)

`random.Random(2026).sample` des lignes `analysis` portant `docs/131`, triées par adresse
(`build/p35-us2/verify.py`).

| Globale | Relecture | OK |
|---|---|---|
| 8C292C38 `luker_menu_text_ids` `s32[16]` | indice `telepipe_floor` (> 0) de `language_text[0xB]` dans `TObjLuker_run_task` ; valeurs 6..15 puis 6 | oui (borne : 16 étages, écart jusqu'au littéral suivant) |
| 8C343A34 `df_demo4_motion_ids_a` `s32[2]` | boucle `< 2` de `TObjDFDemo4_ctor` | oui |
| 8C4794E4 `item_scene_instance` | `this` rangé par `item_scene_init`, remis par `item_scene_release` | oui |
| 8C47A594 `TObjEneDarkGunner_model` | `bm_ene_darkgunner.bml` chargé, libéré, entrée 3 lue (§ 5) | oui |
| 8C4ECD90 `shop_tool_list_valid` | 1 par `shop_generate_tool_list`, 0 par `shop_params_init`, `_release`, `_update_from_player` | oui |
| 8C58D7CC `njprint_saved_ctx_e6` | `_nj_context_[0xE6]` copié par `njInitPrint`, relu dans le sommet de `njPrint*` | oui |
| 8C291B2C `qop_ba_respawn_mode_values` `u32[3]` | `v < 3` dans `qop_F818_ba_set_respawn` | **non au premier tirage** (`u32[2]`), corrigé |
| 8C30CC0C `cm_main_menu_frame_pos2` | position du sprite 0x2B de `TObjCMMainMenu_draw_frame_sprites` | oui |
| 8C4EA96C `afs_load_lock` | testé puis 1 par `_acquire`, 0 par `_release` | oui |
| 8C4EB4E8 `volopt_p02_node39` | `object_tree_get_node(., 0x39)` | oui |
| 8C4809AC `dimedian_motion_points_a` | créée par `_load_assets`, lue par `_update_attack_trace`, détruite par `_release_assets` | oui |
| 8C428D80 `light_direction` `f32[3]` | x, y, z écrits par `lights_setup_from_params` | oui |
| 8C5280B0 `battle_announce_text` `char[256]` | cible du `sprintf` de `TPlayerBattleCtrl_state_announce` | oui (borne : plafond, 0x110 octets libres) |
| 8C4E8DE0 `motion_point_fill_state` `u32[5]` | trois compteurs à 0 et deux mots de `a`, avant `motion_point_index` | oui |
| 8C480728 `dubchik_motion_points` `u32[5]` | cinq tables créées par `TObjEneDubchik_load_assets` | oui |
| 8C57BCF0 `bu_pending_mount_mask` | bit posé si le lecteur apparaît occupé, `buConnect`/`buMount` différé puis bit effacé | oui |
| 8C516DB0 `sin_board_texlist` `u32[2]` | `{&texname, 1}` de `quest_load_vmu_pvr_file` | oui |
| 8C527F80 `hot_eye_line_counts` `s32[12]` | boucles `< 0xC`, incrément par `hot_eye_line_record_target` | oui |
| 8C527F2C `lobby_ball_sync_angle` | `cmd->angle` du paquet 6x79 | oui |
| 8C4784C0 `bios_font_texture_buffer` | `__nwa(0x800)` de `bios_font_texture_create`, libéré par `_release` | oui |

**19/20 au premier tirage, 20/20 après correction** (seuil 18/20). L'erreur venait de l'outil
(§ 1) : la borne automatique s'arrêtait sur un accès `littéral + 8`. Les quatre tables touchées
(`qop_ba_tech_disk_mode_values`, `_respawn_mode_values`, `_replace_char_values`,
`_forbid_scape_dolls_values`) ont reçu la borne de leur `if (v < N)` ; les autres bornes `[?]`
sont restées identiques après correction de l'outil.

## 8. Impasses

- **Saisie de mots** (8C2ECA28..8C2ECC88, environ 168 jetons) et statiques de
  `TWindowDD_WS_*` (8C341A10..8C341A8C, écrites par `sinit_*` dans un `.data` contrôlé) : rôle de
  chaque nombre toujours non établi.
- **Kamui** : 8C5B8FF0..8C5B90E8, 8C5B9190..8C5B91D0, 8C410AB0..8C410CC0 (mises en page de VRAM
  et compteurs de rendu à un seul écrivain).
- **Modem** : 8C51532C (lectures 8 bits, écriture 32 bits), 8C515362/65, octets d'état de
  `_dp_analyzer` (8C5D633E, 8C5D6345) et de `_vxd_dte_*` (8C5D4040), tables `_dp_*` de
  8C407258..8C4073BC : bornes non vérifiées.
- **Sofdec** : 8C560ECC, 8C560ED0, 8C40B720 ; IME japonais (8C4F4200..8C4F424C) inchangé.
- **Données de `.data` écrites à l'exécution** : marques de `flash_reg` (8C345F78/7C), lumières
  de `njCnkEasyPlist` (8C410FC0), table de pointeurs du Tekker (8C329170..8C329204) : un tableau y
  est refusé par le contrôle (« donnée différente de la baserom »), des scalaires y seraient de
  largeur mixte ou sans rôle distinct.
- `lobby_ball_gravity` (8C527ECC) : lu en 16 bits par `TAreaClock_run_task` ; nature non tranchée.

## Fichiers

- `symbols/globals.csv` : +450 lignes (`analysis`, `probable`, note `docs/131`), 3 lignes retypées.
- `docs/131-globals-8.md` : ce document.
- Non modifiés : `symbols/types/globals.h`, `docs/45-codegen-patterns.md` (aucun pattern de code
  nouveau : les blocs statiques relèvent de P8.66 et les gardes de P4.17).
- Travail non versionné : `build/p35-us2/` (outils, `game.txt`, `mods.txt`, `dt.txt`,
  `globals-orig.csv`, exports `decomp-t1` et `decomp-t2`, `ghidra-pristine`).
