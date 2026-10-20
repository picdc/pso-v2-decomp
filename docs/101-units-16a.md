# 101 — Unités recompilées, lot 16a (phase 23, US1 : 8C010000–8C14FFFF)

Phase 23, chantier US1 (spec `022-units-x2-signatures-fields-2`, critère SC-001), première moitié du
jeu. Ce document garde la chronologie, les recettes et les impasses. La synthèse des patterns est
dans [45](45-codegen-patterns.md) : P1.20, P2.36, P3.17, P6.14, P7.26, P7.27, P8.31 ajoutés ; P8.28
complété ; §9 (feuilles des éditeurs de pose levées, trois écarts nouveaux) ; index rapide (5 lignes).

## 1. Bilan

| Mesure | Avant (fin de phase 22) | Après (US1 + US2, au moment du contrôle) | Part de l'US1 |
|---|---:|---:|---:|
| Fonctions recompilées à l'octet | 5 575 | 5 993 | **+180** |
| Octets du jeu recompilés (`coverage.py --no-append`) | 20,55 % | **22,54 %** | **+18 824 octets** (objectif ≥ 18 000) |
| Unités complètes nouvelles | — | — | **+20** (objectif ≥ 20) |
| Unités partielles nouvelles ou étendues | — | — | 4 |

Commandes de fin :

```text
tools/run_proofs.sh                      -> files: 841  as expected: 840  failed: 1
                                            (TObjBoss2Dust.cpp, fichier de l'US2 en cours ; tous les fichiers de l'US1 passent)
python3 tools/match_units.py --check     -> 0
python3 tools/coverage.py --no-append    -> matched 5993, matched_bytes_pct 22.54
python3 tools/check_proofs_symbols.py -v -> 0 contradiction ; aucun fichier de l'US1 « à relire »
```

Les 180 fonctions ont chacune une ligne dans `symbols/proofs.csv` (hypothèse « unite … recompilee
(phase 23, docs/101-units-16a.md, <build>) ; relocations verifiees par @sym »), insérées à leur
adresse, sans toucher aux autres lignes. `symbols/translation-units.csv` n'est pas régénéré.
Aucun outil `tools/match_*.py` n'est modifié.

## 2. Méthode

1. Classement des unités non prouvées de la plage par octets restants ; blocages du §9 de
   [45](45-codegen-patterns.md) écartés, sauf ceux qu'un pattern récent pouvait lever (P8.28 pour
   les modèles, forme des inlines pour les éditeurs de pose).
2. Source écrite d'après le désassemblage DC (`sh-elf-objdump` sur `build/baserom.bin`) et la copie
   Ghidra `build/ghidra-p23-1` ; classes de base reprises des unités voisines prouvées ; relocations
   vérifiées par `@sym`.
3. Comparaison par distance d'édition (pools exclus), variantes par remplacement de texte et
   permutations automatiques des déclarations ; essai des trois builds (mars, `r3`, `r3ide`) dès
   qu'un écart de registres résiste.

## 3. Unités ajoutées

Fonctions et octets : nouvelles preuves seulement (fonctions déjà prouvées exclues).

