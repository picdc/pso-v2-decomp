# Phase 77, lot 3 : TObjEneBm3FlyNest (unité neuve) ; TBoss3VoloptCore (suite)

**Bilan** : **+123 fonctions** prouvées. TObjEneBm3FlyNest passe de 26/144 à 141/144, TBoss3VoloptCore
de 48/67 à 56/67. Aucune unité complétée. Patterns P8.1020 à P8.1030 (docs/45). `run_proofs.sh`
complet : 1 218 fichiers, 0 échec, 0 erreur. `check_proofs_symbols.py -v` : 0 contradiction.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| TObjEneBm3FlyNest (neuve) | 26/144 | +115 | 141/144 | `tests/mwshc/units/TObjEneBm3FlyNest.cpp` (nouveau, 3 `near`) |
| TBoss3VoloptCore | 48/67 | +8 | 56/67 | `tests/mwshc/units/TBoss3VoloptCore.cpp` (1 `near` de plus) |

Les 26 fonctions déjà prouvées de TObjEneBm3FlyNest (enemies.cpp, entities.cpp, dtors.cpp,
families_p9.cpp, families_p12.cpp, object_creates.cpp) ne sont pas recopiées.

## TObjEneBm3FlyNest (8C0579D0-8C05BE18)

L'unité contient trois classes : la mouche porteuse `TObjEneBm3FlyNest_CarryFly` (vtable 8C26DB00,
0x6C octets), le nid `TObjEneBm3FlyNest` (vtable 8C26D93C, 0x4A4 octets, fondu alpha en +0x45C), puis
la base commune `TObjEneDD` (vtable 8C26DCDC, 0x3A8 octets) et ses aides libres.

Prouvées (115) :

- CarryFly : constructeur (`this` sur la pile, P3.5), `run_task`, `render`.
- Nid : `load_assets`, `release_assets`, `bm3_fly_nest_assets_get`, destructeur, `run_task`,
  `run_phase`, `on_death`, `on_hit`, `update_collision_spheres`, `update_spawn_request`,
  `init_params`, les dix états (`release_carry_flies`, `spawn_flies`, `idle`, `release_flies`,
  `enter_second_form`, `idle_second_form`, `release_flies_loop`, `flinch`, `dying`,
  `remove_when_empty`), `remove_child`, `get_spawn_point`, `update_edit_mode`, les deux rappels de
  nœud, `render`, `render_edit_mode`.
- TObjEneDD et aides : constructeur, `update`, `update_immobilizing_status`, `update_phase`,
  `set_phase`, `save_prev_phase`, `set_ai_state`, `load_bml_model`, `load_bml_single`,
  `enemy_reset_map_state_entry`, `call_init_from_enemy_entry`, `clear_spawn_fields`,
  `print_location_offset`, `init_as_child`, `clear_damage_state`, `was_hit_from_point`, les quatre
  `find_nearest_*`, `players_sorted_by_distance(_shared)`, `probe_obstacle_ahead`,
  `compute_step_stop_at_wall`, `compute_step_up_to_wall`, `update_floor`, `land_on_floor`, les six
  `enemy_move_*`, `is_blocked_for`, `enable/disable_obstacle_probe`, `init_position`,
  `attack_probe_create/release`, les fonctions de sphères (masques, positions monde/locale,
  matrice, placement), `update_collisions`, `v96`, les tests d'entités, `player_is_ranger/android`,
  les six frappes de sonde, les quatre reculs, `set_attribute_abeast`, (in)vincibilité, sphères
  actives et ciblage, les trois tirages, `set_drop_rt_index`, `init_battle_params`,
  `reload_battle_params_keep_hp`, `draw_ground_shadow_at`, `nj_control_3d_clear_0x400`,
  `add_radar_marker`, `remap_se_id`.

Formes réglées :

- Fichier rangé dans l'ordre des adresses : une fonction définie plus haut est dépliée
  (`TObjEnemy_set_phase` dans `on_hit`, `entity_is_alive` dans `entity_can_see_entity`).
- Gardes `if (phase == 9) return;` séparés (P8.1020) ; rappel de nœud en `switch (idx) { case 36:
  case 45: }`.
