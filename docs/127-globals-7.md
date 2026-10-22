# 127 — Globales, septième lot : statiques des bibliothèques, ennemis, rectangles, noms des preuves (phase 33, US2)

_2026-10-22. Tâche T003 de `specs/032-units-globals-7/tasks.md` (SC-002). Suite de
[123](123-globals-6.md) : formats, provenance `analysis`, contrôles et règle des dumps patchés
([84](84-newserv-patched-dumps.md), [85](85-dumps-audit.md)) inchangés._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 2 749 | **3 592** (+843) |
| — dont `analysis` | 1 440 | 2 283 (+843) |
| confiance des nouvelles | — | 843 `probable`, 0 `speculative` |
| lignes existantes retypées ou renommées | — | 0 |
| structures de `symbols/types/globals.h` | 43 | 43 (aucune ajoutée) |
| jetons `DAT_8c…` de l'export (hors commentaires) | 10 734 (4 831 adresses) | **7 681 (3 794 adresses)** |
| accès `DAT_` couverts (base : fin de phase 24, 45 109 jetons) | 76,2 % | **83,0 % (37 428 jetons)** |
| `check_globals.py` | OK | **OK** (0 erreur) |
| `ApplyGlobals.java` (copie `build/ghidra-p33-2`) | — | 3 592 appliquées, 0 ignorée |
| `ExportDecomp.java` | 0 échec | **0 échec (20 009 fonctions)** |
| échantillon (graine 2026) | — | **20/20** |
| `check_proofs_symbols.py` | 0 ouverte | **0 contradiction** |

SC-002 : +843 globales (≥ 250), 83,0 % (37 428 jetons) des accès (≥ 82 %), contrôle vert, 0 échec : **atteint**.

Mesure : même méthode que [113], [117] et [123] (`scan.py`, jetons `\bDAT_8c[0-9a-f]{6}` hors
commentaires, base 45 109 jetons). Départ : `build/decomp` (fin de phase 32), 10 734 jetons, comme la
fin de [123] (10 752) à 18 jetons près. Restant mesuré sur l'export complet de la copie après
`ApplyGlobals.java` (`build/p33-us2/decomp-t2`). Un premier passage (`decomp-t1`, 3 591 globales,
sans les deux tables de techniques ni les renommages du § 5) donnait 7 700 jetons, 82,93 %.

## 1. Méthode

Outils de [123] copiés sous `build/p33-us2/` (non versionnés), chemins et numéros de phase adaptés
(`gen.py`, `scan.py`, `profile.py`, `idx.py`, `cx.py`, `est.py`, `cov.py`, `verify.py`, `apply.sh`,
`hdr_globals.py`, `sdksec.py`). Ajouts :

- `cdos.py` : fiche par grappe d'adresses restantes (valeur de `pso-ram.bin`, écart à la baserom,
  largeurs d'accès, fonctions, premières lignes) ;
- `fn.sh` : corps d'une fonction de l'export ;
- `free.py` : adresse libre ou couverte (globale existante ou ligne de `game.txt`), globale suivante ;
- `bp.py` : boucles `battle_param_get_*` des `load_assets` (tables d'indices en `.data` et pointeurs
  en `.bss`) ;
