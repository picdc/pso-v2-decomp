# 123 — Globales, sixième lot : tables de pointeurs de membres, Kamui, modem (phase 31, US2)

_2026-10-21. Tâche T003 de `specs/030-units-globals-6/tasks.md` (SC-002). Suite de
[117](117-globals-5.md) : formats, provenance `analysis`, contrôles et règle des dumps patchés
([84](84-newserv-patched-dumps.md), [85](85-dumps-audit.md)) inchangés._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 2 446 | **2 749** (+303) |
| — dont `analysis` | 1 137 | 1 440 (+303) |
| confiance des nouvelles | — | 303 `probable`, 0 `speculative` |
| lignes existantes retypées | — | 7 (6 `sdk-reloc`, 1 `analysis`) |
| structures de `symbols/types/globals.h` | 35 | 43 (+8) |
| jetons `DAT_8c…` de l'export (hors commentaires) | 15 005 (6 955 adresses) | **10 752 (4 849 adresses)** |
| accès `DAT_` couverts (base : fin de phase 24, 45 109 jetons) | 66,7 % | **76,2 % (34 357 jetons)** |
| `check_globals.py` | OK | **OK** (0 erreur) |
| `ApplyGlobals.java` (copie `build/ghidra-p31-2`) | — | 2 749 appliquées, 0 ignorée |
| `ExportDecomp.java` | 0 échec | **0 échec (20 009 fonctions)** |
| échantillon (graine 2026) | — | **20/20** |
| `check_proofs_symbols.py` | 0 ouverte | **0 contradiction** |

SC-002 : +303 globales (≥ 300), 76,2 % (34 357 jetons) des accès (≥ 75 %), contrôle vert, 0 échec : **atteint**.

Mesure : même méthode que [113] et [117] (`scan.py`, jetons `\bDAT_8c[0-9a-f]{6}` hors
commentaires, base 45 109 jetons). Restant mesuré sur l'export complet de la copie après
`ApplyGlobals.java` (`build/p31-us2/decomp-t1`). Départ : `build/decomp` (fin de phase 30),
15 005 jetons, comme la fin de [117]. Après l'export, seules des notes ont changé (texte de
`ver2_features_enabled`, renvoi P4.17) : aucun type ni nom.

## 1. Méthode

Outils de [117] copiés sous `build/p31-us2/` (non versionnés), chemins adaptés : `scan.py`,
`profile.py`, `gen.py`, `show.py`, `near.py`, `verify.py`, `apply.sh`, `hdr_globals.py`, `est.py`.
Changements de `gen.py` : tailles des structures de `globals.h` ; fichier `mods.txt` qui retype des
lignes existantes (la note reçoit « phase 31 : type A -> B … (docs/123) » et la valeur
`pso-ram.bin=` recalculée à la nouvelle largeur) ; lecture de la copie `globals-orig.csv` pour
rester rejouable. Ajouts :

- `idx.py` / `cx.py` : index de tous les contextes `DAT_` de l'export, fiche par plage d'adresses ;
- `clu.py` : grappes d'adresses restantes (écart ≤ 0x20) triées par jetons ;
- `grp.py` : jetons restants derrière chaque globale existante (repère les globales trop courtes) ;
- `pmf.py` / `mkpmf.py` : recherche des copies de pointeurs de membres (`DAT_x = DAT_y;` suivi de
  `0xffffffff`) et génération des lignes ;
- `sdksec.py` : disposition des sections BSG/DSG des objets du Katana SDK (R10.1, `../misc`,
  accord existant) : base de section votée par les lignes `sdk-reloc`, symboles et leur étendue
  « du symbole au suivant » (lecture seule, rien n'est versionné de `../misc`) ;
- `cov.py` : estimation des jetons couverts par l'étendue des globales.

Choix des cibles : par grappe de jetons. Trois veines ont donné l'essentiel :

1. **Tables de pointeurs de membres** (P4.15 à P4.18, P4.23). Chaque table d'états ou table
   locale est précédée de ses constantes `{0, -1, f}` ; la copie lit seulement le premier mot
   de chaque constante, d'où un jeton `DAT_` par constante et par case de la table (environ
   1 900 jetons). 34 fonctions, 104 globales.
