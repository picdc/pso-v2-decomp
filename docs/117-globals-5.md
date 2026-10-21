# 117 — Globales, cinquième lot : statiques du SDK et globales du jeu (phase 28, US2)

_2026-10-21. Tâche T003 de `specs/027-units-globals-5/tasks.md` (SC-002). Suite de
[113](113-globals-4.md) : formats, provenance `analysis`, contrôles et règle des dumps patchés
([84](84-newserv-patched-dumps.md), [85](85-dumps-audit.md)) inchangés._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 2 122 | **2 446** (+324) |
| — dont `analysis` | 813 | 1 137 (+324) |
| confiance des nouvelles | — | 324 `probable`, 0 `speculative` |
| jetons `DAT_8c…` de l'export (hors commentaires) | 20 313 (7 320 adresses) | **15 005 (6 956 adresses)** |
| accès `DAT_` couverts (base : fin de phase 24, 45 109 jetons) | 55,1 % | **66,7 % (30 104 jetons)** |
| `check_globals.py` | OK | **OK** (0 erreur) |
| `ApplyGlobals.java` (copie `build/ghidra-p28-2`) | — | 2 446 appliquées, 0 ignorée |
| `ExportDecomp.java` | 0 échec | **0 échec (20 009 fonctions)** |
| échantillon (graine 2026) | — | **17/20** (3 corrigées) |
| `check_proofs_symbols.py` | 0 ouverte | aucune contradiction due aux globales (1 ouverte sur `this`, fichier non suivi de l US1) |
| `run_proofs.sh` (suite complète) | — | 934/935 conformes ; l'échec est un fichier non suivi de l'US1 |

SC-002 : +324 globales (≥ 300), 66,7 % (30 104 jetons) des accès (≥ 63 %), contrôle vert, 0 échec : **atteint**.
Échantillon : **17/20, sous le seuil de 18/20**. Les trois erreurs sont corrigées (§ 4).

Mesure : même méthode que [113] (`scan.py`, jetons `\bDAT_8c[0-9a-f]{6}` hors commentaires).
Base 45 109 jetons. Restant mesuré sur l'export complet de la copie après `ApplyGlobals.java`
(`build/p28-us2/decomp-final2`). L'export de fin de phase 27 (`build/decomp`) compte 20 313 jetons
(la différence avec les 20 267 de [113] vient des unités et des signatures de la phase 27).

## 1. Méthode

Outils de [113] copiés sous `build/p28-us2/` (non versionnés), chemins adaptés :
`scan.py`, `profile.py`, `gen.py` (accepte maintenant `void **`), `show.py`, `near.py`,
`verify.py`, `apply.sh`. Ajouts : `dos2.py` (fiche compacte, exclut les adresses déjà traitées et
`skip.txt`), `est.py` (gain estimé depuis `game.txt`), `hdr_globals.py` (noms `// @sym` des
sources de preuve comparés à `globals.csv`).

Choix des cibles : par nombre de jetons. Les plus citées sont des **statiques du SDK sans
symbole** (P1.15), impasse de [111] § 7 : `DAT_8c58d978` (663), `8c58d8b4` (229), `8c58d7ec` (149),
`8c58d7d8` (132)… Elles reçoivent un nom de rôle préfixé par le module (`njdrawtriangle2d_`,
`njprint_`, `kmi_`, `dp_`…), sans `_` initial pour ne pas imiter un symbole du SDK. Ensuite le
`.bss` du jeu, adresse par adresse, avec les règles de nommage de [113] (écrivain, appel qui fixe
le rôle, bornes de boucle, chaînes, convention `<Classe>_rel` / `_model` / `_bp_*`).

Types :
- curseurs de sommets du store queue (valeur 0xE0…, hors RAM) : `u32`, pas `f32 *` (le contrôle
  [3] refuse un pointeur dont la valeur des dumps sort de la RAM) ;
- `void **` pour les tables `__nwa__FUl(0xc)` de paramètres de bataille par variante ;
- `f32[16]` pour les deux caméras au format `NJS_CAMERA` (0x40 octets : position, vecteur, deux
  `Angle` en +0x18/+0x1C, plans, vecteurs) ; le type exact reste hors de portée tant que
  `ApplyGlobals` ne lit pas `sdk.h` ;