- `winrect.py` : constantes `{x y}` passées par adresse aux constructeurs de fenêtres (une fonction,
  au plus 3 jetons, deux flottants dans [-1000, 1000], 8 octets libres avant l'adresse suivante) ;
- `sdcmd.py` : paquets de commande de `sdHostCmdSet` (0x18 octets, aucune autre fonction dans
  l'étendue) ;
- `proofnames.py` : `extern … ; // 8Cxxxxxx` des preuves (`tests/mwshc`, lecture seule) pour les
  adresses absentes de `globals.csv`, un seul nom local par adresse, nom non générique (`g_`,
  suffixe d'adresse exclus), type C simple converti (`long` → `s32`, `float` → `f32`, pointeur →
  `void *`, tableaux à borne explicite) ; la note reçoit les fonctions qui chargent l'adresse
  (pool, `profile.json`) comme ancre de code.

`sdksec.py` ne donne plus rien : tous les symboles des sections BSG/DSG du SDK placées à l'octet
sont dans `globals.csv` ; le reste du SDK est fait de statiques sans symbole (P1.15).

Choix des cibles : par grappe de jetons restants, puis trois veines mécaniques.

1. **Statiques des bibliothèques** (environ 250 lignes) : Kamui 2 (champs restants de la zone de
   `kmiDeviceExtension`, files DMA vers le TA, pool de 1 024 descripteurs de surface et de 4 096
   entrées `texsubs`), Ninja (direct, 2D, relief), pile TCP/IP (ARP, routes, réassemblage, en-têtes
   IP et Ethernet, table de 11 fonctions du pilote de paquets), PPP (générateur, FCS, statistiques),
   DHCP, modem (DCE, HDLC logiciel, V.14, data pump, cadence, liste noire de 40 entrées, osif),
   Shinobi (`syExtChk`), son (paquets `sdHostCmdSet`), Sofdec, GD-FS, port série de débogage.
2. **Ennemis et objets du jeu** (environ 150 lignes) : tables d'indices et pointeurs de paramètres
   de bataille (Lappy, Bm3FlyNest, Wolf, Dragon, Dark Gunner, Chaos Sorcerer, Dubchik, Berura,
   Shinowa, Bal Claw, Vol Opt, De Rol Le), points de capture et tables de points de mouvement,
   Vol Opt, De Rol Le (couloirs, 11 nœuds `NJS_CNK_OBJECT`), mode challenge, création de personnage.
3. **Rectangles de fenêtres** : 121 constantes `{x y}` en `.data` (positions et tailles passées à
   `TWindowMessage_create`, `TWindowMenu_create_with_label`…).
4. **Noms locaux des preuves** : 287 lignes (veine nouvelle) ; s'y ajoutent les noms de [122] § 3 et
   [124] § 3 vérifiés au code (§ 5).

## 2. Types

Aucune structure ajoutée à `symbols/types/globals.h`. Les statiques composites sont typées en
tableaux de mots ou d'octets sur leur étendue exacte (bornes du § 6) : `u32[6]` pour les paquets
de commande du son (P8.66), `u8[19][32]` pour la table ARP, `u32[11][13]` pour les 11
`NJS_CNK_OBJECT` de De Rol Le (`NjsCnkObject` de `sdk.h` est refusé par `check_globals.py`, qui ne
lit que `base.h`, `objects.h` et `globals.h`), `u16[4096][12]` et `u32[1024][19]` pour les pools de
Kamui. `NjsTexName[2]` (déjà dans `globals.h`) type les noms de textures de Rafoie.

Corrections imposées par `check_globals.py` en route :

| Globale | Erreur | Correction |
|---|---|---|
| `cmode_rank_title` | `char[12]` en `.data` contrôlé comme chaîne constante | `u8[12]` (chaîne chiffrée écrite à l'exécution) |
| `syextchk_sync_dev_present` | tableau de scalaires en `.data` différent de la baserom | trois `s32` (`syextchk_sync_dev1..3_present`) |
| `dhc_*_callback` | valeurs 2 et 3 hors de la RAM | `u32` `dhc_*_saved_state` : copie de la globale d'état `dhc_callback` |
| `sora_model` | `TBinModel *` refusé (drapeaux 0x401) | `void *` |
| `ppp_error_code` | lecture 16 bits (`+0x12` de l'état rendu) d'un mot écrit en 32 bits | ligne retirée (impasse) |
| `nano_drago_beam_speed`, `nano_drago_laser_accel`, `gyaranzo_missile_homing` | note sans ancre de code | fonctions du pool ajoutées aux notes des noms de preuves |

## 3. Familles (843)

| Famille | Nombre | Exemples |
|---|---|---|
| noms locaux des preuves (et deux tables de techniques) | 289 | `vmu_lcd_bitmaps` `u8[5][192]`, `balclaw_nodes` `void *[4][11]`, `tech_bonus_battle` `f32[19]`, `byte_unshuffle_table` `u8[256]`, `photon_*_strip`, `volopt_pillar_*`, `shop_items`, `lazer_colors` |
| rectangles et paquets | 133 | `TWindowSubComCard_create_top_menu_win_pos`, `member_check_pos`, `shortcut_list_params`, `sd_shot_stop_cmd` `u32[6]` |
| modem | 78 | `com_pc_lcr`, `hdlc_rx_ones_count`, `v14_tx_stop_count`, `bl_entries` `u8[40][60]`, `dp_dsp_id_words`, `osif_10ms_count`, `roc_cc_tone_detector_data` `u16[42][15]` |
| ennemis, boss et objets du jeu (boutiques, scène, écrans) | 146 | `TObjEneBm5Wolf_bp_stats` `BattleParamStats *[2]`, `TBoss1Dragon_bp_attack_ids` `u32[5]`, `derolle_lane_points` `f32[4][3]`, `derolle_tentacle_nodes`, `volopt_floor_players`, `gyaranzo_missile_lifetime` |
| Kamui, Ninja, Shinobi | 62 | `kmi_display_center_x`, `kmi_ta_bank_addrs` `u32[2][4]`, `kmi_dma_queues` `u32[2][8][8]`, `kmi_surface_pool`, `njdirect_clip_param` `f32[8]`, `njdrawline2d_color_verts` `u32[2][8]`, `syextchk_modem_kind` |
| TCP/IP, PPP, DHCP, port série | 74 | `arp_table`, `ip_route_table` `u32[32][7]`, `ip_send_header` `u8[20]`, `pd_driver_funcs` `void *[11]`, `ppp_recv_fcs`, `ppp_stat_rx_lcp`, `dhc_magic_cookie`, `scif_rx_buf` |
| création de personnage, mode challenge, IME, son du jeu | 40 | `cm_y_scale`, `cm_charsel_bg_quads` `f32[4][4][2]`, `cmode_rank_overrides` `u32[16][7]`, `cmode_player_dead_count` `s32[4]`, `snd_se_volume_base`, `text_draw_clip_window` |
| Sofdec, GD-FS, son du SDK | 21 | `mwsfd_obj_pool` `u32[111]` (un `MwSfdObj` de 0x1BC), `sfh_handle_pool`, `gdfs_da_play_args`, `sd_pstm_play_cmd` |

Par type : 323 tableaux, 239 pointeurs, 118 `u32`, 74 `s32`, 51 `u8`, 20 `u16`, 17 `f32`,
1 `s16`. Par zone : 367 en `.data` du jeu, 28 en `.data` du SDK, 281 dans le `.bss` du jeu, 167
dans le `.bss` du SDK.

## 4. Contrôles

`tools/check_globals.py` :

```
[2] globals.csv: 3592 globales (certain 52, probable 3540, speculative 0), 0 erreurs de format
[3b] relations entre globales: 2505 verifications, 0 erreurs
[7] 3592 globales: independant 3586, vierge 6, patche 0
[6] largeur des acces aux 1864 globales scalaires: 10704 acces, 0 globales en desaccord
check_globals: OK (0 erreurs)
```

Pipeline (`build/p33-us2/apply.sh t2`) : `ApplyGlobals: 3592 appliques {certain=52, probable=3540}, 0 ignores` ; types : 843 créés ; `ExportDecomp: 20009 decompiled, 0 failed, 54 files`.

`check_proofs_symbols.py` : 0 contradiction, 0 ouverte.

## 5. Noms locaux des preuves et des docs 122 et 124

`proofnames.py` reprend 287 noms locaux tels quels (§ 1). Noms de [122] § 3 et [124] § 3 vérifiés
au code et appliqués : `volopt_missile_life` (8C4EB620, `fparam[3] + 0xF0` relu par
`TObjVoloptMissile_run_task`), `volopt_cage_object` et `volopt_cage_texlist` (8C4EB60C, 8C4EB610),
`volopt_amp_node` et `volopt_amp_points` (8C4EB1B8, 8C4EB1BC), `grants_pulse_scale`,
`grants_pulse_color`, `gifoie_ring_offset`, `razonde_parts`, `rafoie_texnames` (8C47FE80, indices 1
et 33 de 8C310DF8 recopiés par `TTecRaFoieExplosion_ctor`) ; les formes de puissance et les échelles
du mode bataille deviennent deux tables complètes :

| Adresse | Nom | Type | Indice |
|---|---|---|---|
| 8C310708 | `tech_level_forms` | `s16[19][2]` | paires `{base pas}` à +4 × technique (+0x24 Grants, +0x0C Barta…) ; dernière paire `{42 2}` en 8C310750 |
| 8C310754 | `tech_battle_scales` | `f32[19][2]` | paires à +8 × technique : premier mot = échelle du mode bataille (+0x48 Grants, +0x78 Resta) ; second lu par `tech_get_level_params` (8C310758 + 8 × technique) ; fin 8C3107EC |

Les noms locaux par technique des preuves (`barta_level_form`, `battle_tech_scale`…) désignent des
champs de ces deux tables.

Noms de `game.txt` remplacés par le nom local des preuves (meilleur ou identique au rôle) :
`balclaw_bp_*` (index 0x1F) et `balclaw_body_bp_*` (index 0x20 : mon premier nom les inversait),
`gear_*` et `tec_*` des boutiques, `medical_center_active`, `medical_center_mes_busy`,
`vm_select_input_disabled`, `vmq_input_disabled`, `vmq_texlist_ptr`, `ad_title_phase`,
`strip_uv_selected`, `strip_uv_pair_cursor`, `lazersw_motions` `void *[2]`,
`gyaranzo_missile_lifetime`, `nano_drago_beam_power`, `sora_model`, `camera_entry_total`, et 13
rectangles (`member_check_pos`, `shortcut_list_params`, `make_team_mode_menu_params`…).
8C336848 prend le nom `quest_bgm_file_names` de `symbols/data-tables.csv` (le nom local
`quest_bgm_names` était appliqué au passage t2 ; `ApplyGlobals.java` y a gardé le label importé :
l'export n'en dépend pas).

Désaccords laissés (nom de `globals.csv` gardé) :

| Adresse | `globals.csv` | Noms locaux | Raison |
|---|---|---|---|
| 8C291780 | `boss2_tunnel_emit_speed` | `boss2_dust_fall_speed`, `raft_splash_base_8C291780` | trois usages ; le nom local de chaque preuve n'en décrit qu'un |
| 8C2917B0 | `boss2_parts_scale` | `boss2_fin_scale_8C2917B0` | échelle de cinq rendus, pas seulement de la nageoire |
| 8C2917BC | `boss2_arena_bounds` `f32[4]` | `derolle_bullet_max_x_8C2917BC` | quatre bornes lues ensemble |
| 8C47FEF4 | `nano_dragon_move_fparam1` | `nano_drago_beam_speed` (Beam) | le même nom désigne 8C47FEF8 dans `TObjEneNanoDragoLaser.cpp` |
| 8C47A594 | (`dark_gunner_assets[1]`, existant) | `boss1_eff_model` | désaccord avec une ligne existante : non tranché, rien changé |
| 8C4EA680, 8C4EA688 | `volopt_dead_flag`, `volopt_phase1_started` | `vol_opt_8C4EA680`, `boss_flag_8C4EA688` | noms génériques |

## 6. Bornes des tableaux (relues avant le tirage)

Chaque borne vient d'une boucle, d'une adresse de fin dans le code, d'une déclaration de preuve ou
de l'adresse suivante citée. Exemples : `arp_table` (boucles `< 0x13`, fin `arp_send_buff`),
`ip_route_table` (pas 7 mots jusqu'à 8C5B9C60), `ip_frag_entries` et `ip_frag_pieces` (fins
8C5B9CE0 et 8C5B9F60 d'`IP_Init`), `bl_entries` (boucle `<= 0x27`, entrées 0x3C), `kmi_dma_queues`
(indices `u * 0x40 + i * 8`, `& 7`), `kmi_texsubs_entries` et `kmi_surface_pool` (fins 8C5A5D68 et
`kmiDeviceExtension`), `mwsfd_obj_pool` (pas 0x6F mots, boucle `< 1`), `roc_cc_tone_detector_data`
(42 pointeurs de 0x1E rendus par `roc_cc_get_tone_detector_table`, fin 8C407258 lue par
`_dp_snr_ratio`), `cmode_rank_overrides` (borne `0xF`), `derolle_tentacle_nodes` (boucles `< 0xB` et
`< 10`), `cm_charsel_bg_quads` (boucle `< 4` pas 0x20), `derolle_lane_points` (quatre points lus par
`lane_current * 3`), tables d'indices de bataille (bornes des boucles `< 1`, `< 2`, `< 3`, `< 5`),
`tech_*` (19 techniques, dernière paire avant la table suivante), rectangles (8 octets libres),
paquets du son (pas 0x18 entre paquets voisins). Les tableaux des preuves gardent la borne de leur
`extern`.

## 7. Auto-contrôle : 20 globales tirées au hasard (graine 2026)

`random.Random(2026).sample` des 843 nouvelles lignes triées par adresse
(`build/p33-us2/verify.py`, lignes `analysis` portant `docs/127`).

| Globale | Relecture | OK |
|---|---|---|
| 8C2ECEC8 `TWindowOptionCtrl_create_main_menu_win_pos` `f32[2]` | `{80 149}` passé en tête à `TWindowMenu_create` | oui |
| 8C3459E8 `TWindowSubMagPhoton_name` | pointeur de chaîne lu par `TWindowSubMagPhoton_ctor` (preuve) | oui |
| 8C4E8CC4 `gear_pending_message` | message 0x19 gardé par `_on_nothing_to_sell`, `shop_message_show` par `_show_pending_message` | oui |
| 8C4E8F58 `balclaw_uv_frame` | lu par `balclaw_scroll_uv_once_per_frame` (preuve) | oui |
| 8C51D924 `scif_rx_size` | `arg2` de `scif_init`, modulo de `isr_frxi` | oui |
| 8C2ECCA0 `TWindowSubShortMail_rebuild_list_win_pos` | `{417 256}` premier argument de `TWindowMessage_create` | oui |
| 8C321FE4 `TObjVoloptPillar_name` | chaîne lue par `TObjVoloptPillar_ctor` (preuve) | oui |
| 8C4F37E4 `chara_making_motion_model` | chargé et libéré par `chara_making_load/release_motion_model` (preuve) | oui |
| 8C503050 `dhc_renew_tick` | `TIMER_GetCounter()` de `dhc_state_renew`, comparé à `uVar2 - t` | oui |
| 8C4EB648 `volopt_pillar_base_texlist` | rangé par `TObjVoloptPillar_load_models`, `njSetTexture` du rendu (preuve) | oui |
| 8C479430 `boss1_dragon_capture_target` | 0x3C, comparé à `boss1_dragon_capture_count` | oui |
| 8C5D4062 `com_pc_rate` | comparé à `RATE_SHADDOW`, passé à `_TCI_got_format` | oui |
| 8C4ECECC `cm_icon_bar_width` | `x += (cible - x) * 0.15` dans `TObjCMIcon_run_task` | oui |
| 8C4EB380 `volopt_phase2_bp_movement_id2a` | `battle_param_get_movement_data(0x2A)` | oui |
| 8C5B9460 `njcnkdirect_vlist_ready` | 0 puis 1 par `njCnkDirectVlist`, testé par `njCnkDirectPlist` | oui |
| 8C5D3FBA `hdlc_rx_ones_count` | uns consécutifs : 5 (bourrage), 6 (fanion), 7 (abandon) | oui |
| 8C5D3996 `dce_hdlc_rx_error_count` | +1 par `_dce_get_rx_data` sur trame rejetée, rendu par `_dce_get_hdlc_rx_error_cnt` | oui |
| 8C4E864C `shop_equipment_next_state` | `window_state` différé de `TShopEquipmentSequence` (preuve) | oui |
| 8C5B9F60 `ip_send_header` `u8[20]` | en-tête IPv4 (0x40, TTL 0x1E, adresses +0xC +0x10), `IP_Chksum` sur 10 mots | oui |
| 8C5D3FAA `hdlc_tx_ones_count` | compte à rebours depuis 5 avant bourrage dans `_soft_hdlc_transmit` | oui |

**20/20** (seuil 18/20). Réserve non comptée comme erreur : les noms des rectangles disent
l'appelant et le rang de l'argument (`_win_pos`, `_win_size`), pas le rôle de la fenêtre. Hors
tirage, la relecture des noms des preuves a corrigé deux erreurs de premier jet : `map_sets_count`
et `map_sets_table` étaient inversés (8C47F848 est le tableau, 8C47F84C le nombre) et les
paramètres 0x1F et 0x20 de Bal Claw étaient attribués à l'envers.

## 8. Impasses

- **Saisie de mots** (8C2ECAF8..8C2ECC88, environ 110 jetons) : constantes flottantes des
  `sinit_TWindowDD_*_metrics` et de `TWindowDD_open_list` ; rôle de chaque nombre toujours non établi.
- **IME japonais** : `ask_dispatch_state`, `ask_analyze_mode` et `ask_dispatch_ready` nommés par
  leurs valeurs ; 8C4F96C8, 8C4F96E4, 8C4F96EC, 8C501360, 8C501368..8C501374 non séparés.
- **PPP** : `ppp_error_code` (8C337F58, 21 jetons) retiré (§ 2) ; 8C513A2C..8C513A70 (bloc rempli
  par `get_ppp_info`) et 8C513A08..8C513A18 (`PP_GoScript`) non découpés.
- **Kamui** : 8C5B8D7C, 8C5B8D84 (0x10000 et 0x800000 sans lecteur), 8C5B9080..8C5B908C, 8C5B90E4,
  8C5B90E8 (un seul écrivain ou rôle ambigu).
- **Sofdec** : paramètres de travail de `mwPlySfdCreate` (8C5386DC..8C538700) et journal d'erreurs
  de `mwPlySfdErrFunc` (8C538698, 8C5386D8) : ordre des arguments de l'API non vérifié.
- **Mound et Berura** : tables `s16` de défilement UV de `boss1_mound_mesh_build` (8C480520,
  8C480536) : bornes incertaines.
- **Shinobi** : 8C57BCF0, 8C57BCF4 (masques de `buInterruptHandler`), 8C5781F0.
- `8C47A594` : `boss1_eff_model` des preuves contre `dark_gunner_assets[1]` existant (§ 5).

## Fichiers

- `symbols/globals.csv` : +843 lignes (`analysis`, `probable`, note `docs/127`).
- `docs/127-globals-7.md` : ce document.
- `docs/45-codegen-patterns.md` : P8.66 (structure statique, un littéral du pool par champ) et sa
  ligne d'index.
- Non modifié : `symbols/types/globals.h`.
- Travail non versionné : `build/p33-us2/` (outils, `game.txt`, `winrect.txt`, `proofnames.txt`,
  `hdr-units.txt`, `globals-orig.csv`, exports `decomp-t1` et `decomp-t2`, `ghidra-pristine`).