2. **Kamui 2** : `_kmiDeviceExtension` (BSG de `internal_kamui_lib`, 0x4F4 octets) n'était typée
   que sur 5 mots ; ses champs restants sont des copies de registres PVR (`FB_X_CLIP`,
   `SPG_*`, `VO_*`…), des réglages du `.ini` Kamui (`RenderTimeOut`…), les tampons TA, les
   listes DMA. Quatre symboles `sdk-reloc` réduits au premier mot reçoivent leur étendue.
3. **Statiques du modem et de Ninja** (P1.15), nommées par la fonction qui les arme ou les lit
   (minuteries `_setup_timer(&t, n)`, compteurs, CRC du HDLC logiciel, état de l'établissement
   de ligne).

Puis des globales isolées très citées (§ 3).

## 2. Types nouveaux (`symbols/types/globals.h`)

| Type | Taille | Usage |
|---|---|---|
| `MemberFnPtr` | 0xC | triplet `{this_delta, vtbl_offset, func}` lu par `__ptmf_scall` (P4.15) |
| `PtmfStatePair` | 0x18 | `{enter, update}` (P4.16) : SlimeOne, Panarms, PanBARA |
| `PtmfNamedState4` | 0x34 | `{name, enter, exit_, host, update}` (P4.23) : Dark Falz |
| `PtmfNamedState3` | 0x2C | `{name, next_action, enter, host, update}` (P4.23) : Boss4 Type1/2/3 |
| `PtmfMenuEntry` | 0x14 | `{id, value, handler}` : menu de création de personnage 8C30C830 |
| `ProtocolCommandEntry` | 0x10 | `{command, handler}` : table de `TProtocol_handle_command` |
| `KmiGlobalWork` | 0x140 | paramètre global TA (PCW, ISP/TSP, TSP, texture, données) |
| `HexLineView` | 0x10 | vue des lignes hexagonales de la fin de Dark Falz (nom local des preuves) |

Les tables d'états sont des **tableaux de structures** : le contrôle de constance de
`check_globals.py` (tableaux de scalaires sous 8C419060 identiques à la baserom) ne s'y applique
pas, ce qui permet de typer les tables remplies à l'exécution. Même raison pour `KmiGlobalWork`
(zone `.data` modifiée par les `kmChangeContext*`).

## 3. Familles (303)

| Famille | Nombre | Exemples |
|---|---|---|
| pointeurs de membres | 104 | `__ptmf_null`, `tBoss4DarkFalz_states`, `tObjEnePanBARA_states`, `protocol_command_handlers`, `TObjDoor_run_task_ptmfs` + `_ptmf_init` + `_ptmfs_ready`, `help_item_weapon_pages`… |
| Kamui (champs et statiques) | 66 | `kmi_reg_fb_x_clip`, `kmi_reg_spg_*`, `kmi_reg_vo_*`, `kmi_render_timeout`, `kmi_list_dma_addr` `u32[5][4]`, `kmi_ta_buffers` `u32[2][8]`, `kmi_list_opb_size`, `kmi_tile_columns`, `kmi_callback_table`, `kmi_fb_alloc_low` |
| modem | 48 | `dp_*_timer`, `dp_retrain_count`, `k56_train_accum`, `hdlc_rx_crc16`/`32`, `dce_crc32_table` `u32[256]`, `lest_min_rate`…, `bl_delay_dhms`, `country_dialtone_state`, `pacing_in_queue` |
| Ninja chunk (statiques) | 27 | `njcnkeasymulti_*`, `njcnksimplemulti_*`, `njcnkmod_*` (projection, centre, couleurs `NjsArgb` de `njCnkSetMaterial`) |
| Shinobi | 7 | `bufbr_current_fiber`, `bu_ready_drives`, `syintadrchk_scif_regs` |
| lobby et fenêtres | 17 | `lobby_message_window_rect` `{41 128 558 224}`, `lobby_*_menu_pos`, `ws_texel_scale`, `ws_string_height` |
| objets et données du jeu | 34 | `TObjEneMe1Canadin_bp_*` et `_ids`, `berura_punch_arms`, `zonde_lightning_texlist`, `camera_modes`, `camera_mode_factories`, `cm_proportion_bar_vertices`, couleurs `half_black_argb`… |

Par type : 118 tableaux, 93 `u32`, 44 `u8`, 15 `f32`, 13 structures par valeur, 10 pointeurs,
6 `s32`, 4 `u16`, 1 `s8`. Par zone : 144 dans le `.bss` du SDK, 113 en `.data`, 47 dans le `.bss`
du jeu.

