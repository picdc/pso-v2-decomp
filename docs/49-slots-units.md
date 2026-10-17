# 49 — Slots restants et recompilation ciblée (phase 11, US4)

_2026-10-17. Chantier US4 de `specs/010-types-classes-reading/` (SC-004, research R4). Travail
interrompu une fois (pause), puis repris et terminé._

## Bilan

| Mesure | Objectif | Résultat |
|---|---|---|
| Noms `_vNN` remplacés (`symbols/functions.csv` + `method-names.csv`) | ≥ 150 | **206** sur 484 |
| Unités complètes nouvelles (2 fonctions ou plus) | ≥ 20 | **21** par rapport à `HEAD` (19 écrites + 2 rétablies) |
| P2.11 et P6.9 prouvés, avec contre-épreuve | 2 | **2** |
| `tools/run_proofs.sh` | conforme | 412 fichiers conformes, 3 185 fonctions, 26 contre-épreuves |
| `match_units.py --check` | 0 | 0 |
| `pso_gc_match.py` déterministe | oui | oui (deux exécutions, `cmp` identique) |

- **Unités** : `match_units.py` passe de 255 à 276 unités complètes (+21, aucune perdue).
  - Écrites en phase 11 : TAdPSOConv, TAdSoniclogo, TBoss1DragonDemo, TItemEffCane (R3),
    TItemEffHeaven, TJudgmentSequence, TObjEnvSound, TObjPlayerSet (R3), TObjTailsTailsMove,
    TObjWarnChime, TODoorAncient01/03/04 (R3), vt8C26CE68, vt8C26CE84, vt8C273480,
    vt8C27DC90 (`TWindowSubStatus.cpp`), vt8C27EFD0, vt8C28344C (R3).
  - Rétablies : TWindowDeposit et TWindowArea. Leurs bornes avaient grandi ; deux fonctions
    ajoutées à chacune.
  - Si l'on ne compte que les unités écrites, il y en a 19 : l'objectif de 20 est atteint
    seulement avec les deux unités rétablies.
- **Mesure `_vNN`** : `functions.csv` compte 484 noms `_vNN`. Une ligne de `method-names.csv` en
  remplace 206 par un nom sémantique. Avant la pause, l'application réelle a été vérifiée
  (`ApplyMethodNames` + `ExportFunctions` sur `build/ghidra-p11-5`, 206 appliqués).
- **Preuves** : `symbols/proofs.csv` reçoit 167 lignes (script `mkproofs11.py` du scratchpad,
  adapté de `build/p10-us1/mkproofs10.py`).

## Slots nommés

On a ajouté 55 lignes à `symbols/slot-names.csv`. Toutes ont la provenance `slot-analysis` et
la confiance `probable`. Chaque note cite les implémentations et les appelants.
`pso_gc_match.py` en tire 193 slots nommés, plus 2 sur une classe intermédiaire.

| Vtable (classe) | Slots | Indice principal |
|---|---|---|
| 8C26D23C (entités) | 23 `roll_hit_from_point`, 24 `take_physical_damage`, 38 `has_no_target` | base 8C04686C (tirage de précision), 8C0477B8 (dégâts rendus), 8C0133F8 (`target == 0`) |
| 8C26D23C | 66 `ai_idle`, 67 `ai_move`, 68 `ai_attack` | `TObjControl_run_task` 8C01312C : la manette (+0x338) donne 66 (repos), 67 (stick > 0.1) ou 68 (bouton 4) ; en mode autonome, slots 38, 39 et 43 |
| 8C276698 (`TObjNpcBase`) | 89 à 95 | `TObjNpcBase_run_task` 8C12073C : phases 0 à 3 → slots 89 à 92 ; 93 lit l'entrée de carte ; 94 est appelé par 90 avec 1 ou 0 ; 95 affiche « TALK » |
| 8C2706E0 (`TObjWarpBase`), 8C2705E0 (`TObjAreaWarp`) | 15 à 18, 19 `do_warp` | fenêtre de confirmation (`TWindowMenu_create`, `close_and_destroy`), bouton 4, `request_floor_change` |
| 8C273B64 | 16 `on_switch_on`, 17 `on_switch_off` | appelés par 8C0F28F8 et 8C0F2868 (joueur dans le rayon, interrupteur posé) |
| 8C273CF4 | 15 `push_target`, 16 `hit_target_spheres`, 17 `hit_target` | 8C0F3B48 (vitesse de la cible) ; sondes 8C0F38DC et 8C0F3A04 |
| 8C26DB1C (`TObjEneDD_ST`) | 109 `find_target` | 5 implémentations : `find_nearest_player_target` ou `find_nearest_target` |
| 8C271638 (`TTecPlayerInfluence`) | 5 `update_lifetime`, 6 `on_hit_target` | 8C0B706C (durée) ; slot 25 de la cible avec le type de technique |
| 8C275348 (fondu de matériau) | 1 à 8 | pas `1/n` ; alpha −1..0 ; `njSetConstantMaterial` et `njSetCnkBlendMode` (8C114E1C, 8C114E54) |
| 8C279164 (`TOTrap`) | 86 à 93 | `TOTrap_run_task` 8C14105C : phases 0 à 3, slot 91 à chaque image, slot 93 seul en mode édition |
| 8C27475C (`TOMine`) | 86, 87, 88, 93, 96 à 99 | `TOMine_run_task` 8C0FD3BC ; 96 arme (distance 200), 97 déclenche, 98 particules 0x8B à 0x8E |
| 8C277D98 | 86 `reset_state`, 87 `update_state` | appelés par les constructeurs 8C12A500, 8C12A8E0, 8C12ACD4 et par la tâche 8C12A04C |
| 8C26E5CC (armes) | 48 `fire_shot` | appelé par les slots 28 et 49 ; `TItemAttacker_create` |
| 8C26E5CC, 8C273358 (classes intermédiaires) | 28 `attack`, 28 `start_guard_effect` | le slot 28 de `TItem` a des rôles divergents ; 8C022C44 l'appelle sur l'objet équipé |