| Fichier (`tests/mwshc/units/`) | Unité | Build | Fonctions | Octets | État |
|---|---|---|---:|---:|---|
| `TObject_tasks.cpp` | `TObject` | mars | 9 | 1 020 | complète (22/22 avec `tobject.cpp`) |
| `TGameProtocol.cpp` | `TGameProtocol` | r3ide | 5 | 732 | complète |
| `TObjBoss1Floor.cpp` | `TObjBoss1Floor` | mars | 11 | 906 | complète |
| `TBoss1DragonEffTail.cpp` | `TBoss1DragonEffTail` | r3ide | 6 | 750 | complète |
| `TObjDoorKey.cpp` | `TObjDoorKey` | r3ide | 9 | 970 | complète |
| `TObjEZBoneRotPlayer.cpp` | `TObjEZBoneRotPlayer` | r3ide, `noauto` | 5 | 740 | complète |
| `TDemoCtrl.cpp` | `TDemoCtrl` | mars | 12 | 760 | complète |
| `gap_8C09EA18.cpp` | `gap_8C09EA18` | mars | 12 | 694 | complète |
| `TCameraPan.cpp` | `TCameraPan` | r3ide | 6 | 874 | complète |
| `TWindowSimpleStatus.cpp` | `TWindowSimpleStatus` | r3ide | 8 | 872 | complète |
| `TItemProArmor.cpp` | `TItemProArmor` | r3ide | 7 | 948 | complète |
| `TItemProShield.cpp` | `TItemProShield` | r3ide | 8 | 908 | complète |
| `TEndingCtrl.cpp` | `TEndingCtrl` | mars | 5 | 768 | complète |
| `TOQuestTriggerBase.cpp` | `TOQuestTriggerBase` | r3ide | 9 | 994 | complète |
| `TShopEquipmentSequence.cpp` | `TShopEquipmentSequence` | r3ide | 9 | 780 | complète (était partielle) |
| `TShopEquipmentGearSequence.cpp` | `TShopEquipmentGearSequence` | r3ide | 9 | 762 | complète (était partielle) |
| `TShopItemTecSequence.cpp` | `TShopItemTecSequence` | r3ide | 9 | 770 | complète (était partielle) |
| `TOBarrierEnergy01.cpp` | `TOBarrierEnergy01` | r3ide | 8 | 732 | complète |
| `TLazerFenceSw.cpp` | `TLazerFenceSw` | r3ide | 8 | 1 020 | complète |
| `TObjLazerFence4.cpp` | `TObjLazerFence4` | r3ide | 9 | 946 | complète |
| `TDebugListWindow.cpp` | `TDebugListWindow` | r3ide | 7 | 636 | partielle (7/9) |
| `TObjCMHexTile.cpp` | `TObjCMHexTile` | r3ide | 3 | 490 | partielle (3/4) |
| `TGroupSetEditor.cpp` | `TGroupSetEditor` | r3ide | 3 | 376 | partielle, étendue |
| `TGroupEnemySetEditor.cpp` | `TGroupEnemySetEditor` | r3ide | 3 | 376 | partielle, étendue |
| **Total** | | | **180** | **18 824** | 20 complètes |

Recettes marquantes :

- `TShop*Sequence` : l'ordre des `case` de la source fixe l'ordre des blocs (`case 9` avant `case 8`,
  P7.13) ; appel qualifié `TShopEquipmentSequence::v07()` non virtuel ; `TOKey::run_task()` déclaré
  dans `TOKey` pour la relocation.
- Éditeurs de pose : l'inline « entrées de l'étage » écrite avec un seul `return` et la borne de
  boucle en locale lève les feuilles bloquées depuis la phase 17 (P7.27).
- `TGameProtocol` : chaînes littérales dans les appels (P1.20) ; `long size = len;` (P2.36) ;
  `TGameProtocol_name` défini dans le fichier (`@sym 8C2F92C4`).
- `TDemoCtrl` : `p = buf; p += pos;`, `(pos = g) < K`, `if (*p) {…} else {…; break;}` (P7.26, P8.31).
- `TOQuestTriggerBase::on_player_action` : `switch` à un seul cas (P7.26) ; `(unsigned long)u16 ==
  local_slot` donne le double `extu.w` des builds R3 (P5.5).
- `TLazerFenceSw`, `TObjLazerFence4`, `TOBarrierEnergy01` : accesseurs inline `bml_object` et
  `bml_motion` (P8.28), y compris pour une globale de destination.
- `TObjEZBoneRotPlayer` : `-cw_inline noauto` garde l'appel au constructeur de base (P3.17).
- `TCameraPan` : `float s = f(); x = s / d;` (P6.14).
- `TBoss1DragonEffTail` : gabarit de copie lu par un pointeur local (P8.31).
- `TEndingCtrl` : `if (++intro_frames > time_unit * 140)` (P8.22).
- `TObject_tasks.cpp` (`@unit TObject`) : tâches génériques de `TObject` et chaînes de l'unité
  (`@stringBase0 8C2F448F`) ; complète l'unité avec `tobject.cpp`.
