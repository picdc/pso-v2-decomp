# 65 — Slots et classes restants, 2 (phase 14, US4)

_2026-10-18. Chantier US4 de `specs/013-fpscr-islands-units/` (SC-004). Copie Ghidra de
mesure : `build/ghidra-p14-4`._

Suite de [55](55-classes-slots.md). Mêmes règles qu'en [42](42-slot-names.md) et
[46](46-class-names.md) : deux indices indépendants au moins, nom inventé marqué
« nom de role; invente », pas de collision, pas de nom en cas de doute.

## Résultat

| Mesure | Avant | Après | Objectif |
|---|---:|---:|---|
| Noms `_vNN` de `functions.csv` remplacés (`method-names.csv` régénéré) | 0 / 160 | **92** | ≥ 80 |
| Export Ghidra (`build/ghidra-p14-4`) : noms `_vNN` (motif `_v\d{2,3}$`) | 160 | **68** | — |
| Export Ghidra : noms à préfixe `vt8C…_` | 377 | 206 | — |
| … vtables encore citées en préfixe | 101 | 62 | — |
| Vtables nommées (`class-hierarchy.csv`) | 1 044 (90,8 %) | **1 087 (94,5 %)** | +40 → **+43** |
| Lignes de `symbols/analysis-classes.csv` | 171 | **214** (+43) | — |
| Lignes de `symbols/slot-names.csv` | 267 | **316** (+49) | — |
| Auto-contrôle slots (20, graine 2026) | — | **20/20** | ≥ 18/20 |
| Auto-contrôle classes (20, graine 2026) | — | **19/20** strict, 20/20 cohérents | ≥ 18/20 |

- **Chiffre de départ** : la spec annonçait environ 300 `_vNN`. `symbols/functions.csv` (HEAD)
  n'en compte que 160 (172 avec les `send_*_v2`). Les 92 remplacements valent sur ces 160.
- **Mesure réelle** : `ApplyHierarchy.java` (144 noms au premier passage, 4 au second),
  `ApplyMethodNames.java` (128 puis 4) puis `ExportFunctions.java` vers le scratchpad. Les
  92 noms remplacés dans `method-names.csv` le sont aussi dans l'export. 257 noms changent en
  tout (préfixes de classe compris).
- **`class_hierarchy.py --validate`** : 0 cycle, 0 violation de slots, 0 objet des dumps non
  conforme. Accord phase 1 inchangé (142/148 ; 144/148 à l'exécution).
- **Déterminisme** : deux exécutions de `class_hierarchy.py` et de `pso_gc_match.py` donnent des
  fichiers identiques (`cmp`). Aucun nom en double dans `method-names.csv`. Aucun conflit
  `slot-names` au journal.
- `tools/class_hierarchy.py` et `tools/pso_gc_match.py` n'ont pas été modifiés.
  `name_functions.py` n'a pas été lancé.

## Méthode

Outils du scratchpad (non versionnés) :

- liste des slots propres d'une vtable, des redéfinitions d'un slot dans la descendance ;
- recherche des appels virtuels `vtable[slot+2]` dans `build/decomp`, puis dans le
  désassemblage (motifs de P4.13 : `mov.l @(24,rX),r0` puis `mov #off,r2` ou `mov.l lit,r2`,
  `add r0,r2`, `jsr`), car l'export C des ennemis est souvent vide (P6.1, FPSCR) ;
- résumé d'une fonction : appels nommés, globales, chaînes, constantes de ses literal pools ;
- appelants d'une adresse par les literal pools (constructeurs, `create`).

Indices recherchés, comme en [42] : l'appelant dit **quand** le slot sert (phase de
`run_phase`, branche `is_edit_mode`, ordre dans `render`) ; les corps des redéfinitions disent
**ce qu'il fait**. Pour les classes : créateur (switch de fabrique, table de création, type de
`window_parts_create`), puis corps (appels, sons, chaînes).

## Slots nommés (49 lignes, 92 fonctions)

