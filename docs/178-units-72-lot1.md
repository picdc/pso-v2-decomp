# Phase 75, lot 1 : TObjEneMoja et TObjGrass (reprises), TItemMag (neuve)

## Point d'étape (fin du lot)

- **TObjEneMoja** : 25 → **31/32** (+6). Reste le constructeur (8C038448, `this` sur la pile, P3.5).
- **TObjGrass** : 29 → **34/36** (+5). Restent le constructeur (8C04CA48, P3.5) et `state_return`
  (8C04DDAC, 11 octets).
- **TItemMag** (neuve) : `tests/mwshc/units/TItemMag.cpp` créé (`@unit-partial`), 5 → **34/55** (+29).
- Total : **+40 fonctions**. Aucune unité complétée. Patterns : **P8.820 à P8.826** (docs/45).
- `tools/run_proofs.sh` (worktree) : 1 207 fichiers, 0 échec, 11 248 fonctions recompilées.
  `check_proofs_symbols.py -v` : 0 contradiction.

## TObjEneMoja (8C038448-8C03B364)

- Prouvées : `state_hop` 8C039248, `state_turn_and_jump` 8C039620, `state_punch` 8C039F28,
  `state_cast_technique` 8C03A250, `state_jump_attack` 8C03A974, et `state_chase` 8C039A2C
  (impasse de la phase 74).
- Formes notables :
  - locales sur la pile déclarées dans l'ordre inverse des adresses (la première déclarée est la plus
    haute) ;
  - coups de zone : `take_hit` (slot 25, `HitInfo` par valeur, rend un `float`) puis `knock_back`
    (slot 27) ; coup de poing : `can_be_hit` (slot 22), `apply_hit` (slot 24), `knock_back` ;
  - `switch` à un cas (P7.26) quand l'image a `bt ; bra` avec un pool entre les deux :
    `switch (f_03A4)` (punch), `switch (entry_param6)` (cast, deux fois) ;
  - `if (n) … else …` pour un compte de cibles (punch) ; `punch_count >= 3`, pas `> 2` ;
  - `state_turn_and_jump` passe par la globale `csn_work_vec0` (8C4800A0) ;
  - `state_chase` : ordre des paramètres déclarés de `entity_steer_toward_point` (P8.821).
- Impasse : **8C038448** constructeur, non retenté (P3.5 ; 374 octets en phase 74).

## TObjGrass (8C04CA48-8C04FE44)

- Prouvées : `state_idle` 8C04D7A4, `state_chase` 8C04DEF0, `state_attack_arms` 8C04E3F0,
  `state_attack_jump` 8C04E804, `state_shoot_web` 8C04F0DC.
- Formes notables :
  - `state_idle` : retour vers le point d'apparition en trois pas (même code que
    `TObjEnePackBase::update_idle`) ; le premier pas exige `csn_work_vec1.x = csn_work_vec1.y = 0.0f`
    (P8.820) ; `fabsf(x) < fabsf(z)` (ordre des appels) ; `switch (roam_mode)` à un cas ;
  - `state_chase` : membre `MotionDef *motion_table` typé (P8.822), locales `speed`, `turn`, `d`
    en tête dans l'ordre des registres (fr15, r14, fr14), `default:` avant `case 0:` ;
  - `state_attack_jump` : compteur `long j` propre à la boucle de contact et `TObjEnemy *e` déclaré
    avant la boucle (r13 = j, r14 = e) ; `v.x = v.z = 0.0f; v.z = jump_distance;` ;
  - `state_shoot_web` : la déclaration de `TObjGrassWeb` est remontée avant les fonctions.
- Impasses :
  - **8C04CA48** constructeur (premier jet, sans `@addr`) : 753 octets ; `this` sur la pile (P3.5),
    les copies de `pos` gardent les adresses de `pos` et de `dest`. `permute.py` : 516 octets
    (3 000 essais, variantes sans valeur).
  - **8C04DDAC** `state_return` : 11 octets. Essayé en plus : locales `d`, `r`, `sp` en tête (11).
    L'image charge `view_range` et `speed` avant la première comparaison ; mwshc charge `speed` dans
    le délai du `bt.s`.

## TItemMag (8C07D37C-8C080074)