**Lignes intermédiaires** : `pso_gc_match.py` (`slot_names()`, `row_of()`) accepte une ligne
posée sur une vtable plus basse que celle qui définit le slot. Le nom ne vaut alors que pour les
fonctions tenues par cette vtable et ses descendantes. Le décompte des implémentations est mis en
cache par `id(row)`. Le bloc « phase 11 (docs/46…) » de la classe `Vtables`, ajouté par l'US1,
est conservé.

## Compilateur R3 (`// @compiler r3`)

- `tools/mw_compare.py` lit `// @compiler r3` ou `// @compiler mars`. Le défaut est le build de
  mars. Toute autre valeur est une erreur.
- Le build R3 est cherché dans `MWSHC_R3_DIR`. Le défaut est
  `../misc/dc-gcc-cw/x/CodeWarrior/SDK2.00/Tools/Command_Line_Tools`, hors dépôt.
- `tools/run_proofs.sh` exporte cette variable. Si le build est absent, un fichier R3 est affiché
  « SKIPPED » et le code de sortie ne change pas. Le nombre de fichiers sautés est affiché.
- Fichiers R3 : TODoorAncient01/03/04, TObjPlayerSet, TItemEffCane, vt8C28344C.
- Contre-épreuve : `xfail_p11_case2_mars.cpp`. C'est la création de TObjPlayerSet compilée par le
  build de mars.
- `xfail_p8_u16_accessor.cpp` et `xfail_p10_o3_vs_o4.cpp` portent `// @compiler mars`. Le build
  R3 compile ces variantes comme l'image : ces deux contre-épreuves ne valent que pour mars.
- Aucun binaire n'est versionné. Rien n'a été téléchargé.

## Patterns versés dans docs/45

| Pattern | Apport | Preuve | Contre-épreuve |
|---|---|---|---|
| P2.11 | essai → **prouvé** | `TTecBarta_8C0B9A94.cpp` 8C0BA3BC | `xfail_p11_vararg_float.cpp` |
| P6.9 | essai → **prouvé** | `vt8C283468.cpp` 8C1E77C0, 8C1E77F0, 8C1E7918 | `xfail_p11_u2f_signed.cpp` |
| P2.13 | structure locale passée par valeur, **prouvé** | `TItemEffHeaven.cpp` 8C1C6304 | — |
| P3.2 | `?:` matérialisé dans une condition chaînée en `-O4` | `vt8C26CE84.cpp` 8C03B930 | — |
| P3.9 | `#pragma inline_depth(2)` | `vt8C28344C.cpp`, `TObjPlayerSet.cpp`, `vt8C26CE84.cpp` | `xfail_p11_inline_depth.cpp` |
| P4.17 | statique locale `static const char *` | `TWindowArea.cpp` 8C2572E8 | — |
| P7.1 | `case` vide explicite (borne basse, taille de table) | `TObjEnvSound.cpp` 8C101044, `str_TextJapanese.cpp` 8C04C694 | — |
| P7.7 | bloc placé après un `rts` : `goto` | `TObjTailsTailsMove.cpp` 8C26B0C4 | — |
| P7.10 | `if (a \|\| b) return;` | `TObjWarnChime.cpp` 8C267A98, 8C267B88, 8C267BCC | — |
| P8.9 | `+=` flottant contre forme développée | `TTecBarta_8C0B9A94.cpp` 8C0BA0CC, `TWindowSubStatus.cpp` 8C191DE8 | `xfail_p11_compound_float.cpp` |
| §9 | cas 6 (u16 en argument), cas 7 (second `add_item`), `@compiler r3`, écarts nouveaux | voir ci-dessous | — |
| §10 | `@compiler r3`, `inline_depth(2)`, `goto` dans les pièges | — | — |