Les notes complètes sont dans `symbols/slot-names.csv` (préfixe « phase 14 »).

| vtable (classe) | slots | Indice principal |
|---|---|---|
| 8C270A44 `TObjEneMe1Canadin` (+ `CanadinLeader`) | 110 `choose_attack`, 111 `set_model`, 112 `spawn_members`, 113 `handle_orders`, 114 `has_no_members`, 117 `state_dead`, 118 `set_glow_material`, 119 `update_edit_mode`, 120 `render_edit_mode`, 121 `can_attack_target`, 122 `remove_member` | phases 6/7 ; `model`/`texlist` ; création des membres (Leader) ; drapeaux d'ordre 0x20/0x40 → phases 10/11 ; phase 13 de `run_phase` ; `glow_color` ; `is_edit_mode` ; appels sur `group_leader` (+0x1EC, +0x1F0) |
| 8C272A00 `TObjEneMe3Shinowa` (+ `Real`, `Mirage`) | 110 `check_attack_hit`, 112 `end_attack`, 113 `draw_shadow`, 114 `begin_draw_model`, 115 `end_draw_model`, 117 `update_attack_traces`, 118 `state_start`, 122 `update_edit_mode`, 123 `render_edit_mode` | phase 6 (attaque : `TAttackTrace_reset`) ; ordre des appels dans `render` ; `run_phase` case 0 ; branches `is_edit_mode` |
| 8C272D20 `TObjEnePackBase` | 91 `update_attack_trace`, 92 `spawn_death_effect`, 93 `play_move_se`, 97 `play_flee_se` | phase 5 ; phase 8 ; image 0 du mouvement ; entrée de `pack_enemy_state_flee` |
| 8C273A2C `TOQuestTriggerBase` | 16 `update_activation`, 17 `update_animation` | mode +0x100 (proximité / interrupteur) ; `spin_angle` de la capsule |
| 8C2753DC, 8C2753B8 (`TAttackTrace_*`) | 5 `add_point_pair` | paire de points ajoutée (16 au plus) ; appelée par Shinowa et les meutes |
| 8C27475C `TOMine` | 89 `update_triggered_static`, 90 `update_triggered_chain`, 91 `update_triggered_homing`, 92 `play_explosion_se`, 95 `select_triggered_mode` | sous-état +0x354 de la phase 3 ; slot 97 des autres mines du groupe ; poursuite de la cible ; SE 0x40012/0x40011 |
| 8C270F84 / 8C271178 (caméras) | 9 `init_view` ; 12 `reset_view`, 13 `set_target_angle` | `TCameraModePlayer_ctor` ; fov et `njSetCamera` ; angle du joueur + 0x8000 ; +0xA0 |
| 8C27B210 `TBoss2Mine` | 109..113 `state_start/move/armed/explode/destroyed`, 114 `update_edit_mode`, 115 `render_edit_mode` | `run_phase` phases 0..4 (P4.13, ajout) ; `on_death` → phase 4 ; explosion : particules, `attack_probe_strike_at_owner`, SE 0x30005 |
| 8C26DCDC `TObjEneDD` | 90 `update_immobilizing_status`, 108 `land_on_floor` | OU des slots 45/49/48 ; slot 18 `snap_to_floor` et normale du sol |
| 8C26E500 `TItem`, 8C26E5CC `TItemWeapon`, 8C288070 `TItemWpnOriginalName` | 40 `on_reequip`, 41 `get_weapon_kind` ; 58 `apply_hit` ; 59 `start_attack_effect` | `player_mag_reequip` ; `weapon_kind` ; `TItemAttacker_resolve_hit` ; tête de `on_attack` |

Lignes sur une vtable qui **ajoute** le slot (P4.12, ajout) : `TAttackTrace_Polygon` et
`_Texture` (slot 5), `TCameraModePlayer` (12, 13), `TItemWpnOriginalName` (59).

## Classes nommées (43)

Les indices complets sont dans la colonne `note` de `symbols/analysis-classes.csv`.