- `TDebugListWindow` : le journal `TDebugLogWindow` a sa tête en +0x4A0 (remplissage après les
  8 lignes) ; le rappel de la sélection reçoit `(this, curseur, boutons)`.

## 4. Blocages

Levés :

- feuilles `find_free_entry`, `count_floor`, `count_*_sets_in_room` des deux éditeurs de pose
  (8C08DC0C, 8C08DE70, 8C08DEFC, 8C090260, 8C090470, 8C0904FC), §9 depuis la phase 17 (P7.27).

Restants (ajoutés au §9 de [45](45-codegen-patterns.md) quand ils sont nouveaux) :

| Cible | Nature |
|---|---|
| `TDebugListWindow::parse_csv` 8C032C3C, `parse_lines` 8C032D18 | `mov.b r0,@r12` et `add #32,r4` placés plus tôt par l'image (distance 4 ; trois builds, ordre des `case`, locales) |
| constructeur de `TObjCMHexTile` 8C09AB58 | ordre des chargements des constantes flottantes après le deuxième `rand` (distance 17 à 19) |
| constructeurs de `TOMineIcon01` à `04` (8C13DF34…) | constante 0 de la phase sortie en tête par mwshc (distance 22 avec le plug-in) ; source gardée hors dépôt |
| `select_nearest_block` (8C08D1A4, 8C08F778), `find_nearest` (8C08DC98, 8C0902EC) | registres de l'inline et des adresses du point permutés ; sources présentes sans `@addr` |
| `PSOV2Encryption` 8C0382E8/8C038364 | `__l_divu` non reproduit (inchangé) |
| `apply_set_flags_snapshot` 8C09EE10, `unit_8C09ED28` | registres (inchangé, retentés) |

Non retentés : `slime_anim_set`, `get_draw_rect`, petite police, `color_fade_step_rgb`,
`TMovie::render_shadows` ([97](97-units-15a.md)).

## 5. Contrôle preuves ↔ symboles

`check_proofs_symbols.py -v` signalait une contradiction `nom-generique` sur 8C0F18A8 : la preuve
nommait `TOQuestTriggerBase::set_param` alors que le nom appliqué est `FUN_8c0f18a8`. La méthode
porte maintenant ce nom d'outil dans la preuve (rôle probable noté en commentaire) : 0
contradiction. Aucun fichier de l'US1 n'est « à relire ».

## 6. Auto-contrôle (20 fonctions, graine 2026)

`random.seed(2026); random.sample(lignes, 20)` sur les 180 lignes de `symbols/proofs.csv` qui citent
ce document ; chaque fonction recompilée par `tools/mw_compare.py` sur son fichier :

