# 100 — Rôles des champs, suite ; graine `handler-flow` et fonctions d'aide (phase 22, US4)

_2026-10-20. Chantier US4 de `specs/021-units-x2-signatures-fields/` (SC-003). Copie Ghidra
réservée : `build/ghidra-p22-4` (non utilisée : tout le travail se fait sur l'export versionné et
l'image)._

Suite de [96](96-field-roles-10.md). Trois objectifs : graine `handler-flow` robuste, champs hors
disposition, +400 champs.

| Fichier | Rôle | Écrit |
|---|---|---|
| `tools/field_names.py` | graines par registre, cast de pointeur, `(int)` dans les accès bruts, suffixe de largeur, priorité `legacy` | à la main |
| `tools/class_layouts.py` | fonctions d'aide (`helper_methods`) | à la main |
| `symbols/analysis-fields.csv` | 4 324 → **4 754** lignes (+430 ; 1 ligne reclassée) | `build/p22-us4/mk.py` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `docs/45-codegen-patterns.md` | **P4.34** (nouveau) | à la main |

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 4 750 | **5 180** (+430) |
| `class-fields.csv` | 7 188 champs ; 4 769 nommés | **7 246** champs (+58) ; **5 201** nommés |
| fonctions d'aide rattachées (class_layouts) | 0 | **504** (8 228 → 8 732 fonctions avec `this`) |
| noms perdus / changés | — | 0 perdu ; 2 déplacés (§ 3) ; 1 changé (`phase_explode` → `phase`, § 1) |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (77 928 assertions ; redéfinitions 0) |
| `check_types.py` / `check_globals.py` | — | **OK / OK** |
| point fixe | — | **1er tour** (md5 identiques au 2e tour) |

Auto-contrôle (graine 2026) : **20/20 conformes**, 1 note précisée (§ 5).

## 1. Graine `handler-flow` (6x70)

**Cause de la perte (phase 16)** : `STRUCT_SEEDS` était indexé par le *nom* du paramètre dans
l'export (`(8C01EF50, "param_2")`). Une fois les signatures appliquées, ce registre s'appelle
`arg3` : la graine ne s'appliquait plus. De plus `sub6x70_handler` passe `(u16 *)arg1`, et
`struct_expr` ne savait pas traverser un cast de pointeur ; `var_class` ne reconnaissait `this`
que sous les noms `param_1` / `this`.

**Correctifs** (`tools/field_names.py`) :

- `param_reg` / `param_by_reg` : registre r4..r7 d'un paramètre (les flottants ne comptent pas) ;
  `STRUCT_SEEDS` est désormais indexé par **(adresse, registre)** : `(8C01EF50, r6)` et
  `(8C026B18, r5)` ;
- `PARAM_CLASS_SEEDS` : `(8C026B18, r4)` = `TObjPlayer` (8C01B1AC passe `get_player_by_id(local_slot)`) ;
- `var_class` : `METHOD_CLASS` vaut pour r4 quel que soit son nom (`param_1`, `this`, `arg1`) ;
- `RAW_ACC_RE` accepte `*(T *)((int)var + k)` ;
- `struct_expr` traverse `(T *)var` (un cast ne déplace pas le pointeur) : la structure 6x70 de
  `commands.h` se propage seule depuis `sub6x70_handler(G_SyncPlayerDispAndInventory_DC_PC_6x70 *cmd)`
  vers `TObjPlayer_create_from_6x70`, `TObjPlayer_ctor2` puis `TObjPlayer_init_from_spawn_data` ;
- `path_name` retire un suffixe de largeur (`language32` → `language`, seul cas dans `commands.h`) :
  le nom rendu est celui que la phase 21 avait retenu ;
- `resolve` : un nom `legacy` n'est remplacé que par un nom `certain` d'une source plus forte que
  `legacy`. Sans cette règle, la propagation 6x70 renommait `TObjBase+0x34` `entity_flags` en
  `game_flags` (probable) et une fonction d'aide donnait `TObjPlayer+0x3B8` `lock_on_cursor`
  (pointee-type) au lieu de `lock_on`.

**Mesure (graines `handler-flow` / `send-flow` retenues, avant → après)** : 28 → 37 champs ;
aucune graine perdue. Les 9 nouveaux : les six visés (`TObjAction.current_hp`,
`TObjBase.angle_x` / `angle_z`, `TObjPlayer.player_flags` / `language` / `player_tag`) et
`TObjAction.bonus_hp_from_materials` / `bonus_tp_from_materials` (passés d'`analysis` à
`handler-flow`, même nom) et `TObjAction+0x30A` `phase` (était `phase_explode`, accessor ; c'était
le nom d'avant la phase 16 ; le champ est la phase générique de `TObjAction`, écrite par
`requested_phase` dans de nombreuses classes ; `phase_explode` venait de `TOMineTrap_set_phase_explode`,
une méthode de sous-classe, cas P4.29). Listes : `build/p22-us4/seeds-before.txt(.kept)` et
`seeds-after.txt(.kept)`.

**Robustesse vérifiée** :

1. sans les six lignes manuelles d'`analysis-fields.csv` : les six noms reviennent par
   `handler-flow` (`build/p22-us4/test6.py`) ;
2. export modifié (`build/p22-us4/alt.py` : paramètres renommés `param_N` ↔ `argN`, `cmd` de
   `sub6x70_handler` en `void *`) : mêmes six noms, par la graine SH-4 ; `field_names.py --decomp`
   sur cette copie donne un fichier **identique à l'octet** ;
3. sans aucune graine (`STRUCT_SEEDS` et `PARAM_CLASS_SEEDS` vidés, `test6b.py`) : les six noms
   reviennent par la seule structure 6x70 typée du handler.

Les six lignes manuelles **restent** dans `analysis-fields.csv` : la graine produit le même nom ;
elles ajoutent des indices indépendants (`entity_add_hp`, `njRotateZXY`…) visibles dans la note
`[analysis]`. Elles peuvent être retirées sans effet sur les noms.

## 2. Champs hors disposition : fonctions d'aide

`Model.helper_methods` (`tools/class_layouts.py`) : une fonction du code du jeu qui n'est pas une
méthode, dont **toutes** les références dans l'image sont des appels depuis des méthodes d'une même
famille avec r4 = `this` inchangé, reçoit l'objet. Elle est rattachée à l'ancêtre commun des
appelants (jamais `TObject`) ; ses accès entrent dans la disposition. Toute autre référence (mot
dans une table de données, appel avec un autre r4, saut terminal, appelant qui n'est pas une
méthode) l'exclut. Quatre tours (une aide peut en appeler une autre). Image seule : indépendant de
l'export.

- 504 fonctions rattachées ; 60 champs nouveaux, 2 retirés (déplacés, § 3) ; 68 lignes changent
  de type ou de confiance (presque toutes `speculative` → `probable`, 4 `u32` → `f32`,
  `TObjChallengeRetry+0x30` → `TWindowMenu *`) ;
- **`TWindowPartGauge` +0x34..+0x5C** : 9 champs `f32` (`color_fade_step_rgb` 8C0F7CF0) ;
- autres cas : `TObjPlayer` (+0x368, +0x3BC, +0x4A8, +0x5A8, +0x62C, +0x724, +0x834..+0x83C),
  `TAdDifficultySelect` / `TAdNetModeSelect` (rectangles de texte), `TDisplayTest`, `TItemMag`,
  `TNpcPlayer`, `TStaffRoll`, `TLobbyBall`…

Les fonctions libres typées par `signatures.csv` mais appelées hors méthodes (états du joueur
appelés par table : `player_phase_*`) restent exclues : la règle ne s'appuie pas sur les
signatures (boucle signatures ↔ dispositions évitée). Les noms des 9 champs de la jauge ne sont
pas donnés ici : ils sont désormais accessibles, l'export suivant les montrera en `f_00XX`.

## 3. Noms déplacés

- `TRevivableEffect` +0x20 `player_id` et +0x24 `particle_ctrl` passent au niveau de la base
  `TPlayerParticleEffect` (vt8C26CEA0) : `particle_ctrl_ref_validate` 8C03B910 (aide du destructeur
  de base) touche +0x24 ; la preuve `tests/mwshc/units/vt8C26CE84.cpp` déclare les deux champs dans
  la base. La ligne `analysis` est reclassée (clé `TPlayerParticleEffect`).

## 4. Champs nommés (+430, 145 classes)

| Famille | Lignes | Contenu |
|---|---:|---|
| vptr des fondus incorporés | 35 | `material_fade` / `_2` / `_3` : vptr (+0x14) des `TMaterialFade*` construits dans les ctors de 31 classes (ennemis, décors) |
| visibilité | 18 | `view_far` / `view_radius` : arguments de `is_in_view` (vtable +0x34) ; P4.34 |
| boss | 49 | Dragon (`child_root`, points capturés de la bouche et du souffle, `fly_origin_*`, `saved_target_dir_*`), De Rol Le (`child_root`, `swim_start_*` / `swim_dir_*`), Vol Opt P02 (`pulse_*`), Dark Falz (`demo_pos_*`), `TBoss2FallingPart`, `TBoss2DeRolLeBreakParts`, `TBoss4Zanzo`, `TBoss1DragonEffBullet` |
| ennemis | 60 | Gyaranzo (charge, missiles, cibles proches), Canadin (élan), Berura et son poing, Bm3Fly (envol), Nano Dragon, Moja, Me1Canadin Leader, Panarms, Df2Bringer (traînée), `TObjEneDD_ST.target_dir_y` |
| techniques et photons | 34 | `hit_count` / `particle_array` / `target_count` des techniques, `last_motion_index` / `intro_done` des 7 `TPhoton*` |
| effets | 70 | `TEffStarLight2D`, `TProximityLight` (couleurs et directions proche / lointaine), `TItemEffArmor`, `TDLGraph`, `TDuelEffect*`, armes (`barrel_offset`, angles) |
| décors, quêtes, warps | 80 | warps (`party_count`, `anim_frame`, `frame_object`…), `TObjQuestColApcINW`, `TObjRoomId`, `TOnlineIdleWatch`, `TObjEZRopeBase`, pièges, sons différés |
| joueur, système | 84 | `TObjPlayer` (`player_kind`, `tech_lock_flags`, jeux de textures), `TMovie` (paramètres Sofdec), `TUdpPingSocket`, `TEnemyTaskList`, `TList` / `TTimeList`, `TLockOnCursor` |

Aucun quad de menu ; aucun nom `pointee-type` remplacé ; aucune ligne ne repose sur les dumps RAM.
Règles inchangées ([96] § 1) ; `chk.py` : 0 conflit (un nom pris dans la chaîne a été préfixé :
`TCameraModeVoloptCore.core_eye_offset_*`, `TLockOnCursor.entry_list`).

## 5. Auto-contrôle

`random.seed(2026); random.sample(dec1, 20)` sur les 430 lignes, relues contre le code :
**20/20 conformes**, 1 note précisée.

| Champ | Verdict |
|---|---|
| `TProximityLight` +0x48 `near_color_g` | ✔ 8C0B6CC4 : lerp vers f_0048 ; composante g de r6 de `light_list_add` |
| `TObjEneMe1Canadin` +0x4A4 `dash_rise` | ✔ 8C0931C0 |
| `TDuelEffectNumber` +0x24 `screen_y` | ✔ 8C259EE4 `= arg3[1]` |
| `TDuelEffectString` +0x28 `depth` | ✔ `njDrawQuadTexture(&q, f_0028)` |
| `TItemProArmor` +0x1D8 `slot_count` | ✔ octet +5 plafonné à 4 |
| `TObjEneBm3Fly` +0x3DC `leave_timer` | ✔ 8C055618 |
| `TObjGrass` +0x3E0 `material_fade` | ✔ ctor `TMaterialFadeAdditive_ctor(&f_03CC)` ; appels +0x14 / +0x28 |
| `TTecGrantsPulse` +0x4C `age` | ✔ |
| `TObjFogCollisionPoison` +0xA4 `poison_ticks` | ✔ 8C137434 |
| `TPhotonFarlla` +0x1CC `last_motion_index` | ✎ nom juste ; la note disait « ctor = 1 » pour toutes les classes (Farlla : 0) : précisée |
| `TObjCityMainWarpChallenge` +0x112 `warp_flags` | ✔ 8C2659A0 |
| `TObjDFDemoF` +0xBC `motion_frame` | ✔ |
| `TPhotonGolla` +0x1FC `intro_done` | ✔ 8C14E7B0 |
| `TObjEnePanarmsAtkColli` +0x39C `life` | ✔ |
| `TItemWpnDorillArm` +0x238 `drill_angle` | ✔ 8C247200 : angle +0x18 du premier nœud |
| `TObjCity_Season` +0xE4 `season_index` | ✔ |
| `TORockCave` +0xE8 `view_radius` | ✔ |
| `TOExplosiveMachine` +0xA4 `part_model_1` | ✔ `models[2].object` |
| `TUdpPingSocket` +0xA80 `recv_tick` | ✔ 8C09D204 |
| `TOBoss4Tower` +0x98 `view_radius` | ✔ (usage seul : slot 11 `is_in_view`) |

Corrigé pendant la relecture : les notes `view_far` disaient « slot 13 » (indice Ghidra
`vtable[0xD]`) ; le slot réel est 11 (+0x34, `TObjBase_is_in_view`).

**Noms fragiles** : `TItemEffArmor.light_pulse` (sens des deux flottants d'`entity_light_set`
non établi) ; `TObjMapWarpAncient.object_1` / `object_2` (rôle visuel inconnu) ;
`TObjQuestColApcINW.return_*` (point publié quand le groupe est dispersé ; usage final non relu) ;
`TObjHashiBase.top_y`.

## 6. Impasses

- **`TCameraCtrl` +0x40..+0x60** : toujours P4.29 ([96] § 5).
- **`TWindowPartGauge` +0x34..+0x5C** : dans la disposition, mais non nommés (l'export courant
  montre `field_0x44` ; à nommer après la prochaine passe d'export).
- **États du joueur appelés par table** (`player_phase_*`, ~20 fonctions, +0x564..+0x76C) : hors
  règle des aides ; il faudrait une graine « table d'états → classe ».
- **Champs partagés entre états** (Wolf +0x438..+0x484, Berura +0x48C / +0x498, Dragon +0x82C..) :
  non nommés.
- **`TObjPlayer` +0x370 / +0x38C / +0x394 / +0x584 / +0x588** : seulement remis à zéro.

## Vérifications

```text
python3 tools/field_names.py && python3 tools/class_layouts.py   # x2 : md5 identiques
python3 tools/class_layouts.py --check   # 77 928 assertions, 0 erreur ; redéfinitions 0
python3 tools/check_types.py             # OK
python3 tools/check_globals.py           # OK
python3 tools/check_proofs_symbols.py    # 1 contradiction ouverte hors chantier (8C267594 TAdSerialRegister, US1/US2)
python3 build/p22-us4/rename_export.py ; field_names.py --decomp build/p22-us4/decomp-named   # identique
field_names.py --decomp build/p22-us4/decomp-alt                                             # identique
```

(`build/p22-us4/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