L'index rapide de docs/45 a reçu quatre lignes, et son bilan a été recompté.

## Unités partielles et impasses

Les unités partielles ci-dessous ont toutes au moins une fonction nouvelle prouvée. La raison de
chaque écart figure dans l'en-tête `@unit-partial` de leur fichier.

| Fichier | Fonction manquante | Écart | Essais |
|---|---|---|---|
| `TTecJelin.cpp` | run_task 8C0B3EA0 | §9 cas 6 : `extu.w r4,r4` dans le délai | 32 combinaisons de types, R3 |
| `TItemObject.cpp` | 8C0E7650 `TItemObj_use` | §9 cas 6 (r5) | 13 écritures, pragmas, R3 |
| `TItemProArmorParticle.cpp` | `on_equip` 8C260B30 | §9 cas 6 (r6) | 8 écritures, R3 |
| `TAdHunLicence.cpp` | `create_menu` 8C26AC78 | §9 cas 7 (second `add_item`) | 24 signatures, 4 écritures, R3 |
| `TKomorebi.cpp` | render 8C081C14 | §9 cas 5 (`njRotateZXY`) | 5 écritures, R3 |
| `str_TextJapanese.cpp` | 8C04C834 | `njSetPaletteData`, comme `str_TWindowBase` 8C0DB3A0 | 5 écritures, mars et R3 |
| `TOAirconCave02.cpp`, `TObjEvtCollision.cpp` | les deux `create` | r1 et r3 permutés | 5 écritures, R3 (rejoué à la reprise) |
| `TWindowMeseta.cpp` | ctor 8C1BD3C4 | ordonnancement de la fin (30 octets) | 12 écritures, R3 |
| `vt8C27D69C.cpp` | run_task 8C188980 | ordre des chargements (4 octets) | 35 écritures |
| `TObjEneDD_ST_8C0C798C.cpp` | 8C0C798C | registres d'une suite d'écritures | 3 écritures |
| `TTecBarta_8C0B9A94.cpp`, `vt8C283468.cpp` | autres fonctions | non tentées (fichiers de preuve de P2.11 et P6.9) | — |

D'autres impasses ne laissent aucun fichier :

- **TAdPSOPlay** : `create_convert_menu` bute sur le §9 cas 7, comme `TAdHunLicence`. Non écrit.
- **TTecZarua** (jumeau de TTecJelin) : son run_task (8C0BB0C4) a le même code, à l'octet
  près, que celui de TTecJelin (8C0B3EA0). Il bute donc sur le même cas 6. Non écrit.
- **Slot 52 de `TItemWpnBlade` et `TItemWpnSBeat`** (8C077C24, 8C17B3C0) : 6 écritures de plus,
  mars et R3, toujours le cas 1 du §9.
- **`land_hit_particles`** de `TItemEffLandHit` (8C1C65C0) : 7 formes essayées, plus `-O3` et R3.
  L'image relit `v.y` par `@(r0,r15)`, alors que mwshc passe par r2. Consigné au §9 de docs/45.
- **TObjBattery_8C086E44** : le `create` a été lu, mais pas écrit faute de temps. On y trouve le
  constructeur inline de vt8C26F888, `f32_clamp_inplace` (8C0807A0) et une conversion flottant →
  index non signée.

## Contradictions preuve ↔ symboles

1. **Unités « gap »** : `translation-units.csv` classe trois unités déclarées en lacune.
   - `heap` est renommée `gap_8C011E9C`.
   - `TObjEneGyaranzo_8C178520` est renommée `gap_8C178484`.
   - `TObjEnemy_8C0F7EA4` est renommée `gap_8C0F7BF8`.

   Les annotations ont été corrigées. `match_units.py --check` accepte maintenant une unité gap
   complète.
2. **Fonctions prouvées absentes de `functions.csv`** : 8C2572E8, 8C1A47A4, 8C1A47B8, 8C04C600,
   8C081AD8, 8C1E6748, 8C1E6784. 8C2572E8 est comptée dans `TObjNewFloorWin_set_area_text`
   (8C2572D0, 110 octets) : l'image a deux fonctions là où Ghidra n'en voit qu'une. Les six
   autres ne tombent dans aucune ligne de `functions.csv`. Le `@addr` du fichier de preuve donne
   l'entrée de chacune.
3. **8C0E75E0 `TItemObj_vfunc84`** : `signatures.csv` donne `int (void *, void *)`. La preuve
   (`TItemObject.cpp`) l'écrit `long store_item_data(ItemData *d)`, c'est-à-dire this en r4 et
   l'ItemData en r5. Elle rend 1 ou 0. Le nom `USER_DEFINED` n'a pas été changé.
