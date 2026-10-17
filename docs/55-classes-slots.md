# 55 — Classes et slots restants (phase 12, US4)

_2026-10-18. Chantier US4 de `specs/011-units-fields-feedback/` (SC-004, research R4). Copie
Ghidra de mesure : `build/ghidra-p12-5`._

Suite de [46](46-class-names.md) (noms de classes) et de [42](42-slot-names.md) /
[49](49-slots-units.md) (rôles des slots). Mêmes règles : deux indices indépendants au moins,
nom inventé marqué comme tel, pas de collision, pas de nom en cas de doute.

## Résultat

| Mesure | Avant | Après | Objectif |
|---|---:|---:|---|
| Vtables nommées (`class-hierarchy.csv`) | 973 (84,6 %) | **1 044 (90,8 %)** | +60 → **+71** |
| Vtables sans nom | 177 | **106** | — |
| Lignes de `symbols/analysis-classes.csv` | 100 | **171** | — |
| … dont variable de nom orpheline | 73 | **76** (+3) | — |
| … dont nom de rôle inventé (marqué) | 23 | **91** (+68) | — |
| Lignes de `symbols/slot-names.csv` | 195 | **267** (+72) | — |
| Noms `_vNN` de `functions.csv` remplacés (`method-names.csv` régénéré) | 0 / 264 | **104** | ≥ 100 |
| Export Ghidra : noms `_vNN` (motif `_v\d{2,3}$`) | 264 | **160** | — |
| Export Ghidra : noms à suffixe `_v\d+` (avec `send_*_v2`…) | 278 | 174 | — |
| Export Ghidra : noms à préfixe `vt8C…` | 668 | **382** | — |
| … vtables encore citées en préfixe | 172 | 106 | — |
| Auto-contrôle classes (20, graine 2026) | — | **18/20** strict, 20/20 cohérents | ≥ 18/20 |
| Auto-contrôle slots (20, graine 2026) | — | **20/20** | ≥ 18/20 |

- **Mesure réelle** : sur `build/ghidra-p12-5`, `ApplyHierarchy.java` (241 noms au premier
  passage, 10 au second), `ApplyMethodNames.java` (154 puis 5) puis `ExportFunctions.java` vers
  le scratchpad. Les 104 `_vNN` remplacés dans `method-names.csv` le sont aussi dans l'export.