- `#pragma inline_depth(1)` autour des cinq `enemy_move_*` (P8.1022) ; `if (!(h = probe(…)))`
  (P8.1023) ; sonde renvoyant le résultat de `csnVector` (`CsnHit *`, point en +0, normale en +0xC).
- Aide `spawn_fly()` partagée par trois états, appelée directement (une aide qui l'appelle dépasse
  la profondeur 2) ; `if (!(child_count > 6))` (P8.1024).
- États : `case 4, 3, 0, 5` (P8.544), cas vides 1 et 2 pour la table de `release_flies_loop`,
  `switch (*step)` pour les sous-états, pointeurs locaux vers les compteurs (`long *counter =
  &state_counter;`), `(*counter)++; if (*counter >= 4)`.
- `call_init_from_enemy_entry` et `init_battle_params` : membres de TObjEneDD dans le constructeur
  (sans effet, voir les impasses).
- `motion_list` typé `MotionEntry *` (P8.822) ; constante 2π `6.283184f` (P8.1030).
- Locales dans l'ordre des registres (`k, i, n` pour `players_sorted_by_distance`, `best, i, n`
  pour `find_nearest_*`), boucle sans locale `n` dans `v96` (P8.1026).

Gardées en `near` (3) :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C057FDC | ctor TObjEneBm3FlyNest | 28 octets (ordre des chargements avant `call_init_from_enemy_entry` et `init_battle_params` : `this` relu en premier dans l'image) | boucles à compteurs séparés (52 → 28) ; appels en membres ; `permute.py` 3 000 essais : 28 |
| 8C0596F8 | `target_has_room` | 4 octets (r11/r12 des décalages 0x3CC/0x3D4) | cinq formes (locales, `if` imbriqué, `while`, temporaire) ; `permute.py` 2 700 essais : 4 |
| 8C05A9F8 | `enemy_compute_step_slide_wall` | 405 octets (trame 44 contre 40, registres flottants) | deux places de `Vec3f t` ; `permute.py` 3 000 essais : 359 |

## TBoss3VoloptCore (8C1383A0-8C13C338)

Prouvées (8, toutes jamais tentées) : `state_phase1_intro` 8C1397E4, `state_phase1` 8C139978,
`phase2_intro` 8C139C00, `spawn_parts` 8C139EBC, `volopt_reposition_player` 8C13A3A8,
`state_orbit_monitors` 8C13BA30, `state_face_center` 8C13BCB8, `state_travel_ring` 8C13BF94.

Formes réglées :

- Paramètres de caméra (`VoloptCamParams`) écrits champ +1 puis champ +0 (P8.1028).
- `volopt_all_monitors_destroyed(this)` : paramètre inutilisé (P8.1029).
- `spawn_parts` : `TBoss3VoloptHiraisin(parent, short, long)`, `TBoss3VoloptMonitor(parent, short,
  long, long, long)`, délai calculé dans une locale avant le `new`, `TBoss3VoloptCore_spawn(this,
  volopt_phase1_entity_id = id + 0x22, f_0030 + 0x22)` (P8.1027) avec le prototype `(…, unsigned
  short, long)`.
- `state_travel_ring` : `<= volopt_core_turn_speed` en premier, seuil `<= -0x238E` ; calcul de
  l'anneau écrit en clair (le fichier est en `auto_inline off`).
- `volopt_reposition_player` : aide inline `entity_has_name` (`movt`) pour les deux noms exclus.

Gardée en `near` (1) :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C13B130 | `state_ram_player` | 19 octets (copie `home_pos = pos` : décalage 0x3B8 en r0 contre r3) | copie champ par champ (pire) ; `permute.py` 2 900 essais : 45 → 19 (`a.x` écrit après `a.y`, gardé) |

Non tentées (2) : `phase1_think` 8C138A4C (982 octets), `phase2_think` 8C138F2C (1 554 octets).
Les impasses de docs/179-units-73-lot3.md ne sont pas reprises.

## permute.py

Six lancements (`--jobs 2 --max-minutes 3`) : 8C05B4F8 (MATCH en 4 essais, forme ordinaire sans
pragma, P8.1026), 8C0596F8 (4 octets, sans gain), 8C05A9F8 (405 → 359), 8C057FDC (28, sans gain),
8C13B130 (45 → 19, une permutation reprise).

## Lecture de `mw_compare.py --diff`

La colonne de gauche est le code compilé (pool à `! 0` pour les symboles masqués), celle de droite
l'image. Après une table de sauts, l'alignement côte à côte peut décaler la colonne de droite :
relire l'image avec `sh-elf-objdump` aux mêmes adresses avant de conclure.

## Points à vérifier

- Noms `@sym` nouveaux (globales absentes de globals.csv ou nommées ici) : `bm3_fly_nest_work_ids`
  8C478448, `bm3_fly_nest_work_ref` 8C478450 (l'export les voit dans `bm3_fly_nest_work` u32[10] et
  `…_data_8C478458` ; le code les charge par trois littéraux distincts), `bm3_fly_nest_bml`
  8C2FED44, `bm3_fly_nest_strings` 8C2FEE20 (+0x19F « bm_ene_bm3_fly_a.bml », +0x1B4.. textes
  d'édition), `bm3_fly_nest_release_velocity` 8C2FEDFC, `bm3_fly_nest_shadow_size` 8C2FEE08,
  `bm3_fly_nest_edit_shadow_size` 8C2FEE14, `bm3_fly_nest_spheres` 8C2FECCC,
  `bm3_fly_nest_motion_table` 8C2FED54, `bm3_fly_nest_variant_params` 8C2FECB0,
  `TObjEneBm3FlyNest_name` 8C2FEDF4, `TObjEneBm3FlyNest_CarryFly_name` 8C2FEDF8, `TObjEneDD_name`
  8C2FF020, `entity_knock_back_kind15/16/17_params` 8C2FF030/38/40 (éléments 1 à 3 de
  `entity_knock_back_kind18_params`), `bm3_fly_nest_capture_nodes` 8C2900B0, `edit_marker_object`
  8C2FD5C8, `volopt_phase2_intro_eye` 8C31EB6C (cible = `eye + 3`).
- Prototypes : `enemy_probe_obstacle_ahead` rend le pointeur de `csnVector` (`CsnHit *`, pas un
  booléen) ; `enemy_move_slide_*` reçoivent `(e, s, c, speed)` ; `TObjEneDD::find_floor` (slot 19)
  reçoit le point ; `players_sorted_by_distance_shared(e, range)` ; `TObjEneBm3FlyNest_CarryFly`
  ctor `(nest, start, dest, origin inutilisé, compteur, index)` ; `TBoss3VoloptCore_spawn(parent,
  u16, long)` (était `u16, u16`) ; `volopt_all_monitors_destroyed(void *)` ;
  `TBoss3VoloptHiraisin(parent, short, long)` ; `TBoss3VoloptMonitor(parent, short, long, long,
  long)` ; `TObjEnemy_set_drop_rt_index` écrit +0x38C, lu aussi comme identifiant de son par
  `TObjEnemy_remap_se_id`.
- Champs : CollSphere `+0x0C` rayon (écrit par les frappes de sonde) ; TObjEneDD `+0x39C`
  `wall_hit_frames`, `+0x3A0` `no_floor_frames`, `+0x3A4` `obstacle_probe_on` conformes à
  field-names.csv ; TBoss3VoloptCore `+0x3B8` position de retour, `+0x3C4` indice de la table de
  bélier, `+0x3D0` état de reprise, `+0x3D4` minuteur, `+0x3E8` particule, `+0x3EC` angle sauvé ;
  TBoss3Volopt `+0x3A0` minuteur d'état, `+0x420` compteur de cibles.
- Slot 67 de TObjEnemyCustom (+0x114) appelé par `on_6x15` et `state_ram_player` : laissé `v67`.
- `run_proofs.sh` compte 11 804 fonctions recompilées dans ce worktree (11 646 en fin de phase 76,
  +123 ici) : l'écart de 35 reste à expliquer à l'intégration.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 123 nouvelles, relues contre `mw_compare.py` et
`symbols/functions.csv` : 20/20 en MATCH et de nom cohérent (8C058684, 8C058934, 8C059888,
8C05A240, 8C05A644, 8C05AFCC, 8C05B0F4, 8C05B2B0, 8C05B2DC, 8C05B3E8, 8C05B4F8, 8C05B558, 8C05B5B4,
8C05B910, 8C05BAA0, 8C05BC44, 8C05BCAC, 8C05BE04, 8C05BE18, 8C13BCB8).

## Usage

Environ 240 appels d'outils.
