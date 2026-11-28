# Phase 69 — lot 5 : unités sans fichier d'unité

**Point d'étape (fin de lot)** : 143 fonctions prouvées à l'octet, 6 fichiers d'unité créés,
4 unités complétées (`TObjQuestColBase`, `TORockCaveBrakable`, `TObjMotion`, `TItemMagEditor`).
`TOTrapAncient02R` est à 25/27 et `TTecPlayerInfluence` à 31/36. Suite complète : 1 133 fichiers,
0 échec. `check_proofs_symbols` : 0 contradiction. Rien n'est commité. Identifiants P8.390 à P8.399
versés dans docs/45.

Compilateur : `r3ide`, `-O4`, pour les six fichiers. Aucun autre compilateur n'a servi.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| TObjQuestColBase | 9/40 | 31 | 40/40 (complète) | `tests/mwshc/units/TObjQuestColBase.cpp` |
| TORockCaveBrakable | 22/39 | 17 | 39/39 (complète) | `tests/mwshc/units/TORockCaveBrakable.cpp` |
| TOTrapAncient02R | 14/27 | 11 | 25/27 | `tests/mwshc/units/TOTrapAncient02R.cpp` |
| TObjMotion | 4/34 | 30 | 34/34 (complète) | `tests/mwshc/units/TObjMotion.cpp` |
| TItemMagEditor | 8/39 | 31 | 39/39 (complète) | `tests/mwshc/units/TItemMagEditor.cpp` |
| TTecPlayerInfluence | 8/36 | 23 | 31/36 | `tests/mwshc/units/TTecPlayerInfluence.cpp` |

Les unités complètes portent `// @unit`, les deux autres `// @unit-partial`. Aucun `@addr` déjà
prouvé dans un fichier partagé n'est repris ; aucun fichier partagé n'est modifié.

## Notes par unité

- **TObjQuestColBase** : constructeur de base inline (filles en `this` sur la pile, P3.5),
  destructeur de base inline, état de passage du joueur en inline (0, 1, 2, 3). Les noms
  `const char *X_name` sont définis juste avant les fonctions de chaque classe pour l'ordre du pool
  (P8.391). `quest_col_delete_by_id` : `cur = o; o = o->m_next;` en tête de boucle, prédicat de nom
  inline par terme (P7.31). Copie du vecteur de retour par structure (`mov.l` x 3).
- **TORockCaveBrakable** : `#pragma inline_depth(4)` (création `new` → constructeur → deux
  constructeurs parents inline). Tables de sphères indexées (P8.396). Tâche : P8.390. Fragments :
  deux agrégats locaux initialisés (copiés depuis des constantes anonymes), comme
  `TOTrapAncient01::spawn_break_effects`.
- **TOTrapAncient02R** : déclarations reprises de `units/TOTrapAncient01.cpp` et `units/TOTrap.cpp`
  (`load_state`, `save_state`). Les tests flottants sont écrits dans le sens de l'image
  (`if (l < 7) l += 1; else …`). Dans `update_tracking` de 02R, l'ordre des `case` de la technique
  est 1, 0, 2, 3, 4 ; le test de salle est `t->room2 == room2 || t->room == room || t->room == room2`.