4. **`TAdHunLicence`** : le constructeur écrit `m_size = 0x234`, mais les champs connus
   (`analysis-fields.csv`) s'arrêtent à +0x30. Cette taille n'est reportée nulle part ailleurs.
5. **`local_player_get_meseta`** (8C1BD5A4) : `functions.csv` en fait une fonction libre. La
   preuve (`TWindowMeseta.cpp`) en fait une méthode dont le `this` n'est pas lu. Les deux formes
   compilent à l'identique (P2.9).
6. **`TObjEneDD_ST_draw_8C0C7AC4`** : la preuve la déclare sans paramètre. Cela ne fixe pas son
   arité (P2.12) : ce n'est pas une contradiction.

## Auto-contrôle (20 tirages, graine 2026)

Les tirages utilisent `random.Random(2026)` : `sample` de 10 lignes parmi les 55 lignes de slots
ajoutées, puis de 10 lignes parmi les 167 lignes de preuves ajoutées.

**Slots.** L'implémentation est lue dans la vtable de l'image, à `vt + 8 + 4 × slot`.

| # | Ligne | Implémentation | Contrôle |
|---|---|---|---|
| 1 | 8C276698 90 `update_turning` | 8C120AC4 | la note cite 8C120AC4 : OK |
| 2 | 8C273CF4 15 `push_target` | 8C0F3B48 | la note cite la base 8C0F3B48 : OK |
| 3 | 8C275348 7 `end_material` | 8C114E54 | la note cite la base 8C114E54 : OK |
| 4 | 8C26E5CC 48 `fire_shot` | 8C076A54 | → `TItemWeapon_fire_shot` : OK |
| 5 | 8C279164 93 `update_edit_mode` | 8C141130 | → `TOTrap_update_edit_mode` : OK |
| 6 | 8C276698 89 `update_idle` | 8C120A58 | « seule impl. vide » : OK |
| 7 | 8C2706E0 16 `open_prompt` | 0 (virtuelle pure) | 6 implémentations dérivées nommées, comme le dit la note : OK |
| 8 | 8C279164 90 `can_activate` | 8C1414F8 | → `TOTrap_can_activate` : OK |
| 9 | 8C279164 91 `update_always` | 8C14112C | → `TOTrap_update_always` : OK |
| 10 | 8C279164 87 `update_active` | 8C141348 | → `TOTrap_update_active` : OK |

**Preuves.** `mw_compare.py` est relancé sur le fichier cité. Le nom est comparé à
`functions.csv`.

| # | Adresse | Fichier | Résultat |
|---|---|---|---|
| 11 | 8C1C5DF8 `TItemEffCane_create` | `TItemEffCane.cpp` (R3) | MATCH, nom identique |
| 12 | 8C267978 `TObjWarnChime_ctor` | `TObjWarnChime.cpp` | MATCH |
| 13 | 8C260C74 `TItemEffArmorParticle_ctor` | `TItemProArmorParticle.cpp` | MATCH |
| 14 | 8C1E68B4 `TAdSoniclogo_render` | `TAdSoniclogo.cpp` | MATCH |
| 15 | 8C267A64 `FUN_8c267a64` | `TObjWarnChime.cpp` | MATCH (non nommée dans `functions.csv`) |
| 16 | 8C1C629C `TItemEffHeaven_dtor` | `TItemEffHeaven.cpp` | MATCH |
| 17 | 8C0E9DEC `game_mode_opening_movie_release` | `vt8C273480.cpp` | MATCH |
| 18 | 8C03B8B8 `vt8C26CEA0_dtor` | `vt8C26CE84.cpp` | MATCH |
| 19 | 8C269A08 `TAdPSOConv_create_message_window` | `TAdPSOConv.cpp` | MATCH |
| 20 | 8C04C960 `language_texlist_release` | `str_TextJapanese.cpp` | MATCH |

Les 20 tirages sont conformes, sans anomalie.

## Fichiers touchés

- `symbols/slot-names.csv` : 55 lignes ajoutées.
- `symbols/method-names.csv` : régénéré.
- `symbols/proofs.csv` : 167 lignes ajoutées.
- `tools/pso_gc_match.py` : slots intermédiaires.
- `tools/mw_compare.py`, `tools/run_proofs.sh` : annotation `@compiler`.
- `tools/match_units.py` : `--check` et unités gap.
- `tests/mwshc/` : unités nouvelles ou rétablies, partielles et contre-épreuves `xfail_p11_*`.
- `docs/45-codegen-patterns.md` : ajouts seulement.
- `docs/49-slots-units.md` : ce document.

Aucun commit n'a été fait. `git stash` n'a pas été utilisé. `symbols/function-names.csv` n'a pas
été touché.