Lignes existantes retypées (`mods.txt`) :

| Adresse | Nom | Avant | Après | Indice |
|---|---|---|---|---|
| 8C57E140 | `buVmsDrive` | `u16` | `u32[8][82]` | `drive * 0x148` ; 8 × 0x148 = étendue BSG jusqu'à `buIllegalFormat` |
| 8C410B58 | `kmiGlobalWork` | `u32` | `KmiGlobalWork` | étendue DSG 0x140 ; zone modifiée, structure |
| 8C5B9274 | `kmiIntStatisticData` | `u32` | `u32[23]` | étendue BSG 0x5C ; compteurs de `kmiInitInterrupt` |
| 8C5B92D0 | `kmiTextureRenderParam` | `u32` | `u32[6]` | étendue BSG 0x18 |
| 8C5B93E0 | `kmiDstVertexBuffer` | `u32` | `u32[23]` | étendue BSG 0x5C ; bases des 5 listes |
| 8C5B943C | `kmiCurrentListType` | `u32` | `u32[8]` | étendue BSG 0x20 |
| 8C5D2724 | `country_call_progress_flags` | `u8` | `u8[8]` | 8 octets remis à 0 par `_country_InitCallProgress`, un couple par test |

Impasses levées de [117] § 6 :

- **8C2EE530** → `ver2_features_enabled` : constante 1 de `.data`, **jamais écrite**. Elle garde
  toutes les fonctions propres à la version 2 : règles de bataille (`is_battle_mode`,
  `battle_score_add_kill`), mode challenge (`enemy_award_experience` avec
  `challenge_mode_ctrl`), commandes 6x7A/6x7B/6x81/6x82, difficulté ultime
  (`is_ultimate_difficulty` 8C05BF54 : drapeau et `difficulty == 3`). À 0,
  `enemy_award_experience` suit l'ancien calcul de la version 1.
- **8C30ED28** (`TCameraCtrl *` en `.data`) → `camera_modes` `void *[11]` : tableau de pointeurs,
  non soumis au contrôle de constance ; 11 modes créés par `camera_mode_factories` (8C30ED54).

## 4. Contrôles

`tools/check_globals.py` :

```
[2] globals.csv: 2749 globales (certain 52, probable 2697, speculative 0), 0 erreurs de format
[3b] relations entre globales: 2505 verifications, 0 erreurs
[7] 2749 globales: independant 2743, vierge 6, patche 0
[6] largeur des acces aux 1583 globales scalaires: 10073 acces, 0 globales en desaccord
check_globals: OK (0 erreurs)
```

Pipeline (`build/p31-us2/apply.sh t1`) : `ApplyGlobals: 2749 appliques {certain=52,
probable=2697}, 0 ignores` ; types : 310 créés ; `ExportDecomp: 20009 decompiled, 0 failed, 54 files`.

