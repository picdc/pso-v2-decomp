# Phase 74, lot 1 : TObjEneNanoDrago et TObjCMAssignMenu (reprises), TObjEneMoja et TObjGrass (neuves)

## Point d'étape (fin du lot)

- **TObjEneNanoDrago** : **37/38**, sans changement. Le constructeur (8C0BFBC8) reste en impasse.
- **TObjCMAssignMenu** : **40/42**, sans changement de compte. `TObjCMProportion::render` (8C09A294)
  passe de 23 à **14 octets** (P8.740). `TObjCMHairMenu::render` (8C099360) n'est pas tentée.
- **TObjEneMoja** (neuve) : `tests/mwshc/units/TObjEneMoja.cpp` créé (`@unit-partial`), **+22 fonctions**,
  **25/32** (3 déjà prouvées dans families_p8/p9).
- **TObjGrass** (neuve) : `tests/mwshc/units/TObjGrass.cpp` créé (`@unit-partial`), **+24 fonctions**,
  **29/36** (5 déjà prouvées dans families_p8/p9/p14_reps).
- Total : **+46 fonctions**. Aucune unité complétée. Patterns : **P8.740 à P8.742** (docs/45).
- `tools/run_proofs.sh` (worktree) : 1 200 fichiers, 0 échec, 11 039 fonctions recompilées.
  `check_proofs_symbols.py -v` : 0 contradiction.

## TObjEneNanoDrago (8C0BFBC8-8C0C26B4)

- Constructeur 8C0BFBC8 : diff relu, rien de neuf tenté (effort borné). L'image calcule `mov #0,r6`
  juste après `init_from_set_entry`, garde `&TObjEneNanoDrago_model` dans r13 et utilise r9/r11 pour la
  copie de `move_from` ; mwshc choisit r12 pour le zéro et r13 pour un décalage. C'est un écart
  d'allocation de registres, comme pour `TObjEneGyaranzo` (8C108AF0) et le constructeur de Moja
  ci-dessous (trois constructeurs `TObjEnemy*` avec `this` sur la pile, P3.5).

## TObjCMAssignMenu (8C098750-8C09AA90)

- **8C09A294** `TObjCMProportion::render` : `a = panel_fade; draw_icon_a(18, a * a, cm_menu_icon_pos);`
  (P8.740) : 23 → 14 octets. Reste l'ordonnancement de la première barre (`mov r6,r0 ; add #24,r0`
  placé avant deux `fmov`, `mov #4,r5` après le `mova` de 330.0).
- `permute.py` (deux passes, graines 0 et 7) trouve la correspondance exacte, mais seulement avec
  `#pragma opt_common_subs off` (P8.742). Formes ordinaires essayées ensuite sans gain : `[7]` puis `[5]`
  séparés (14), `[5]` puis `[7]` (16), locales `x0`/`x1` (14), tableau `Vec2f[4]` (14), `[7] = [5]`
  (167), pointeur `p = &points[4]` (302), copie `float xx = x` (14).
- **8C099360** `TObjCMHairMenu::render` : non tentée (1 426 octets).

## TObjEneMoja (8C038448-8C03B364)

- Classe : Hildebear, base `TObjEnemy` (0x3D4 octets), vtable 8C26CC8C. Champs propres : dormant
  +0x390, coups de suite +0x3A0, +0x3A4, enfoncement de mort +0x3A8, chances d'attaque +0x3AC/+0x3B0,
  trace d'attaque +0x3B4, fondu alpha `CameraFade` +0x3B8. Tables de combat 8C473500..8C47350C,
  modèle 8C473510, table de points 8C473514.
- Prouvées (22) : destructeur, `load_assets`, `release_assets`, `run_task`, `render`, `search_target`,
  `update_paralysis`, `update_freeze`, `ai_idle`, `state_idle`, `ai_move`, `is_target_in_attack_range`,
  `ai_attack`, `on_miss`, `state_after_miss`, `on_hit`, `state_flinch`, `on_death`, `state_death`,
  `init_rare_variant`, `init_idle_delay`, `get_technique_level`.
