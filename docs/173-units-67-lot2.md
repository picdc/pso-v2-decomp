# Phase 70, lot 2 : unités sans fichier d'unité

**Point d'étape** (fin du lot) : **+49 fonctions** dans quatre fichiers neufs, aucune unité complète.
Suite complète : 1 165 fichiers, 0 échec ; `check_proofs_symbols` : 0 contradiction (9 924 fonctions
prouvées). Restes : grosses fonctions non tentées et quasi-correspondances (ci-dessous).

## Résultats par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| TOAttackableCol | 15/34 | +16 | 31/34 | `tests/mwshc/units/TOAttackableCol.cpp` |
| TPhotonLine | 5/23 | +12 | 17/23 | `tests/mwshc/units/TPhotonLine.cpp` |
| TCMCharacter | 1/31 | +14 | 15/31 | `tests/mwshc/units/TCMCharacter.cpp` |
| TObjEneGyaranzo | 9/32 | +7 | 16/32 | `tests/mwshc/units/TObjEneGyaranzo.cpp` |

Compilateur `r3ide` partout, sans pragma.

## Notes par unité

- **TOAttackableCol** : l'unité contient trois classes : `TObjDFEndMove` (vue des lignes
  hexadécimales de la fin du jeu), `TObjHexLine` et `TOAttackableCol`. La table 8C34CECC de
  `globals.csv` (`TObjDFEndMove_params`, u32[13]) est lue comme quatre symboles séparés (cellules
  8C34CECC, pas de vue 8C34CEDC, origine 8C34CEEC, nom 8C34CEF4 ; cf. P8.409).
  `hex_line_view_update_scroll` reçoit `this` (méthode de `TObjDFEndMove` qui ne le lit pas).
  `TOAttackableCol` : constructeur inline dans `create` (this sur la pile), états rangés par une
  inline (P8.443), `switch` à `default` avant `case 0` (P8.440). `on_hit` rend `0.0f`.
- **TPhotonLine** : `TPhotonLine_tick_lifetime`, `TPhotonLine_spawn_photon_blast`,
  `TPhotonLine_apply_blast_to_targets` et `TPhotonLine_hit_room_enemies` reçoivent un
  `TPhotonLineBlast` (vtable 8C27B620), pas un `TPhotonLine` : écrites en fonctions C pour ne pas
  rattacher la classe (P4.29). `photon_blast_start` crée des `TPhotonMagicSquare` (pas des
  `TPhotonLineBlast`). `pm_mdl_release_assets` déplie `photon_chain_slots_reset` (définie plus haut).
- **TCMCharacter** : tâche par table statique de deux pointeurs de membres (comme `TObjDoor`).
  `TCMCharacter_release_textures` reçoit une entrée du cache de modèles (16 × 0x3AC octets,
  8C47BB6C), pas un `TCMCharacter` : fonction C. Patterns P8.436 à P8.438, P8.442.