- **`class_hierarchy.py --validate`** : 0 cycle, 0 violation de slots, 0 objet des dumps non
  conforme. Accord phase 1 inchangé (142/148 ; 144/148 à l'exécution).
- **Déterminisme** : deux exécutions de `class_hierarchy.py` et de `pso_gc_match.py` donnent des
  fichiers identiques (`cmp`). Aucun nom en double dans `method-names.csv`.
- `tools/class_hierarchy.py` et `tools/pso_gc_match.py` n'ont pas été modifiés : les deux
  fichiers d'entrée suffisent. `name_functions.py` n'a pas été lancé.

## Méthode

### Classes

1. **Variables de nom orphelines** (P4.21, P4.22 de [45](45-codegen-patterns.md)). Trois des 24
   variables restantes trouvent leur classe :
   - `TBgmVolOfs` (8C34D598) → vt8C28D278. Fenêtre `TObjTagChallenge` … `TItemDisconnectCtrl`.
     Le `run_task` ramène `snd_set_bgm_volume_offset` à 0 puis détruit la tâche ; le créateur
     8C26A418 pose ce décalage.
   - `TSetEvtScriptCore` (8C3254F8) → vt8C27D5D0. Seule vtable entre `TBoss2LaserLight`
     (8C27D5B4) et `TSetEvtScriptTest` (8C27D5EC). Son code est dans l'unité des événements de
     set (`map_sets_*` avant, `set_events_*` après). docs/46 hésitait avec vt8C27D598, qui précède
     `TBoss2LaserLight` : l'ordre l'exclut.
   - `TObjHotEyeLine` (8C347938) → vt8C2881A0. Trois candidates ; seule vt8C2881A0 est une fille
     de `TObjColli` (préfixe `TObj`). Son rôle concorde : segment devant le joueur, tracé par
     `debug_draw_line_stub` en mode combat.
2. **Rôle** (68 noms inventés). Deux indices : le créateur (nom établi, table de créateurs,
   `switch` de fabrique) et le corps (appels nommés, chaînes, constantes). Le style suit les noms
   voisins (`TAd…` pour les écrans frontaux, `TTec…` pour les techniques, `TItemTimer…` pour les
   filles de `TItemTimerEvent`).
3. Contrôle de collision : aucun nom n'existe déjà dans `class-hierarchy.csv`, `classes.csv` ni
   `vtables.csv`, ni en double dans le fichier.

### Slots

Méthode de [42](42-slot-names.md) : appelants (appel virtuel `vtable[slot+2]`), corps des
redéfinitions, constantes. Une ligne par classe qui **définit** le slot. Deux cas obligent à
répéter la ligne :

- les filles de `TObjEneDD_ST` déclarent chacune leurs slots 110 et 111 : `TObjEneDD_ST`
  s'arrête au slot 109, et les deux mots nuls qui suivent sont l'en-tête de la vtable suivante
  (docs/45 P4.12, ajout) ;
- les champs du menu de debug (8C26D1BC, 8C26D1DC, 8C26D1FC) ont pour base la vtable abstraite
  vt8C26D21C, absente de `vtables.csv` : chacun est une racine (docs/45 P4.12, ajout).

## Classes nommées (71)

Les indices complets sont dans la colonne `note` de `symbols/analysis-classes.csv`.

| Famille | vtables → classes | Indices principaux |
|---|---|---|
| Variables orphelines | 8C28D278 `TBgmVolOfs`, 8C27D5D0 `TSetEvtScriptCore`, 8C2881A0 `TObjHotEyeLine` | voir ci-dessus |
| Caméra (table 8C30ED28, créateurs 8C30ED54) | 8C270F84 `TCameraModeBase`, 8C271178 `TCameraModePlayer` (entrée 0), 8C2710DC `TCameraModeDemo` (2), 8C270F50 `TCameraModePad` (4), 8C271074 `TCameraModeFixed` (6), 8C274550 `TCameraModeBoss1Dragon` (8), 8C282280 `TCameraModeVolopt` (9), 8C271058 `TCameraPan` | entrée de table ; `camera_set_fixed_view` → mode 6 ; `boss1_dragon_get_camera_points` ; `volopt_core_get_active` ; `camera_start_pan` |
| Fondus d'écran | 8C271D08 `TScreenFade`, 8C271CEC `TScreenFadeOut`, 8C271CD0 `TScreenFadeIn`, 8C271CB4 `TScreenFadeHalf`, 8C27C4B0 `TVoloptFadeIn`, 8C27C4CC `TVoloptFadeOut` | polygone 2D plein écran ; alpha +8 → 255, −8 → 0, +2 → 128 ; créateurs (sortie de scène, entrée d'écran, mort, Vol Opt) |
| Parties de fenêtre (`window_parts_create`) | 8C272C8C `TWindowPart`, 8C272CA0 `TWindowPartTexture` (type 1), 8C272CCC `TWindowPartText` (type 3), 8C27D308 `TWindowPartModel` (type 8), 8C283400 `TWindowPartNumber` | `switch` sur le type ; `njDrawQuadTexture`, `font_draw_string_clipped`, `njCnkSimpleDrawObject`, `stat_line_part_draw_number` |
| Effets de technique | 8C2712AC `TTecAntiEff`, 8C271354 `TTecDebandEff`, 8C2714A8 `TTecJelinEff`, 8C2716E4 `TTecRestaEff`, 8C27174C `TTecSiftaEff`, 8C27178C `TTecZaruaEff`, 8C2713E4 `TTecGiFoieEff` | seul créateur `TTec*_on_hit_target` / `TTecGiFoie_ctor` ; particules liées à la cible |
| Effets divers | 8C27126C `TPlayerReviveEff`, 8C27161C `TLightFlash`, 8C26CE84 `TRevivableEffect`, 8C288BAC `TLensFlare`, 8C26CEBC `TLobbyArrow`, 8C26C748 `TLightListClear` | créateurs (`player_phase_revive_enter`, `player_show_level_up`…) ; `entity_light_set` ; `lobby_arrow_get_color_index` ; listes de lumières 8C428DFC/8C42937C |
| Écrans | 8C273528 `TTitleScreen`, 8C2734F0 `TAdNetModeSelect`, 8C27350C `TAdDifficultySelect`, 8C2833E4 `TAdOnlineFeeNotice`, 8C283508 `TAdOverwriteNotice`, 8C28C938 `TAdServerRules`, 8C27FAC0 `TDisplayTest` | `game_mode_title_init` ; `frontend_screen_create_requested` / `frontend_screen_goto_vt…` ; fonctions `net_mode_select_*`, `difficulty_select_*`, `online_fee_notice_*`, `overwrite_save_notice_*`, `server_rules_notice_*`, `display_test_*` |
| Fin du jeu | 8C27349C `TEndingCtrl`, 8C283E14 `TEndingBack`, 8C283BE0 `TObjPlayerEnding` | `game_mode_ending_init` ; `ed_512kabe_*` ; `PlyEndingMotionData.cpt` |
| Bases d'objets posés | 8C28103C `TObjCityDoor`, 8C282688 `TObjCity_Season`, 8C277D98 `TOHangceilingCave01Base`, 8C2735E8 `TODoorBase`, 8C273B64 `TOFenceAncientBase`, 8C2735A0 `TODecorBase`, 8C2790A8 `TPhotonBlastBase` | parents des classes nommées (`ctor` appelé par leurs constructeurs ou `create`) et slots d'automate |
| Objets et quêtes | 8C27B620 `TPhotonLineBlast`, 8C27B798 `TQuestData`, 8C27FBF4 `TObjEvtPlayerLoader` | `TPhotonLine_*` ; `quest_script_create` et répertoire `QUEST` ; `TObjEvtPlayer_run_task`, `npcplayerchar.dat` |
| Chargement des objets | 8C27DD28 `TItemAfsReader`, 8C27DD18 `TItemTextureAfs`, 8C27DD08 `TItemModelAfs`, 8C27DCEC `TItemTextureRequest` | `item_texture_afs_create` (`ItemTexture.afs`, `ItemModel.afs`) ; `item_texture_request` |
| Minuteries d'équipement | 8C283F3C `TItemTimerTPRegen`, 8C283F60 `TItemTimerHPRegen`, 8C283F84 `TItemTimerTPDrain`, 8C283FA8 `TItemTimerHPDrain`, 8C283ED0 `TItemTimerArmorParticle` | `on_tick` : `entity_add_tp/hp`, `entity_subtract_tp/hp`, particule ; installeurs `*_on_equip` |
| Divers | 8C275348 `TMaterialFade`, 8C26D0F8 `TQuadSpriteBase`, 8C270DAC `TUdpPingSocket`, 8C270DDC `TDemoCtrl`, 8C26D1BC `TDebugEditHex`, 8C26D1DC `TDebugEditInt`, 8C26D1FC `TDebugEditFloat` | slots déjà nommés ; parent des `TQuadSprite*` ; `Ping time %d msec` ; `demo_update_record_replay` ; preuve `units/vt8C26D1BC.cpp` |