| Famille | vtables → classes | Indices principaux |
|---|---|---|
| Propositions de docs/58 | 8C272D20 `TObjEnePackBase`, 8C273A2C `TOQuestTriggerBase` | ctors des filles ; arbre de meute / `TQuestThread` et étiquette +0x110 |
| Écrans frontaux | 8C2844D8 `TAdHardwareRegister`, 8C2844F4 `TAdServerNotice`, 8C2734B8 `TAdOptions` | `frontend_screen_goto_*` ; `hw_register_screen_*` ; `server_notice_screen_*` ; `TWindowOptionCtrl` |
| Incantation des techniques | 8C278268 `TTecCastFire`, 8C278284 `TTecCastIce`, 8C27824C `TTecCastThunder`, 8C2782A0 `TTecCastLight`, 8C2782BC `TTecCastSupport`, 8C2782D8 `TTecCastDark` | table de sauts de `technique_spawn_cast_effects` (techniques 0–2, 3–5, 6–8, 9/15/16/17, 10–14, 18, numérotation de `technique_create_effect`) ; SE 0x2001B..0x20020 |
| Bases de techniques | 8C271724 `TTecProjectileBase`, 8C271314 `TTecTargetPointBase` | ctors des filles ; `tech_projectile_advance` / `tech_effect_move_toward_target` |
| Effets de techniques | 8C271468 `TTecGrantsEff`, 8C272410 `TTecZondeBolt`, 8C27152C `TTecLukerEff` | créateurs `TTecGrants_run_task`, `TTecZonde`/`TTecGiZonde`, `TTecLuker_open_telepipe` |
| Sons | 8C2715E4 `TDelayedSe`, 8C2715C8 `TTimedSe` | délai puis `snd_play_se_at_pos` ; son joué au ctor, arrêté au dtor |
| Minuteries d'équipement | 8C283E88 `TItemTimerMuramasaCurse`, 8C283EAC `TItemTimerSealNodachiCurse`, 8C283EF4 `TItemTimerFreezeBeam`, 8C283F18 `TItemTimerPBCharge` | installeur (`start_equip_effect` de l'arme, `TItemProUnit_on_equip`) ; `on_tick` (slot 25 avec l'attaque 18/17 ; `inflict_freeze` ; `charge_photon_blast`) |
| Largage d'objets | 8C27B6AC `TItemDropTask`, 8C27B674 `TItemDropFromPlayer` | `item_drop_task_update` ; `item_drop_queue_add(_many)` |
| Caméras | 8C271144 `TCameraModeDebugFree`, 8C27103C `TCameraTalkView` | entrée 3 (`editor_enter_free_camera`) et `PERS = %d` ; comptoirs des boutiques et `TObjNpcBase_update_talk` |
| Parties de fenêtre | 8C275580 `TWindowPartBlank`, 8C272CB8 `TWindowPartSmallText`, 8C27E17C `TWindowPartShortcut` | types 0, 4 et 9 de `window_parts_create` (table de sauts lue) ; corps du `draw` |
| Particules | 8C271234 `TParticle`, 8C271218 `TParticleOrbit`, 8C271250 `TParticleAttract` | émission de `TParticleCtrl_run_task` (modes 1 et 2) ; angle + cos/sin ; `vec3_step_toward` |
| Objets posés | 8C2883AC `TEffStarLight2D_Base`, 8C288B6C `TLensFlareSwitch` | noms des types 0x1D et 0x1A8 de newserv (`dat-constructor-tables.txt`) ; corps |
| Divers | 8C2845A8 `TAreaClock`, 8C26CA34 `TDebugListWindow`, 8C26CE4C `TQuestKillPlayerTask`, 8C271C98 `TScreenFadeCtrl`, 8C2714E8 `TWarpActivator`, 8C26C9D0 `TPvrWaveTexture`, 8C28357C `TVoloptBgmTrigger`, 8C26C780 `TOnlineIdleWatch` | créateurs uniques nommés ; globale 8C480040 et preuve `units/vt8C271C98.cpp` ; `on_player_action` → +0xE4 ; `snd_set_bgm_archive(3)` ; `char_options_get_inactivity_timeout` |
| Variable orpheline | 8C27E220 `TSGCtrl` | fenêtre des variables de nom et fenêtre du code (P4.22, ajout) |

## Impasses

- **Slots laissés** :
  - `TObjEneMe1Canadin` 115 et 116 (phases 3 et 4) : approche et vol stationnaire, rôles
    proches ; `TObjEneMe3Shinowa` 111 (prédicat qui mène à la phase 5), 116, 119..121
    (phases 14..16 de `Real` et `Mirage`, toutes liées aux mirages, rôles non séparés).
  - `TObjEneDD` 96 (bits 0x700000 des sphères), 103/104 (bits 2 et 4 des sphères, sens
    inconnu), 105 (`game_flags & 0x10`, aucun appelant trouvé).
  - `TCameraModeBase` 8 et `TCameraModePlayer` 11 : appelants sans rôle lisible.
  - `TObjAction` 16, 21, 43, 52, 65, 73, 75, 77, 79 : un seul corps non vide, ou appelants
    introuvables (le balayage du désassemblage confond les receveurs).
  - `TBoss2Joint` 109 (passe en 20 000 PV et crée vt8C27BDE8 au premier coup) et 110 (vide) ;
    `TAttackTrace_*` slot 6 (retire la paire la plus ancienne : un seul indice, aucun appelant
    retrouvé) ; `TOMine` 94 (SE 0x40014 sans appelant) ; `TItem` 24, 28 ; `TItemWeapon` 56 ;
    `TObjMesBase` 15/16 ; `vt8C386530` (zone SDK).
- **Classes laissées** :
  - vt8C2829B8 : écran de mot de passe, jumeau de `TAdLoginPassword` (même clavier ; texte
    `language_text[22]` au lieu de `[23]`, atteint depuis `TAdLoginPassword`). Le rôle propre
    n'est pas séparé.
  - Caméras 1, 7 et 10 (vt8C2710A8, vt8C271110, vt8C2822B4) : aucun appelant de
    `camera_set_mode` avec ces numéros.
  - vt8C2711FC : particule du mode d'émission par défaut ; mouvement libre, nom trop vague.
  - Filles de `TMaterialFade` (vt8C274524, vt8C27531C, vt8C27C1E4, vt8C2834DC) : variantes de
    mélange, pas de rôle distinct sûr.
  - Parties de fenêtre des types 2, 5, 6/7, 10, 11 : dessin lisible, rôle non établi.
  - vt8C28B7A0 / vt8C28B784 : sprites qui grandissent 50 images aux pieds des joueurs
    (empreintes ou remous ?) ; vt8C2845C4 (« biri_ball.nj ») et vt8C284570 de `TAreaClock` ;
    vt8C27B658 et vt8C27B690 (filles de `TItemDropTask` sans créateur clair) ; vt8C27BDCC,
    vt8C27BDE8, vt8C27BE04, vt8C27BDB0 (De Rol Le, docs/46).
- **Variables orphelines** : `TObjWarp` (8C30BADA) précède `TObjWarpBase` dans `.data`, mais la
  candidate de rôle, vt8C2714E8, a son code dans l'unité de `TTecLuker` : ordre contraire, nommée
  par son rôle (`TWarpActivator`). `TFileLoading` (8C313D04) : aucune vtable entre
  `TItemObject` et `TItemProShield`. `TTecCtrl` : reste entre vt8C271314 (nommée par son rôle
  `TTecTargetPointBase`) et vt8C271338. `TTeamName`, `TSearchItemPutPos`, Re2Flower,
  `TBoss2BoneMask` / `BreakParts_Shell` : rien de nouveau.

## Auto-contrôle (graine 2026)

`random.Random(2026).sample` : 20 des 92 fonctions renommées, puis 20 des 43 classes. Chaque
élément est relu dans le désassemblage (l'export C des ennemis est vide).

**Slots**

| Fonction | Nouveau nom | Relecture | Verdict |
|---|---|---|---|
| 8C0914E4 | `TObjEneMe1Canadin_set_glow_material` | `glow_color` → 8C47A92C/930 ; appelé par `render` | ✔ |
| 8C0D5264 | `TObjEneMe3Shinowa_end_draw_model` | slot 7 de +0x404 ; `render` l'appelle après `njPopMatrixEx` | ✔ |
| 8C0F18C8 | `TOQuestTriggerBase_update_activation` | mode +0x100 ; +0x104 rendu | ✔ |
| 8C0F2660 | `TOCapsuleAncient01_update_animation` | `spin_angle += 0x222` ; appelé chaque image | ✔ |
| 8C16644C | `TBoss2Mine_render_edit_mode` | vide ; branche `is_edit_mode` de `render` | ✔ |
| 8C09128C | `TObjEneMe1Canadin_spawn_members` | vide ; le Leader crée ses membres au même slot | ✔ |
| 8C095C5C | `TObjEneMe1CanadinLeader_set_glow_material` | 8C47A924/928 | ✔ |
| 8C165FFC | `TBoss2Mine_state_start` | phase 0 → phase 1 | ✔ |
| 8C166078 | `TBoss2Mine_state_explode` | particules, `attack_probe_strike_at_owner`, SE | ✔ |
| 8C0FDD24 | `TOMine_play_explosion_se` | SE 0x40012 par zone | ✔ |
| 8C0E4F88 | `TObjEnePackBase_update_attack_trace` | vide (base) ; filles : points → trace | ✔ |
| 8C118E54 | `TAttackTrace_Polygon_add_point_pair` | paire rangée, compteur +0x20 | ✔ |
| 8C0FD880 | `TOMine_update_triggered_homing` | avance vers la cible ; sans cible phase 2 | ✔ |
| 8C0E6F30 | `TObjEneDimedian_play_flee_se` | SE 0x30040 | ✔ |
| 8C13EA90 | `TOMineIcon04_play_explosion_se` | SE 0x40011 | ✔ |
| 8C0E5FD4 | `TObjEneBeast_spawn_death_effect` | `enemy_death_effect_e4_on_floor`, `TDeadSpot_create_type2_medium` (note corrigée) | ✔ |
| 8C0966F0 | `TObjEneMe1CanadinLeader_state_dead` | `TBreakUpMdl_create` ; ordre 0x20 aux membres ; slot 114 ; `entity_send_set_entry_cleared` | ✔ |
| 8C021050 | `TItem_get_weapon_kind` | rend 0 | ✔ |
| 8C166074 | `TBoss2Mine_state_armed` | vide (base) ; filles : minuterie puis phase 3 | ✔ |
| 8C07FFF8 | `TItemMag_on_reequip` | recrée deux `TItemTimer` | ✔ |

Résultat : **20/20**. Une note corrigée (Beast : effets e4 et type 2, pas « idem » Shark).
Biais : 6 des 20 tirages sont des corps vides tenus par le rôle du slot.

**Classes**

| vtable | classe | relecture | verdict |
|---|---|---|---|
| 8C27824C | `TTecCastThunder` | cas 6..8 de la table de sauts ; SE 0x2001E | ✔ |
| 8C272410 | `TTecZondeBolt` | `vec3_step_toward` puis `TParticleCtrl_set_position` | ✔ |
| 8C26CE4C | `TQuestKillPlayerTask` | `get_player_by_id(+0x20)`, rappel, destruction | ✔ |
| 8C26C9D0 | `TPvrWaveTexture` | `psoLoadTexture` ; `TEF_PvrWave_update_texture` | ✔ |
| 8C278284 | `TTecCastIce` | cas 3..5 ; SE 0x2001D | ✔ |
| 8C283F18 | `TItemTimerPBCharge` | slot 82 avec 1.0 | ✔ |
| 8C271234 | `TParticle` | ctor appelé par les trois filles émises | ✔ |
| 8C272CB8 | `TWindowPartSmallText` | type 4 ; petite police | ✔ |
| 8C26CA34 | `TDebugListWindow` | `list_window_parse_*` ; `njPrint` | ✔ |
| 8C2845A8 | `TAreaClock` | `area_clock_task_create` ; heure Internet | ✔ |
| 8C27B6AC | `TItemDropTask` | `item_drop_task_update` dans les trois filles | ✔ |
| 8C272D20 | `TObjEnePackBase` | ctors de Shark, Beast, Dimedian | ✔ |
| 8C271468 | `TTecGrantsEff` | créé par `TTecGrants_run_task` ; particules, SE | ✔ |
| 8C2844D8 | `TAdHardwareRegister` | `hw_register_screen_*` | ✔ |
| 8C2844F4 | `TAdServerNotice` | `server_notice_screen_*` | ✔ |
| 8C2782BC | `TTecCastSupport` | cas 10..14 ; SE 0x2001B | ✔ |
| 8C271218 | `TParticleOrbit` | mode 1 ; angle +0xAC accumulé, cos/sin ; corps lu en partie (export vide) | ≈ |
| 8C27E220 | `TSGCtrl` | deux fenêtres (données, code) ; classe morte | ✔ |
| 8C271250 | `TParticleAttract` | mode 2 ; `vec3_step_toward` vers l'entité | ✔ |
| 8C271C98 | `TScreenFadeCtrl` | globale 8C480040 ; preuve `units/vt8C271C98.cpp` | ✔ |

Résultat : **19/20** confirmés, 1 cohérent mais tenu par une lecture partielle du corps.

## Patterns versés dans docs/45

| Pattern | Apport | Preuve |
|---|---|---|
| P4.12 | slot ajouté par une fille quand la base s'arrête avant (`TAttackTrace`, `TCameraModePlayer`, `TItemWpnOriginalName`) | observé |
| P4.13 | `switch` dont chaque cas est un appel virtuel : phase → slot consécutif (`TBoss2Mine_run_phase`, `TObjEneMe3Shinowa_run_phase`) ; ligne de l'index rapide | observé, non prouvé |
| P4.22 | classe morte placée par deux fenêtres concordantes (données et code) : `TSGCtrl` | observé |

## Points à vérifier par l'agent principal

- `method-names.csv` dépend aussi d'`analysis-names.csv` et de `sdk-analysis-names.csv`, que
  d'autres chantiers modifient en parallèle : le régénérer après intégration
  (`pso_gc_match.py`), puis relancer la mesure (`ApplyMethodNames` doit annoncer environ 92
  noms de slots de plus, `ApplyHierarchy` les préfixes des 43 classes).
- Les noms `pack_enemy_*` d'`analysis-names.csv` (docs/58) peuvent passer à
  `TObjEnePackBase_*` ; ceux en `trigger_object_*` à `TOQuestTriggerBase_*`. Non fait ici
  (fichier hors chantier).
- Les classes renommées entrent dans les types (`gen_types.py`, `class_layouts.py`) :
  `TWindowPartBlank` (vt8C275580), `TScreenFadeCtrl` (vt8C271C98), `TPvrWaveTexture`
  (vt8C26C9D0) ont des unités prouvées `units/vt8C275580.cpp`, `units/vt8C271C98.cpp`,
  `units/vt8C26C9D0.cpp`. Vérifier que `tools/run_proofs.sh` et `match_units.py` ne dépendent
  pas du nom `vt…` de la classe.
- `name_functions.py` n'a pas été lancé.
- Aucun commit, pas de `git stash`, aucun téléchargement.

## Fichiers

- `symbols/analysis-classes.csv` : 43 lignes ajoutées.
- `symbols/slot-names.csv` : 49 lignes ajoutées.
- `symbols/class-hierarchy.csv`, `symbols/method-names.csv` : régénérés.
- `docs/45-codegen-patterns.md` : ajouts à P4.12, P4.13 (et index rapide), P4.22.
- `docs/65-classes-slots-2.md` : ce document.