- **TObjEneGyaranzo** : destructeur avec deux membres de fondu (0x3E8 `TMaterialFadeAdditive`,
  0x404 `TMaterialFadeAlpha`) et base `TObjEnemyCustom` (8C0C272C). `drop_mine` : slot +0x138
  (position d'un nœud) et `new TObjGyaranzoMine` dont le résultat n'est pas gardé.

## Impasses

- 8C26284C `TObjHexLine::render` (376 octets) : l'image garde `&d` et `&b` (Vec2 locaux) dans r10/r11,
  mwshc garde la couleur 0x20FFFFFF. Formes : ordre des déclarations, `last` hors boucle, couleur en
  tête de boucle, `Vec2f a, b, c, d`. permute.py : 147 octets au mieux.
- 8C2629C4 `TObjHexLine::update` (512 octets) : index `(k + (row & 1) * 3) * 3` puis `<< 2` dans l'image,
  mwshc plie en `* 12` ; registres de `this`, `dcol`, `drow` permutés. Formes : table 2D, table 1D,
  index en variable, lecture de `row` après l'appel. 306 octets.
- 8C2630E4 `sub6x91_handler` : 42 octets (`cmd` recopié dans r14 **après** le test nul, `o` dans r13).
  Formes : `if (!cmd) return`, condition unique, `o` déclaré en tête, inline d'aide (pire), comparaison
  inversée. permute.py : **6 octets avec `#pragma opt_propagation off`** et une copie locale de `cmd` ;
  sans le pragma, 42 octets (P8.326, non retenu).
- 8C168008 `TPhotonLine::run_task` : 4 octets (r11/r12 de `hit_ids` et `hit_count` permutés) ;
  `(long)hit_count >= 9` donne le `cmp/ge` (P8.441). permute.py : 4 octets.
- 8C09B4FC `cm_character_parts_reset` : trois copies locales de 8C290618 ; ordre des copies et des
  registres différent (~120 octets). Non soumis à permute.py.
- 8C09BC58 `chara_making_set_preview_motion` : le second `return` est un `bf ; rts` dans l'image ;
  formes : imbrication du second test. 62 octets.
- 8C09BF70 `chara_proportion_cell_models` : `cmp/pz r4` mort en tête (P8.438) ; `(void)(cell >= 0)`,
  `if (cell < 0) ;` et bornes doubles le suppriment ou l'allongent.
- 8C09BEE4 `chara_proportion_grid_cell` : 9 octets (deux feuilles `return 7/6` et `return 2/1` en ordre
  inverse) ; formes : négation, ternaire, opérandes inversés. permute.py : 9 octets.
- 8C09C7FC `chara_model_cache_evict_far` : 5 octets (pointeur de fin et constante 0x278 permutés) ;
  quatre formes de déclarations. permute.py : 5 octets.
- 8C108DEC `TObjEneGyaranzo_load_assets` : 30 octets autour de `new NodePointTable(objet, motion, 54.0f)`
  (ordre de préparation des arguments) ; formes : temporaire, modèle local, flottant local.

## Non tentées

TOAttackableCol : aucune. TPhotonLine : ctor/dtor de `TPhotonLineBlast` (8C1685C4, 8C168860),
`spawn_photon_blast` (610), `apply_blast_to_targets` (1 082), `photon_chain_register_blast` (672).
TCMCharacter : ctor (340), dtor (154), `bind_part_models`, `setup_model_parts` (432),
`state_update_parts`, `draw_cached_model`, `models_for_point`, `blend_vertices` (648),
`apply_blend` (1 078), `prefetch_next_part`, `cache_request`. TObjEneGyaranzo : ctor (448), `run_task`,
`select_phase` (482), `render`, `state_charge` (586), `on_hit`, `state_flinch`, `state_dying`,
`state_fire_missiles`, `spawn_debris_chips`, `spawn_node_chip`, `launch_missiles` (1 094),
`collect_targets`, `state_appear`, `state_return_to_spawn`.

## permute.py

Cinq appels (`--jobs 2`, 3 minutes) : 8C26284C (147 octets), 8C2630E4 (6 octets avec pragma seulement),
8C168008 (4), 8C09C7FC (5), 8C09BEE4 (9). Aucune correspondance intégrée.

## Patterns versés dans docs/45

P8.435 à P8.443 (P8.441 observé, non prouvé ; les autres prouvés).

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 49 (`random.seed(2026)`, `random.sample`) : 8C262818 8C1683B8 8C09B78C
8C109EC0 8C09CCC8 8C262700 8C263000 8C09C8D0 8C09CC5C 8C09B8C0 8C169568 8C09BE28 8C09CC84 8C09B71C
8C09B650 8C26321C 8C2620D8 8C2626BC 8C262460 8C262D14. Toutes à l'octet dans la suite complète, et
le nom de chacune relu contre `functions.csv` (même nom ou méthode de même classe) : **20/20 conformes**.