## Slots nommés (72 lignes, 104 fonctions)

| vtable (classe) | slots | Indice principal |
|---|---|---|
| 10 filles de `TObjEneDD_ST` et `TObjEneBm3FlyNest` | 110 (109) `update_edit_mode`, 111 (110) `render_edit_mode` | `run_task` et `render` : `if (is_edit_mode() == 0) {…} else vtable[0x70/0x71]` ; De Rol Le teste l'objet sélectionné (8C090460) |
| 8C26D23C `TObjAction` | 15 `add_exp`, 17 `get_level`, 18 `snap_to_floor`, 19 `snap_point_to_floor`, 20 `is_my_update_frame`, 62 `cure_poison`, 63 `cure_paralysis`, 64 `reset_all_status`, 72 `revive`, 74 `pick_up_item`, 76 `get_node_point`, 78 `process_attack_hits`, 80 `recalc_stats`, 81 `send_state_update`, 82 `charge_photon_blast`, 83 `drain_photon_blast`, 84 `add_photon_chain`, 85 `send_status_change` | `stats+0x1C` (EXP) et `+0x18` (niveau) ; `csnVectorUnder` ; statuts 0x0F/0x10 (newserv) et `TItemObjRecovery_use` ; bit 0x800 ; `photon_gauge_*` ; `enemy_send_state_6x0A` ; sous-commande 0x0C |
| 8C270F84 `TCameraModeBase` | 5 `apply_request`, 6 `activate`, 7 `set_target_player`, 10 `apply_view` | `TCameraCtrl_update_behaviour` ; `camera_set_mode` (+0x20) ; `camera_set_target_player` (+0x24) |
| 8C26D1BC/1DC/1FC (`TDebugEdit*`) | 1 `reset_value`, 2 `move_cursor`, 3 `add_at_cursor`, 4 `draw`, 5 `draw_with_cursor` | preuve `units/vt8C26D1BC.cpp` |
| 8C28103C `TObjCityDoor` | 15 `is_player_near`, 16 `update_closed`, 17 `update_closing`, 18 `update_opening`, 19 `update_open`, 20 `play_close_se`, 21 `play_open_se`, 22 `update_state` | automate `f_00E4` du slot 22 ; sons 0x40004/0x40005 |
| 8C2790A8 `TPhotonBlastBase` | 15 `begin_scene`, 16 `end_scene` | appelés par les ctors/dtors des photon blasts ; brouillard, caméra, `tl_05` |
| 8C278560 `TObjFogCollision` | 14 `clamp_params`, 15 `print_edit_info` | bornes 0..0x3F / 0..0xFF ; `Param No`, `LINK : ON/OFF` |
| 8C27DD28 `TItemAfsReader` | 1 `process_loaded_data` | état 4 de `item_texture_afs_update` (`mov.l @(20,r4),r0 ; mov.l @(12,r0),r0`) |
| 8C274DB4 `TRadPtcl` | 5 `place_particle` | `TRadPtcl_run_task` ; `rand` ; sol pour `TDeadPtcl` |
| 8C272C30 `TWindowBase` | 5 `get_draw_rect` | `TWindowBase_render` passe le résultat à `draw_frame` et `window_parts_render` |