- **TObjMotion** : contient aussi `TObjBase` (vtable 8C26C7FC, base des entités). L'ordre de
  définition décide du dépliage automatique : `set_motion` est placé avant `resolve_motion` (sinon
  mwshc le déplie, P4.35/P4.36). Accesseur de drapeau inline (P8.284) pour les tests `0x100` et
  `0x200`. `entity_motion_at_end` et `frame_reached` écrivent le prédicat en ligne (pas d'inline).
- **TItemMagEditor** : copie possédée de chaîne (P8.393), cast des adresses constantes (P8.392),
  statiques locales à garde contiguë (P8.394), `#pragma auto_inline off` autour de
  `icon_line_item_assign_string` (P4.35), locale `char *buf = text_buffer` avant
  `item_get_display_name`. Le tableau des difficultés est défini après `set_no_mail` (ordre du pool).
- **TTecPlayerInfluence** : `#pragma auto_inline off` autour des enveloppes de collecte et de
  `entity_is_action_object` (appelés par `jsr` dans l'image). Compteurs de boucle distincts (P8.397).

## Impasses

- **`TOTrapAncient02R::TOTrapAncient02R` 8C14D834** (15 octets) : registres r6/r7 du rayon de
  détection dans la répétition du constructeur de 02. La même suite correspond dans 8C14CF74. Formes
  essayées : bornes `>= 0x100` et `>= 5` (corrigées), accès `entry->object`. `tools/permute.py` :
  115 essais en 3 minutes, 15 octets. Forme gardée sans `@addr`.
- **`TOTrapAncient02R::init_level` 8C14E310** (2 octets, `bf` au lieu de `bf.s`) : cinq formes
  (somme regroupée, retours explicites, locale). `tools/permute.py` : MATCH en 4 essais **avec**
  `#pragma opt_common_subs off` ; observation P8.398, pas d'`@addr` (P8.326).
- **`tech_collect_targets_pvp` 8C0B6120** (21 octets, r11..r14 permutés) : cinq formes de
  déclaration (`long i`, `TObjEntity *b`, `long n` dans la branche, compteur `j`). `tools/permute.py` :
  meilleur écart 5 octets en 3 761 essais (temporaires `TObjColli *_t = c;` et `void *_t = h;`,
  artificielles). Forme gardée sans `@addr`.
- **Non tentées** (taille) : `tech_collect_entity_hits` 8C0B5BAC (620), `tech_collect_enemy_hits`
  8C0B5E58 (514), `TLightFlash::run_task` 8C0B68B4 (356), constructeur de `TTecPlayerInfluence`
  8C0B6DD8 (398, base `TEffect`).

## `tools/permute.py`

Trois appels (`--jobs 2 --max-minutes 3`) : 8C14E310 MATCH à pragma (observation P8.398), 8C14D834
sans progrès (15 octets), 8C0B6120 de 21 à 5 octets (sans correspondance). Aucune variante intégrée.

## Points à vérifier par l'agent principal

- **Noms et `this`** (P4.29) : `entity_capture_node_matrices_shared` 8C01CFC0 est écrite en méthode
  `TObjMotion::capture_node_matrices` (Ghidra la donne sur `TBoss3VoloptP01`) ; `TObjMotion_frame_reached`
  8C01CF68 est une méthode de `TObjMotion` (Ghidra : `TObjEneDD_ST *`). Les trois fonctions de
  dessin et `entity_capture_node_matrices` prennent un `TObjMotion *`.
- **Globales posées par `@sym` absentes de `globals.csv`** : `node_matrix_cursor` 8C42D668,
  `difficulty_short_names` 8C3287E0, `TObjMotion_name` 8C2EEEA8, les noms 8C328700..8C32871C et
  8C334EBC..8C334F00, `rock_cave_s_collision_spheres` (lu comme un tableau de trois jeux de 0x2C),
  `text_prefix_8C2930B8`, `TOTrapAncient02_name` 8C321048, `TOTrapAncient02R_name` 8C32104C.
- **Découpage** : les noms de `TORockCave` 8C334EBC..8C334F00 et le pool de chaînes 8C33525E
  sont partagés avec l'unité `TORockCave` (fichier séparé) ; `TItemMagEditor` contient les lignes
  d'icônes, l'éditeur de mag et `TWindowShop` ; `TObjMotion` contient `TObjBase`.
- **docs/45** : vérifier les ancres des liens de l'index (P8.390 à P8.399) à la fusion.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 143 `@addr` du lot (`random.seed(2026)`, `random.sample`) et relues
contre la sortie de `tools/run_proofs.sh -v` et le désassemblage : **20/20 MATCH**, rôles conformes
(par exemple 8C19E500 `quest_col_delete_by_id`, 8C01C5F0 `TObjMotion::advance_motion`, 8C0B6CC4
`TProximityLight::run_task`, 8C19FC78 `icon_line_item_set_object_color`).