- Formes notables :
  - `switch` à un cas pour `bt ; bra` (P7.26) : `switch (f_03A4)` dans `ai_move`, `switch (dormant)`
    dans `state_idle`, `switch (difficulty)` dans `load_assets` ;
  - ordre des `case` = ordre des blocs (P7.13) : `case 2`, `case 1`, puis `case 0: default:` dans
    `ai_attack` ; `default:` avant `case 7` dans `on_miss` ;
  - `if (base()) { switch …; return 1; } return 0;` dans `update_paralysis` (P8.65) ;
  - vecteurs locaux par affectations de champs, pas d'agrégat (sinon copie de `.data`, P8.78) ;
    deux vecteurs de `load_assets` déclarés `zero` puis `off` (P8.377) ;
  - `long h = attack_data->half_angle;` avant le calcul flottant (P8.741) ;
  - `motion_frame < motion_speed * 30.0f * 0.5f` (côté de la comparaison, P8.51) ;
  - variante rare par l'inline `moja_set_variant` (trois copies du même code).
- Impasses :
  - **8C038448** constructeur (sans `@addr`) : `this` sur la pile (P3.5). Premier jet : 712 octets
    d'écart ; l'image garde les adresses de `pos` et de `dest` pour les quatre copies de vecteurs.
    Essai d'un pointeur `Vec3f *p = &pos` : 658 octets. `permute.py` : 374 octets au mieux (3 000 essais).
  - **8C039A2C** `state_chase` (sans `@addr`) : 48 octets au mieux. mwshc garde le décalage 0x36C de
    `variant_params` dans un registre à travers l'appel `entity_steer_toward_point` ; l'image le
    recharge. `permute.py` : correspondance seulement avec `opt_common_subs off` et
    `opt_loop_invariants off` (P8.742). Essayés : résultat dans une locale (gardé), pointeur `vp`, vitesse
    dans une locale, ordre des paramètres de l'appelée (deux ordres).
  - Non tentées : `state_hop` (770), `state_turn_and_jump` (714), `state_punch` (634),
    `state_cast_technique` (1 304), `state_jump_attack` (776).

## TObjGrass (8C04CA48-8C04FE44)

- Classe : Mothmant/Grass Assassin, base `TObjEnemy`, vtable 8C26D3F8. Champs : positions d'effets
  +0x390/+0x39C/+0x3A8 (copiées de 8C477CB4/CC0/CCC, remplies par le rappel de noeud), distance de
  saut +0x3B4, mode d'errance +0x3B8, attaque +0x3BA, images d'effet de mort +0x3BC, niveau de dessin
  +0x3C4, camouflage +0x3C8, fondu `ColorFade` +0x3CC, deux traces +0x3E8, 12 mots +0x3F0.
  Toile `TObjGrassWeb` (base `TObjBase`, 0xB0 octets) : durée +0x88, état +0x94, particules +0xA8,
  victime +0xAC.
- Prouvées (24) : destructeur, `load_assets`, `release_assets`, `run_task`, `render`, `search_target`,
  `update_paralysis`, `update_freeze`, `ai_idle`, `ai_move`, `is_target_in_attack_range`, `ai_attack`,
  `state_after_miss`, `on_miss`, `on_hit`, `state_flinch`, `on_death`, `state_death`,
  `TObjGrass_node_capture_callback` ; toile : constructeur, `run_task`, `hold_caught_player`,
  `update_lifetime`, `mark_for_delete`.