| Adresse | Nom appliqué | Fichier | Résultat |
|---|---|---|---|
| 8C078F70 | `TObjBoss1Floor_run_task` | `TObjBoss1Floor.cpp` | MATCH |
| 8C09EBB4 | `object_sets_update_group_flags` | `gap_8C09EA18.cpp` | MATCH |
| 8C10641C | `TShopEquipmentSequence_ctor` | `TShopEquipmentSequence.cpp` | MATCH |
| 8C106664 | `TShopEquipmentSequence_buy_sell_menu` | `TShopEquipmentSequence.cpp` | MATCH |
| 8C113DEC | `TLazerFenceSw_run_task` | `TLazerFenceSw.cpp` | MATCH |
| 8C078DB8 | `TBoss1DragonEffBreath_dtor` | `TObjBoss1Floor.cpp` | MATCH |
| 8C0904FC | `count_enemy_sets_in_room` | `TGroupEnemySetEditor.cpp` | MATCH |
| 8C112D08 | `TShopEquipmentGearSequence_on_nothing_to_sell` | `TShopEquipmentGearSequence.cpp` | MATCH |
| 8C1130D4 | `TShopItemTecSequence_open_sell_window` | `TShopItemTecSequence.cpp` | MATCH |
| 8C10BD18 | `TOBarrierEnergy01_update_open` | `TOBarrierEnergy01.cpp` | MATCH |
| 8C0E8594 | `item_shield_entries_release` | `TItemProShield.cpp` | MATCH |
| 8C1128A8 | `TShopEquipmentGearSequence_dtor` | `TShopEquipmentGearSequence.cpp` | MATCH |
| 8C10BC98 | `TOBarrierEnergy01_update_closed` | `TOBarrierEnergy01.cpp` | MATCH |
| 8C0F18C8 | `TOQuestTriggerBase_update_activation` | `TOQuestTriggerBase.cpp` | MATCH |
| 8C112BD4 | `TShopEquipmentGearSequence_open_sell_window` | `TShopEquipmentGearSequence.cpp` | MATCH |
| 8C0E8940 | `TItemProShield_get_item_data` | `TItemProShield.cpp` | MATCH |
| 8C09CE50 | `demo_record_buffer_init` | `TDemoCtrl.cpp` | MATCH |
| 8C032B70 | `str_trim_blanks` | `TDebugListWindow.cpp` | MATCH |
| 8C112F6C | `TShopItemTecSequence_buy_sell_menu` | `TShopItemTecSequence.cpp` | MATCH |
| 8C037048 | `dispatch_subcommand` | `TGameProtocol.cpp` | MATCH |

20/20 MATCH.

## 7. Points pour l'agent principal

- 8C0F18A8 : nom appliqué `FUN_8c0f18a8` ; rôle prouvé « borne à 0 puis range le paramètre »
  (`this` de `TOQuestTriggerBase`) : `TOQuestTriggerBase_set_param` possible (P4.29 respecté).
- `TObject_tasks.cpp` déclare `@unit TObject` alors que `tobject.cpp` ne porte pas `@unit` : l'unité
  est complète par la réunion des deux fichiers. Il définit des données (noms, chaînes) aussi
  définies ailleurs, sans conflit puisque chaque preuve est compilée seule.
- `TObjNpcMoja` 8C177EC0 et `TObjNpcBringer` 8C1781A0 (plage de l'US2) : même symptôme que P8.28
  (modèle dans r4, `this` dans r3) ; l'accesseur inline pourrait les lever.
- `TOMineIcon01.cpp` reste hors dépôt (non concluant).
- `run_proofs.sh` échouait au contrôle sur `TObjBoss2Dust.cpp`, fichier de l'US2 en cours.

## 8. Fichiers touchés

- `tests/mwshc/units/` modifiés : `TShopEquipmentSequence.cpp`, `TShopEquipmentGearSequence.cpp`,
  `TShopItemTecSequence.cpp`, `TGroupSetEditor.cpp`, `TGroupEnemySetEditor.cpp`.
- `tests/mwshc/units/` nouveaux : `gap_8C09EA18.cpp`, `TDemoCtrl.cpp`, `TOBarrierEnergy01.cpp`,
  `TObjBoss1Floor.cpp`, `TWindowSimpleStatus.cpp`, `TCameraPan.cpp`, `TGameProtocol.cpp`,
  `TEndingCtrl.cpp`, `TObjEZBoneRotPlayer.cpp`, `TBoss1DragonEffTail.cpp`, `TItemProShield.cpp`,
  `TItemProArmor.cpp`, `TObject_tasks.cpp`, `TObjDoorKey.cpp`, `TLazerFenceSw.cpp`,
  `TObjLazerFence4.cpp`, `TOQuestTriggerBase.cpp`, `TObjCMHexTile.cpp`, `TDebugListWindow.cpp`.
- `symbols/proofs.csv` (180 lignes ajoutées), `docs/45-codegen-patterns.md` (ajouts),
  `docs/101-units-16a.md` (ce document).