Erreurs rencontrées en route et corrigées : valeur `pso-ram.bin=` des notes des structures (lue
sur 12 octets au lieu du premier mot) ; deux largeurs (`group_set_editor_active` et
`group_enemy_set_editor_active` sont des octets) ; une note sans ancre de code
(`dp_dial_timer` : les noms `r11.libmodem.a.…` contiennent des points, l'adresse 8C3EFC22 sert
d'ancre).

`check_proofs_symbols.py` : 0 contradiction, 0 ouverte.

## 5. Noms locaux des preuves (`tests/mwshc`, non modifiés)

`hdr_globals.py` sur `tests/mwshc/*.cpp`, `units/*.cpp`, `*.c` et `include/*.h` : 24 couples
(adresse, nom local) diffèrent de mes noms. Les noms des quatre tables d'états prouvées
(`tBoss4DarkFalz_states`, `tObjEnePanBARA_states`…), `__ptmf_null`, `camera_modes`,
`hex_line_view_*` sont repris tels quels.

| Adresse | `globals.csv` | Noms locaux (fichiers) |
|---|---|---|
| 8C004000 | `low_ram_guard` | `boot_area_8C004000` (TAdSoniclogo), `guard_8C004000` (TItemLockCountCtrl, text_tags, unit_8C263470), `protect_area` (str_TItemMag) |
| 8C2ECA54 | `ws_texel_scale` | `g_8C2ECA54` (sinit_TWindowDD_WS_ScrollBar) |
| 8C2ECA5C | `ws_string_height` | `ws_string_height_8C2ECA5C` (TWindowDD_WS_String) |
| 8C2EE530 | `ver2_features_enabled` | `battle_param_ultimate_8C2EE530` (unit_8C179728), `capsule_mode_8C2EE530` (TOCapsuleAncient01), `g_8C2EE530` (families_p14, families_p14_reps, TODoorBase…), `key_sound_flag_8C2EE530` (TOKey, TOKeyCave01, TOKeyMachine01), `ultimate_enabled` (gap_8C05BE44) |
| 8C311A28 | `half_black_argb` | `default_material_8C311A28` (14 fichiers : TEffFreeze, TEneEffHamon, TODoorCave01…) |
| 8C311A48 | `debug_red_argb` | `debug_color_8C311A48` (TObjHashiBase) |
| 8C311A58 | `debug_green_argb` | `debug_color_8C311A58` (TObjEvtCollision), `g_8C311A58` (families_p12), `warp_color_8C311A58` (TObjWarpBoss03) |
| 8C311A68 | `debug_blue_argb` | `debug_color_8C311A68` (TObjHashiBase), `g_8C311A68` (families_p12), `shop_shadow_8C311A68` (floats) |
| 8C47A888 | `enemy_lightning_tex_index` | `g_8C47A888` (families_p12) |
| 8C47A8A0 | `group_set_editor_active` | `group_set_editor_active_8C47A8A0` (TGroupSetEditor) |
| 8C47A8C0 | `group_enemy_set_editor_active` | `group_enemy_set_editor_active_8C47A8C0` (TGroupEnemySetEditor) |
| 8C480748 | `zonde_lightning_tex_index` | `g_8C480748` (families_p12) |
| 8C5283A0 | `TWindowDuelResult_init_page_handlers_ptmfs_ready` | `build_page_init` (TWindowDuelResult) |
| 8C5283A1 | `TWindowDuelResult_init_page_handlers_b_ptmfs_ready` | `update_page_init` (TWindowDuelResult) |

Les noms locaux de 8C2EE530 (`ultimate_enabled`, `key_sound_flag`, `capsule_mode`) décrivent
chacun un seul usage ; le nom retenu couvre les quatre familles de gardes.

## 6. Auto-contrôle : 20 globales tirées au hasard (graine 2026)

`random.Random(2026).sample` des 303 nouvelles lignes triées par adresse
(`build/p31-us2/verify.py`, lignes `analysis` portant `docs/123`). Toutes les bornes de tableaux
ont été relues avant le tirage (aucune borne `[?]` : chaque borne vient d'une boucle, d'un
`__nwa__`, d'une preuve ou de la globale suivante ; liste dans `build/p31-us2/game.txt`).

| Globale | Relecture | OK |
|---|---|---|
| 8C315E94 `tObjEneSlimeOne_states` `PtmfStatePair[15]` | `sinit_TObjEneSlimeOne.cpp` : 15 × `{enter, update}` ; copies de 8C315D2C.. par le `__sinit` | oui |
| 8C57BCD4 `bufbr_exec_fiber` | `= bufbr_current_fiber` dans `buFbrExecFiberServer`, 0 par `buFbrInit` | oui |
| 8C5D2395 `bl_delay_dhms` `u8[4]` | `bl_split_seconds` : `/86400`, puis `%3600`, `%60`, reste | oui |
| 8C5D3FAC `hdlc_tx_crc16` `u16` | `crc >> 8 ^ crc_table[((short)crc ^ b) & 0xff]` dans `_soft_hdlc_transmit` | oui |
| 8C311A48 `debug_red_argb` | ARGB `{0.5 1 0 0}` passé comme couleur à 8C0C57E4 | oui |
| 8C47A748 `TObjDoor_run_task_ptmfs_ready` | garde testée puis mise à 1 (docs/45 P4.17 la cite) | oui |
| 8C5D6308 `pacing_in_queue` | `= Static_PacingInQ` par `_OpenPacing` | oui |
| 8C5B9020 `kmi_reg_fb_x_clip` | `FB_X_CLIP = valeur` dans 8C3C22CA ; `kmSetPixelClipping` l'écrit | oui |
| 8C5D63BC `dp_retrain_timer` | `_setup_timer(&t, 2)` dans `_dp_monitor_retrain` | oui |
| 8C5D5730 `ring_monitor_timer` | `_setup_timer(&t, 200)` dans `_ring_monitor` | oui |
| 8C5B9300 `kmi_vertex_texture_param` | recopié en +0xC de `kmiGlobalWork` ; banc de palette en bits 21.. par `kmChangeContextPaletteBank` | oui |
| 8C5D63D8 `dp_handshake_monitor_timer` | `_setup_timer(&t, 300)` dans `_dp_monitor_handshake` | oui |
| 8C5B905C `kmi_reg_spg_load` | `kmiVerifyWriteRegister(0xd8, v)` : SPG_LOAD = 0x005F80D8 | oui |
| 8C47A8E0 `TObjEneMe1Canadin_bp_stats` `BattleParamStats *[3]` | boucle `i < 3` de `TObjEneMe1Canadin_load_assets` | oui |
| 8C2904A0 `TObjEneMe1Canadin_bp_stats_ids` `u32[3]` | `{7, 8, 9}` lus par la même boucle | oui |
| 8C30C9D8 `TObjCMMainMenu_run_task_ptmfs` `MemberFnPtr[7]` | 7 triplets copiés depuis 8C30C984.. sous la garde 8C47A954 | oui |
| 8C313DC0 `TAdVmuSpace_run_state_ptmfs` `MemberFnPtr[3]` | 3 triplets copiés depuis 8C313D9C.. sous la garde 8C480E28 | oui |
| 8C4F3640 `TBoss4Zako_run_task_ptmfs_ready` | garde de la table 8C3337A8 | oui |
| 8C311A28 `half_black_argb` | ARGB `{0.5 0 0 0}`, `njSetConstantMaterial` dans 32 fonctions | oui |
| 8C5B9070 `kmi_reg_vo_control` | `kmiVerifyWriteRegister(0xe8, v | 8)` : VO_CONTROL = 0x005F80E8 | oui |

**20/20** (seuil 18/20). Réserves non comptées comme erreurs : `debug_red_argb` nomme une
couleur, son usage précis (ombre ou repère de débogage) n'est pas établi.

## 7. Impasses

- **IME japonais** (8C4F96C8..8C4F96EC, 8C501360) : rôles toujours non séparés (56 + 35 jetons).
- **Paramètres de mise en page de la saisie de mots** (8C2ECA68..8C2ECCE8, environ 160 jetons) :
  constantes flottantes lues par `sinit_TWindowDD_*_metrics` et `TWindowDD_*` ; noms locaux
  `g_8C2ECxxx` dans les preuves ; rôle de chaque nombre non établi.
- **Champs de Kamui non nommés** : 8C5B8D84, 8C5B8DA0..8C5B8DC0 (centrage et filtre vertical),
  8C5B9014, 8C5B90E4/90E8, 8C5B9190, 8C5B91C4, 8C5B9270 ; un seul écrivain ou rôle ambigu.
- **Modem** : `dp_status` 8C5D633E (13 jetons, bits testés sans sens établi), drapeaux
  `wa_*` 8C5D6345, champs de `_dp_hardware_reset` 8C5D637C..8C5D6394 (copies d'octets du DSP).
- **Berura** : 8C48076C..8C48077C (paramètres de bataille entrelacés, bornes incohérentes).
- **Shinobi** : `bu` 8C57BCF0/8C57BCF4 (masques par unité, sens non établi), 8C5781F0
  (pointeur de vidage et fin de table à la fois).
- Constantes anonymes de rectangles locaux restantes (lobby, courrier court) : seules les plus
  citées sont nommées.

## Fichiers

- `symbols/globals.csv` : +303 lignes (`analysis`, `probable`, note `docs/123`), 7 lignes retypées.
- `symbols/types/globals.h` : 8 structures (§ 2).
- `docs/123-globals-6.md` : ce document.
- `docs/45-codegen-patterns.md` : P4.17 complété (disposition des constantes de pointeurs de
  membres, types de `globals.csv`).
- Travail non versionné : `build/p31-us2/` (outils, `game.txt`, `mods.txt`, `pmf.txt`,
  `globals-orig.csv`, exports `decomp-*`, `ghidra-pristine`).