- Formes notables :
  - `run_task` : `case 9: break;` explicite (table de sauts de 10 entrées) ;
  - `is_target_in_attack_range` : tout le corps dans un seul `if (target && attack_data && …)`, le
    `return 0` partagé en fin (P8.65) ; sélection de l'attaque par l'inline `grass_select_attack` ;
    booléen `(target->variant & 1) != 0` (`subc`) ;
  - `state_death` : `new TObjCGrass((long)(entry_param4 + 12.0f), 0xF0, p)` dans un `switch` sur la
    zone (3, 4, 5) ;
  - `ai_attack` et `state_death` : `default:` en tête, qui retombe dans `case 0`.
- Impasses :
  - **8C04DDAC** `state_return` (sans `@addr`) : 11 octets (ordre des lectures `view_range`/`speed` et
    registres fr1/fr2 du test final). Essayés : forme directe (13), pointeur `vp` (13), locales `r`/`sp`
    (11), `sp` déclarée d'abord (11), `r *= r` (11). `permute.py` : 13 octets (forme directe), 8 octets
    (forme à locales, sans correspondance).
  - Non tentées : constructeur (636), `state_idle` (1 054), `state_chase` (478),
    `state_attack_arms` (754), `state_attack_jump` (1 674), `state_shoot_web` (746).

## permute.py

- 8C09A294 : 14 → 0 octet en 24 et 115 essais, mais avec `opt_common_subs off` (ne compte pas).
- 8C039A2C : 48 octets au mieux (3 001 essais) ; correspondance seulement avec pragmas.
- 8C038448 : 374 octets au mieux (3 000 essais).
- 8C04DDAC : 13 octets (3 000 essais), puis 8 octets depuis la forme à locales (3 002 essais).

## Points à vérifier

- `symbols/proofs.csv` et translation-units.csv : à reporter (46 fonctions, deux nouveaux fichiers).
- Noms posés par `@sym` (à confirmer) : `TObjEneMoja_search_target_zero_const` 8C2F9848,
  `moja_files` 8C2F96F0, `moja_files_ultimate` 8C2F9740, `moja_motion_table` 8C2F9750, `moja_spheres`
  8C2F9818, `moja_variant_params` 8C2F97E0, `TObjEneMoja_name` 8C2F9844 ; `grass_files` 8C2FE63C,
  `grass_strings` 8C2FE728, `grass_motion_table` 8C2FE64C, `grass_jump_fx_pos` 8C477CB4,
  `grass_web_fx_pos` 8C477CC0, `grass_death_fx_pos` 8C477CCC, `TObjGrass_bp_stats` 8C477CA0,
  `TObjGrass_bp_resist` 8C477CA8, `TObjGrass_bp_movement` 8C477CAC, `TObjGrassWeb_name` 8C2FE724,
  `TObjGrass_search_target_zero_const` 8C2FE718.
- Signatures déduites des appels : `entity_save_position_if_on_floor` (8C0443FC) reçoit un `Vec3f` par
  valeur sur la pile (signatures.csv : un seul argument) ; `entity_steer_toward_point` (8C044F30) :
  `(e, long turn, Vec3f p, float speed, float k)` ; `entity_start_move_to` (8C0451F0) rend un `float`.
- `TObjGrass::render` translate par +0x378 et `state_death` le décrémente : la preuve le nomme
  `entry_param3` (champ de `TObjEnemy`), le sens réel est un enfoncement. `scale_y` (+0x70) est un nom
  de preuve.
- `TObjEneMoja_update_edit_mode_stub` (8C03B360) est appelé comme méthode (`this` en r4) ; il est
  prouvé vide dans families_p9.cpp.

## Usage

- Environ 190 appels d'outils. Effort sur les reprises : ~25 appels (borné).

## Auto-contrôle (graine 2026)

- 20 fonctions tirées parmi les 46 `@addr` du lot (`random.seed(2026)`, `random.sample`) : 20/20 MATCH,
  et le nom de méthode du symbole correspond au nom de `functions.csv` (par exemple 8C04E160
  `TObjGrass_is_target_in_attack_range`, 8C04FBB0 `TObjGrassWeb_ctor`, 8C03B250
  `TObjEneMoja_init_rare_variant`).