- Classe : mag, base `TItemEquipBase` (vtable 8C26F744, 0x228 octets). Champs repris de
  `symbols/class-fields.csv` (statistiques +0x1E4..+0x1EE, sous-objets +0x1F4, images d'effet +0x218,
  invincibilité +0x21C, drapeaux +0x224). Porteur : `MagOwner` (minuterie d'invincibilité +0x5C8,
  palette d'actions +0x4C0, niveaux de photon blast +0x418 + 0x88).
- Prouvées (29) : `update_visibility`, `mag_effect_shifta_deband`, `_resta`, `_reverser`,
  `_kind5_update`, `_kind2_update`, `_kind3_update`, `_invincibility`, `mag_invincibility_start`,
  `_cancel`, `_refresh_owner`, `mag_try_activate_effect`, `mag_set_effect_state`, `trigger_effect`,
  `target_slot_ctor` (écrit `TargetSlot::TargetSlot()`), `feed`, `mag_get_evolution_stage`,
  `mag_set_sub_objects_visible`, `local_player_in_photon_chain_pose`,
  `mag_owner_is_walking_or_running`, `tick_effect_timer`, `mag_effect_matches_owner_state`,
  `activate`, `deactivate`, `validate`, `mag_assign_photon_blasts`, `load_pmt_params`,
  `mag_evolve_level10_by_class`, `mag_evolve_to`.
- Formes notables :
  - annulation d'invincibilité par une aide inline `mag_cancel_invincibility` (pointeur `long *t =
    &o->invincible_timer`), dépliée dans `mag_set_effect_state` et `trigger_effect` ;
  - `mag_try_activate_effect` : prédicat inline (P8.824), `switch (kind)` avec `default:` en tête ;
  - `feed` : résultat dans une locale (`if (item) {…} else r = 0;`) ;
  - `mag_get_evolution_stage` : `if … return; else return 0;` (P8.823) ; `mag_evolve_to` déplie la
    même lecture par l'aide inline `mag_stage` ;
  - `mag_evolve_to` doit être définie **après** ses appelants, sinon mwshc la déplie dans
    `mag_evolve_level10_by_class` (ordre des fonctions, P8.420) ;
  - `TargetSlot` (id `unsigned short` 0xFFFF, `float` à +4) : son constructeur est
    `target_slot_ctor` ; `TechTargets t;` appelle `__construct_array(…, 8, 11)`.
- Impasse : **8C07E128** `mag_cast_support_technique` (sans `@addr`) : 81 octets. L'image garde le
  zéro de `active` dans r4 dès le début du cas 17. Essayé : `long z = 0` (81), `short z = 0` (81),
  `active` affecté avant `id` (100). `permute.py` : 68 octets (3 000 essais).
- Non tentées (20) : constructeur 8C07D3C8, `on_equip` 8C07D5A4, `on_unequip` 8C07D680,
  `get_item_data` 8C07D754, `draw_equipped` 8C07D83C, `update_equipped` 8C07D9C4,
  `mag_apply_feed_stats` 8C07E004, `feed_item_data` 8C07E250, `mag_check_activation_triggers`
  8C07E398 (1 474), `mag_check_evolution` 8C07EAF8, `mag_apply_evolution` 8C07EBC4,
  `mag_evolve_level35_by_stats` 8C07ECF4, `mag_evolve_level50_by_stats` 8C07EDF0 (968),
  `mag_get_dominant_stats_mask` 8C07F2A8, `mag_load_model_data` 8C07F400 (1 084),
  `mag_sub_objects_apply_state` 8C07F934, `mag_evolve_by_section_id` 8C07F9F0,
  `mag_roll_activation_chance` 8C07FB6C, `mag_meets_item_requirement` 8C07FE4C, `on_reequip` 8C07FFF8.

## permute.py

- 8C04CA48 (constructeur Grass) : 753 → 516 octets, 3 000 essais, sans forme exploitable.
- 8C07E128 (`mag_cast_support_technique`) : 81 → 68 octets, 3 000 essais.

## Points à vérifier

- `symbols/proofs.csv` et translation-units.csv : à reporter (40 fonctions, un nouveau fichier).
- 8C07E1F8 : `functions.csv` dit `target_slot_ctor` ; la preuve l'écrit `TargetSlot::__ct`
  (`__ct__10TargetSlotFv`), comme `TBoss3VoloptP01.cpp`.
- Signature de `entity_steer_toward_point` (8C044F30) : P8.821 impose l'ordre `(e, float, float,
  long, Vec3f)` en source ; l'ABI ne permet pas de trancher l'ordre réel.
- Noms de slots posés dans les preuves (à confirmer) : `TObjEnemy` slot 22 `can_be_hit`, 24
  `apply_hit`, 25 `take_hit` (rend un `float`), 27 `knock_back`, 57 `slot_57` (Grass, appelé avec 0
  en Ultimate quand la toile touche) ; `TItem` slot 31 `get_item_data`, 38 `feed_item_data`.
- `MagOwner` : `phase_mask` +0x310, `player_flags` +0x350, sous-structure de photon blasts +0x418
  (tableau à +0x88), `action_palette` +0x4C0 : noms de preuve.
- P8.820 suggère une reprise de `TObjEnePackBase::update_idle` (8C0E404C, 16 octets, même pas).

## Usage

- Environ 175 appels d'outils.

## Auto-contrôle (graine 2026)

- 20 fonctions tirées parmi les 40 `@addr` du lot (`random.seed(2026)`, `random.sample`) : **20/20
  MATCH**, symbole cohérent avec `functions.csv` (par exemple 8C04DEF0 `TObjGrass_state_chase`,
  8C07FDA8 `TItemMag_load_pmt_params`, 8C039A2C `TObjEneMoja_state_chase`).