## Impasses

- **Variables orphelines restantes** (21) :
  - `TTeamName` (8C34D6A0) : la seule candidate, vt8C28D358 (saisie au clavier), suit
    `TObjDeadListWin` dans le code et les vtables, alors que la variable le précède (docs/45
    P4.22, contre-exemple). Non nommée.
  - `TBattleParamCtrl` (8C325050) : ses candidates de docs/46 (vt8C27C4B0, vt8C27C4CC) sont des
    fondus d'écran de Vol Opt. Le nom ne leur va pas ; elles sont nommées par leur rôle.
  - `TTecCtrl`, `TObjEneRe2Flower_EffCurse`/`EffPreExpl`, `TBoss2BoneMask`/`BreakParts_Shell`,
    `TSearchItemPutPos`, `TSGCtrl` : rien de nouveau depuis docs/46.
  - Sans classe : `TBinModel`, `TFileServer`, `TObjWarp`, `TCMPeri`, `TFileLoading`,
    `TItemTableCtrl`, `TItemCondition`, `TGStream`, `TItemEnemyExplosion`, `TItemEffExplosion`.
- **Rôles clairs non nommés** : écran de mot de passe vt8C2829B8 (docs/46) ; caméras 1, 3, 7, 10
  (vt8C2710A8, vt8C271144, vt8C271110, vt8C2822B4) ; particules vt8C271234 et filles ; filles de
  `TItemTimerEvent` à tirage (`rand`) de Muramasa, Seal Nodachi, Freeze Beam, et 8C283F18 ;
  tâches de sons de techniques (vt8C2715C8, vt8C2715E4) ; six tâches 8C27824C…8C2782D8 du même
  créateur 8C0AF9C4 ; vt8C26C780 (nom résiduel `TLoadCtrl` des dumps) ; vt8C2845A8 (laissée par le
  lecteur J : heure Internet, crée vt8C2845C4 « Good Bye »).