- tableaux bornés par une boucle (`quest_floor_handlers` `s32[18]`, `city_air_car_models`
  `void *[5]`, `darkfalz_tenchu_strike_pos` `f32[64][3]`, `battle_score_announce` `s16[8]`,
  `vmu_drive_ready` `s32[8]`, `user_search_results` `u32[8][47]`), par un `memset`
  (`tmpbuf_owner` `char[32]`, `dhc_hostname` `char[32]`, `isp_phone_line_0` `char[187]`…) ou par
  la globale suivante (`kmi_bgplane_param` `u32[62]` jusqu'à 8C5B8F08, `ask_candidate_text`
  `u8[1024]` jusqu'à `ask_page_width`).

Deux essais refusés par `check_globals` : six curseurs typés pointeur (valeurs SQ, voir plus haut)
et `mdm_scif_comm_state_default` (8C51532C, largeurs 1 et 4 mêlées, déjà retirée en [113]) :
retirée de nouveau.

## 2. Familles (324)

| Famille | Exemples |
|---|---|
| Ninja 2D et print (statiques) | `njdrawtriangle2d_depth`/`_vertex`, `njdrawpolygon2d_*`, `njdrawline2d_*`, `njprint_vertex`, `njprint_char_size`, `njquad_vertex` |
| Ninja ↔ Kamui | `nj_km_tsp_param`, `nj_km_texture_param`, `nj_km_list_opaque`/`_trans`/`_punch`/`_opaque_mod`/`_trans_mod` (copies de `njGetkmPointer`) |
| Kamui (statiques) | `kmi_bgplane_param`, `kmi_vertex_pcw`/`_isp_param`/`_tsp_param`, `kmi_framebuffer_addr`, `kmi_frame_index`, `kmi_active_list_mask`, `kmi_vblank_count`, `kmi_fb_r_ctrl` |
| modem, TCP/IP (statiques) | `dp_handshake_flags`, `dp_hw_timer`, `v90_remote_caps`, `v25ter_cmd_ptr`, `ip_frag_list`, `dl_ctrl` |
| caméra, scène | `game_camera`, `radar_camera`, `camera_viewport_*`, `scene_n_rel_size`, `scene_t_rel` |
| enregistrement en ligne | `serial_number_buffer`, `access_key_buffer`, `register_serial_number`, `register_access_key` (impasse de [113] levée) |
| ressources d'objets | `TObjEneBeast_bp_stats`/`_attack`/`_resist`, `TObjEneShark_bp_*`, `TObjEneMoja_bp_*`, `TObjTank_rel`, `TMotorcycle_rel`, `TObjDoor_motion` |
| compteurs de nœuds des rappels de dessin | `shark_node_index`, `flower_node_index`, `saver_node_index`, `wolf_head_node_index`… |
| quêtes, téléchargement | `quest_download_buffer0/1`, `quest_download_window0/1`, `quest_online_bin`, `quest_floor_handlers`, `quest_award_item_*_window` |
| réseau du jeu | `mdm_scif_*_ptr`, `ppp_pap_user`/`_password`, `dhc_hostname`, `dhc_assigned_ip`, `dhc_rebind_time` |
| noms de [114] | `tekker_weapon_favored` 8C4ECFA4, `section_favored_group` 8C3288E8 (`u32[10]`), `leader_stats` 8C428D5C |

Par type : 119 pointeurs, 81 `u32`, 50 `s32`, 41 tableaux, 16 `u8`, 15 `f32`, 1 `s16`, 1 `u16`.
Par zone : 257 dans le `.bss` du jeu, 65 dans le `.bss` du SDK, 2 dans `.data`.

Les trois noms déduits en [114] sont vérifiés dans l'export : `tekker_weapon_favored` =
`tekker_is_favored_weapon(item)` dans `tekker_judge_weapon`, testé par les trois `tekker_adjust_*` ;
`section_favored_group` est une table constante de 10 mots (9 7 2 4 8 0xa -1 3 -1 5) indexée par
`shop_section_id` ; 8C428D5C reçoit, via `capture_leader_stats_and_section_id`, la valeur de la
méthode 0x13 du joueur chef en +0 et `section_id` en +4 : le nom `leader_stats` suit celui de la
fonction, le contenu exact de +0 n'est pas établi.

## 3. Contrôles

`tools/check_globals.py` :

```
[2] globals.csv: 2446 globales (certain 52, probable 2394, speculative 0), 0 erreurs de format
[3b] relations entre globales: 2505 verifications, 0 erreurs
[7] 2446 globales: independant 2440, vierge 6, patche 0
[6] largeur des acces aux 1427 globales scalaires: 9578 acces, 0 globales en desaccord
check_globals: OK (0 erreurs)
```

Pipeline (`build/p28-us2/apply.sh final2`) : `ApplyGlobals: types: 324 crees, 2122 deja en place; 2446 appliques, 0 ignores` ; `ExportDecomp: 20009 decompiled, 0 failed, 54 files`.

`check_proofs_symbols.py -v` : aucune contradiction ne touche les globales. En fin de travail, une contradiction ouverte apparaît sur le `this` de 8C220664, dans `tests/mwshc/units/TWindowSubSymbolChatFaceType.cpp`, fichier non suivi de l US1 en cours.

Recoupement avec les noms locaux des preuves (`hdr_globals.py` sur `tests/mwshc/units/`) : 79
lignes `// @sym` citent une adresse de ce lot sous un autre nom. Sept de ces noms locaux sont plus
précis et sont repris (`isp_phone_line_0/1`, `isp_user_line_0/1`, `vmu_save_check_back`,
`vmu_save_check_window_ctrl`, `sofdec_init_prm`), deux de mes noms étaient faux et sont corrigés
(8C516C40 `staff_roll_task` → `staff_roll_done`, drapeau mis à 1 par `TStaffRoll_run_task` ;
8C42D134 `lobby_dir_name` → `lobby_name_text`, aussi rempli par `user_search_meet_user`). Les
autres noms locaux ne sont pas modifiés (sources de l'US1).

## 4. Auto-contrôle : 20 globales tirées au hasard (graine 2026)

`random.Random(2026).sample` des nouvelles lignes triées par adresse (`build/p28-us2/verify.py`),
tirage fait avant les corrections du § 3. Relecture du rôle dans l'export.

| Globale | Relecture | OK |
|---|---|---|
| 8C47A814 `enemy_lookat_distance` `f32` | 15.0, puis ±0.5, ajouté au flottant +0x40 de la cible : un décalage vertical, pas une distance | **non** → `enemy_lookat_y_offset` |
| 8C4F3340 `darkfalz_tenchu_strike_pos` `f32[2]` | boucle de 0x40 vecteurs de 3 flottants dans `darkfalz_tenchu_place_strikes` ; borne `[?]` fausse | **non** → `f32[64][3]` |
| 8C52A820 `bgm_volume_offset_task` | objet `TBgmVolOfs` créé si nul par `bgm_volume_offset_start`, 0 par le dtor | oui |
| 8C584890 `nj_km_list_punch` | `_nj_vertex_buffer_ +0x10` (liste 4) sans le drapeau 0x4000 | oui |
| 8C47A6A0 `TMotorcycle_rel` | `load_rel_file("obj_motorcycle.rel")`, texlist en [0] | oui |
| 8C4EA66C `volopt_center_z` `f32` | 0 ou -5000.0 ; recopié dans `center_z` et `pos_z` | oui |
| 8C5D1A18 `dl_ctrl` | `= &8C5D1994` par `dl_init` ; octets +0x28/+0x2b | oui |
| 8C5D63F0 `v34_train_timer` | somme, `>> 8`, comparée à des seuils selon le débit : pas une minuterie | **non** → `v34_train_accum` (et 8C5D63F8 → `v90_train_accum`) |
| 8C5B8F14 `kmi_bgplane_texture_param` | contexte +0x9c par `kmSetBackGroundRenderState` | oui |
| 8C515CEC `word_select_buffer` | `__nwa__FUl(0x120)` puis `memset` | oui |
| 8C5B90B8 `kmi_frame_render_state` `s32[4]` | valeurs 3, 5, -1, -3 attendues en boucle | oui |
| 8C5B8D8C `kmi_display_mode_flags` | écrit par `kmSetDisplayMode`, bits testés par `kmiFBControl` | oui |
| 8C52A724 `item_buff` | `__nwa__FUl(size)` ou `TmpBufUseReq("TItemBuff")` | oui |
| 8C5B91D4 `kmi_active_list_mask` | `kmiChkActiveListType`, testé par `kmRender` | oui |
| 8C516470 `quest_online_bin_size` | `= prs_decompress(…)` (taille rendue) | oui |
| 8C4EA964 `pl_data_load_slots_used` | +1/-1 par `acquire`/`release`, borne 2 | oui |
| 8C428D5C `leader_stats` | +0 = méthode 0x13 du chef, +4 = `section_id` ; nom de la fonction qui le remplit | oui (contenu de +0 non établi) |
| 8C5D6342 `dp_handshake_flags` `u8` | `|1` par `_dp_monitor_handshake`, `&0xfc` à l'init du data pump | oui |
| 8C47837C `entity_list_count` | 0 / +1 / -1 par `entity_system_reset` / `insert` / `remove` | oui |
| 8C47A760 `TObjContainerIdo_rel` | `load_rel_file("obj_containerido.rel")`, [0] texlist, [1] modèle | oui |

**17/20**, sous le seuil de 18/20 de SC-002. Erreurs : un nom trop précis, un rôle faux, une borne
de tableau fausse (mécanisme `[?]` de [113] : la prochaine adresse référencée était un élément du
tableau). Après ce tirage, toutes les bornes `[?]` restantes ont été relues : quatre ont été
remplacées par la borne de la boucle (`quest_floor_handlers` 18, `darkfalz_effect_objects` 4,
`rader_map_part_buffers` 18, `battle_score_announce` 8), une par le bloc jusqu'à la globale
suivante (`ask_candidate_text`), une réduite à un scalaire (`mdm_port_state`).

## 5. En-têtes de preuve alignés sur `globals.csv`

`build/p28-us2/hdr_globals.py` sur `tests/mwshc/include/*.h` : trois globales sous un nom
d'adresse (les autres écarts sont des vtables, hors `globals.csv`).

| Adresse | Ancien nom | Nom de `globals.csv` |
|---|---|---|
| 8C42D6A0 | `pad_8C42D6A0` (`game.h`) | `pad_system` |
| 8C4794F0 | `dat_8C4794F0` (`item_weapon.h`) | `weapon_render_mode` |
| 8C2F2E0C | `tec_scale_8C2F2E0C` (`item_weapon.h`) | `attack_power_table` (globale nouvelle, `f32[3]` constant : 0.9 1.7 0.5 par type d'attaque, nom local de `TItemWpnDoubleCanon`) |

`pad_system` : quatre unités (`TCameraModeDebugFree`, `TCameraModeDebugOrbit`,
`TCameraModeVoloptCore`, `TObjResultWin`) incluent `game.h` et déclarent leur propre
`extern PadSystem pad_system` (autre vue du même objet). Garder la déclaration dans `game.h`
casserait leur compilation. Elle passe dans un nouvel en-tête `include/pad.h`, inclus juste après
`game.h` par les 16 unités qui lisaient `pad_8C42D6A0`. Les quatre unités ne changent pas.

Le renommage touche 57 sources de `tests/mwshc/units/` (renommage du symbole seulement, plus la
ligne `#include "include/pad.h"` pour 16 d'entre elles) ; liste : `build/p28-us2/units-touched.txt`
(rappelée dans le rapport). `tools/run_proofs.sh` complet : 935 fichiers, 934 conformes, 7 001
fonctions identiques à l'octet. Le seul échec,
`tests/mwshc/units/draw_network_wait_indicator_parts.cpp`, est un fichier non suivi de l'US1 en
cours (absent de mes modifications, sans aucun des trois noms).

## 6. Impasses

- **8C2EE530** (75 accès, `.data`) : garde testée avec `challenge_mode_ctrl`, sens toujours non
  établi.
- **Tableaux de `.data` modifiés** (8C30ED28 `TCameraCtrl *`, 8C31EB2C) : inchangé, le contrôle de
  constance interdit le tableau.
- **Fonction 0x13 du joueur** (+0 de `leader_stats`) : non identifiée.
- **IME japonais** : 8C4F96E0 (41 accès), 8C501364, 8C4F4468 : rôles non séparés.
- **Statiques modem** : les octets de drapeaux (`dp_*_flags`, `wa_train_flags`) sont nommés par
  les fonctions qui les touchent ; le sens de chaque bit n'est pas établi.
- **Tables à pas fixe sans borne** (8C5B98E0 routes IP, 8C5B950C ARP, 8C4EBDF0/8C4EBE00/8C4EBE10
  `photon_chain_*` pas 9 mots, 8C4E875C/8C4E8760 cibles de Gyaranzo) : un élément est cité seul,
  la borne par adresse voisine échoue ; non nommées.
- **8C4EAE58/8C4EAE68** : tables de paramètres de bataille de De Rol Le, en conflit apparent avec
  `TBoss2DeRolLe_bp_table` (8C4EAE6C) ; non nommées.
- 8C4E8754 (`syMalloc_wrap(0xc)` de Gyaranzo) : nom pris par `TObjEneGyaranzo_model` (8C4E86BC) ;
  rôle propre non établi, non nommée.

## Fichiers

- `symbols/globals.csv` : +324 lignes (`analysis`, `probable`, note `docs/117`).
- `docs/117-globals-5.md` : ce document.
- `docs/45-codegen-patterns.md` : inchangé (aucun idiome SH-4 nouveau).
- `tests/mwshc/include/game.h`, `tests/mwshc/include/item_weapon.h` (renommages),
  `tests/mwshc/include/pad.h` (nouveau).
- 57 sources de `tests/mwshc/units/` (renommage, liste dans le rapport).
- Travail non versionné : `build/p28-us2/` (outils, `game.txt`, `skip.txt`, exports `decomp-*`,
  `ghidra-pristine`, sauvegarde des unités avant renommage `units-backup/`).