- **Slots laissés** : `TObjAction` 21, 43, 52, 65, 73, 75, 77, 79 (un seul corps ou rôle
  incertain) ; caméra 8, 9, 11, 12, 13 (appelants internes sans rôle lisible) ; `vt8C272D20`
  91–93, 97 ; `TObjEneMe1Canadin` et `TObjEneMe3Shinowa` 110–123 (machines d'état propres) ;
  `TBoss2Mine` 109–115 et `TBoss2Joint` 109–110 (répartis par phase : `run_phase` appelle
  `vtable[0x6f + phase]`, sens des phases non établi) ; `TObjMesBase` 15–16 (deux corps vides,
  un offre la cible) ; `TItemWpnOriginalName` 59.

## Auto-contrôle (graine 2026)

`random.Random(2026).sample` : 20 des 71 lignes de classes ajoutées, puis 20 des 104 fonctions
renommées. Chaque élément est relu dans `build/decomp` et le désassemblage.

**Classes**

| vtable | classe | relecture | verdict |
|---|---|---|---|
| 8C2712AC | `TTecAntiEff` | seul créateur `TTecAnti_on_hit_target` ; ctor : particules sur la cible ; `run_task` se détruit (note corrigée) | ✔ |
| 8C283508 | `TAdOverwriteNotice` | `overwrite_save_notice_*`, `buIsExistFile` | ✔ |
| 8C283ED0 | `TItemTimerArmorParticle` | `on_tick` 8C223E18 : particule liée au joueur visible | ✔ |
| 8C288BAC | `TLensFlare` | quads additifs projetés ; nom tenu par le rôle seul | ≈ |
| 8C282280 | `TCameraModeVolopt` | installée par 8C1D0074 (entrée 9) ; `volopt_core_get_active` | ✔ |
| 8C27C4B0 | `TVoloptFadeIn` | alpha −8 jusqu'à 0, puis 8C4EC424 = 1 | ✔ |
| 8C27DD18 | `TItemTextureAfs` | `item_texture_afs_create` : `ItemTexture.afs` | ✔ |
| 8C27350C | `TAdDifficultySelect` | `difficulty_select_*` | ✔ |
| 8C2833E4 | `TAdOnlineFeeNotice` | `online_fee_notice_*` | ✔ |
| 8C275348 | `TMaterialFade` | slots `fade_in`/`fade_out`/`begin_material` (docs/49) | ✔ |
| 8C271CD0 | `TScreenFadeIn` | alpha −8 jusqu'à 0 ; créé à l'entrée des écrans | ✔ |
| 8C2735E8 | `TODoorBase` | parent des `TODoorAncient*` | ✔ |
| 8C273528 | `TTitleScreen` | `run_task` : `title_menu_read_input` | ✔ |
| 8C27DCEC | `TItemTextureRequest` | `run_task` pilote les lecteurs 8C4ECE18/8C4ECE1C | ✔ |
| 8C2790A8 | `TPhotonBlastBase` | parent des 7 `TPhoton*` | ✔ |
| 8C27FBF4 | `TObjEvtPlayerLoader` | `npcplayerchar.dat`, `TObjPlayer_create` | ✔ |
| 8C277D98 | `TOHangceilingCave01Base` | parent des trois `TOHangceilingCave01*` | ✔ |
| 8C2735A0 | `TODecorBase` | base large (décor, portes, barrières) ; nom générique | ≈ |
| 8C272CA0 | `TWindowPartTexture` | type 1 de `window_parts_create` | ✔ |
| 8C282688 | `TObjCity_Season` | parent des cinq `TObjCity_Season_*` | ✔ |

Résultat : **18/20** confirmés, 2 cohérents mais tenus par un rôle général. Une note fausse a
été corrigée (`TTecAntiEff` : les particules sont créées par le constructeur), ainsi que trois
notes voisines (`TTecJelinEff`, `TTecRestaEff`, `TPlayerReviveEff`).

**Slots**

| Fonction | Nouveau nom | Relecture | Verdict |
|---|---|---|---|
| 8C025570 | `TObjPlayer_recalc_stats` | `entity_compute_derived_stats` puis bornes PV/PT | ✔ |
| 8C043C48 | `TObjAction_snap_point_to_floor` | `csnVectorUnder` sous le point r5 | ✔ |
| 8C0A66E8 | `TCameraModePlayer_apply_request` | lit r5 (0/1) comme l'appelant | ✔ |
| 8C0A6734 | `TCameraModePlayer_set_target_player` | angle du joueur + 0x8000 | ✔ |
| 8C137134 | `TObjFogCollisionSwitch_print_edit_info` | `njPrint` des paramètres | ✔ |
| 8C0245A4 | `TObjPlayer_snap_to_floor` | slot 19 avec `&pos_x` | ✔ |
| 8C04326C | `TDebugEditInt_draw_with_cursor` | preuve ; couleur 2 sur le chiffre | ✔ |
| 8C107908 | `TRadPtcl_place_particle` | `rand`, position | ✔ |
| 8C136C18 | `TObjFogCollision_clamp_params` | borne `fog_entry_no` | ✔ |
| 8C0D45A8 | `TObjEneRe7Berura_update_edit_mode` | appelé en mode édition ; ne fait que le test de sélection | ✔ |
| 8C065138 | `TObjEneBm5Wolf_render_edit_mode` | appelé en mode édition ; dessin d'aperçu | ✔ |
| 8C1C2420 | `TObjCityDoor_Warp_update_opening` | son d'ouverture puis slot 15 | ✔ |
| 8C0DC9A0 | `TWindowBase_get_draw_rect` | `window_rect_info_get` + effets | ✔ |
| 8C0CB5C4 | `TObjEneRe4Sorcerer_render_edit_mode` | appelé si `is_edit_mode() == 1` | ✔ |
| 8C1C1DC4 | `TObjCityDoor_update_closed` | joueur proche → état 1, slot 21 | ✔ |
| 8C1C1F70 | `TObjCityDoor_update_state` | `switch` sur l'état | ✔ |
| 8C1C1F58 | `TObjCityDoor_play_open_se` | `snd_play_se(0x40004)` | ✔ |
| 8C0A5870 | `TCameraModeDemo_apply_view` | pose la caméra Ninja (8C47F984) | ✔ |
| 8C1C1F00 | `TObjCityDoor_update_open` | plus de joueur → état 3, slot 20 | ✔ |
| 8C0F74F4 | `TObjEneDf2Bringer_render_edit_mode` | appelé en mode édition | ✔ |

Résultat : **20/20**. Biais : 10 des 20 tirages sont des slots à une ou deux implémentations.

## Patterns versés dans docs/45

| Pattern | Apport | Preuve |
|---|---|---|
| P4.12 | base abstraite absente de l'inventaire (vt8C26D21C) : ses filles sont des racines | **prouvé** `units/vt8C26D1BC.cpp` |
| P4.12 | deux mots nuls après le dernier slot = en-tête suivant (`TObjEneDD`, slots 110/111 des filles de `TObjEneDD_ST`) | observé |
| P4.22 | classe construite sans écriture du nom (`TBgmVolOfs`) ; fenêtre lue par l'ordre des vtables (`TSetEvtScriptCore`, `TObjHotEyeLine`) ; contre-exemple d'ordre (`TTeamName`) | observé |

## Points à vérifier par l'agent principal

- Après régénération complète, `ApplyMethodNames` doit annoncer environ 104 noms de slots de
  plus, et `ApplyHierarchy` les préfixes des 71 classes (`vt8C…_` → `<Classe>_`).
- `name_functions.py` n'a pas été lancé. Il peut ajouter des noms `ctor-init` ou changer des
  préfixes `vt<ADDR>_` d'`analysis-names.csv` pour les 71 classes (docs/46, 2ᵉ passage).
- Les noms de classes inventés entrent dans les types (`gen_types.py`, `class-layouts`) :
  `TObjCityDoor`, `TScreenFade`, `TCameraModeBase`… remplacent `vt8C…` dans `build/decomp`.
- Aucune autre donnée n'a été touchée. Aucun commit, pas de `git stash`.

## Fichiers

- `symbols/analysis-classes.csv` : 71 lignes ajoutées.
- `symbols/slot-names.csv` : 72 lignes ajoutées.
- `symbols/class-hierarchy.csv`, `symbols/method-names.csv` : régénérés.
- `docs/45-codegen-patterns.md` : ajouts à P4.12 et P4.22.
- `docs/55-classes-slots.md` : ce document.
