# Phase 79, lot 1 : unité TBoss1Dragon

Spec : `specs/078-units-96/`. Unité neuve, fichier `tests/mwshc/units/TBoss1Dragon.cpp`
(`@unit-partial`, `@compiler r3ide`, `-O4`). Patterns versés : P8.1140 à P8.1147 (docs/45).

## Bilan

- Unité `TBoss1Dragon` (8C065468-8C073530, 104 fonctions) : 18 prouvées avant la phase.
- **53 fonctions nouvelles recompilées à l'octet** (53/53 MATCH). L'unité passe à 71/104.
- 3 fonctions gardées en `near` (impasses de registres, voir plus bas).
- 30 fonctions non tentées : grands états (700 à 1 840 octets), `run_task`, constructeur,
  chargement des ressources, rendu, `draw_model`, `release_pilot`.
- `tools/run_proofs.sh` complet : 1 227 fichiers, 0 échec. `check_proofs_symbols.py -v` :
  0 contradiction. `symbols/proofs.csv` n'est pas modifié (intégration par l'agent principal).

Fonctions prouvées, par famille :

- Utilitaires : `object_tree_clone`, `apply_freeze_unless_remote_player`,
  `pad_mask_if_window_locked`, `boss1_crater_attack_power`, `dragon_part_*_battle_params`.
- `TBoss1DragonDamage` : `hit_target` (8C065644).
- Dragon courant et caméra : `boss1_dragon_get`, `boss1_dragon_get_camera_block`,
  `get_camera_block`, `boss1_dragon_get_camera_points`, `compute_camera_points`,
  `boss1_dragon_camera_may_follow`, `camera_may_follow`, `point_occludes_player`,
  `node_capture_callback`.
- Vie du boss : `create`, `release_assets`, `take_control`, destructeur, `update_leader`,
  `update_pilot`, `update_center_point`, `update_collision_spheres`, palier de combat (trois
  accesseurs), `check_half_hp`, `check_hp_step_flinch`.
- Cibles : `pick_sector_point`, `pick_target_ahead`.
- Réseau : `on_6x10`, `on_6x11`, `on_6x12`, `send_actions`, `advance_action_script`.
- Attaques : `foot_stomp_hit`, `dying_ground_hit`, `breath_hit_at`, `bullet_hit_at`,
  `attack_collider_hit`, `attack_collider_hit2`.
- Pilote : `init_pilot`, `boss1_dragon_update_rider`.
- Phases : `run_phase` (38 cas), `state_init`, `state_tail_sweep`, `state_roar`,
  `state_roar_in_flight`, `state_fade_remove`, `phase_debug_motion_cycle`,
  `phase_wait_players`, `render_edit_mode`.

Formes utiles (détail dans docs/45) :

- Ordre des fonctions : adresses croissantes. `send_actions` est dépliée chez les appelants
  placés après elle (`check_half_hp`, états), appelée par `jsr` chez ceux placés avant.
- Tables de `switch` des états : tous les cas vides énumérés (P7.25, P7.48), cas écrits dans
  l'ordre des blocs de l'image (P7.13).
- Récursion d'arbre : `NjObject *o = dst++;` (P8.1140).
- Pool de chaînes : `boss1_dragon_strings + 0x34B` ("draroar.adx").
- Paramètre `unsigned short` de `TObjEneDD_ST_set_target_id` : confirme P8.45.
- `>= 60` et non `> 59` (confirme P8.64) ; `if (y >= 30.0f)` (confirme P8.70).

## Impasses

- `TBoss1DragonDamage::hit_target_spheres` 8C0655B4 (7 octets) : indice en r5 et sphère en r6
  dans l'image, l'inverse chez mwshc. Essais : pointeur local dans ou hors de la boucle, indice
  déclaré avant, `t->spheres + i`, champ lu dans une locale, troisième paramètre réutilisé
  comme pointeur de sphère. `permute.py` : 3 000 essais, 7 octets.
- `TBoss1Dragon::init_hp_threshold` 8C067144 (13 octets) : `this` en r13 et palier en r14 dans
  l'image, l'inverse chez mwshc. Essais : palier `short` ou `long`, `d + d` ou `d * 2`,
  comparaison dans les deux sens, locales en tête. `permute.py` : 3 octets au mieux, avec une
  forme fausse sous `opt_propagation off` (ne compte pas).
- `pick_fireball_target` 8C06718C (61 octets) : drapeau « trouvé » à sp+0 et joueur à sp+4
  dans l'image, i/j en r11/r10. `best` n'est pas initialisé dans l'image (r8 lu avant
  écriture). Essais : ordre des locales, `j` hors de la boucle, pointeur `&a->pos` en locale.
  `permute.py` : 3 000 essais, 54 octets au mieux.
- Non tentées faute de temps : `draw_model` 8C067B90 (flottants), `release_pilot` 8C068318
  (`switch` imbriqués), et les 28 autres grandes fonctions.

## permute.py

Quatre appels (`--jobs 2 --max-minutes 3`) : 8C067144, 8C065468, 8C06718C, 8C0655B4. Aucune
correspondance. Pour 8C065468, la forme `dst++` a été trouvée à la main ensuite.

## Points à vérifier

- `dying_ground_hit` : `Vec3f *pts[10]` reproduit le cadre de 72 octets. La taille réelle du
  tableau dans le source est inconnue (P8.1146).
- Globales sans nom dans `symbols/globals.csv`, nommées par `@sym` : `boss1_dragon_strings`
  (8C308DA0, pool de chaînes de l'unité), `action_script_8C3087D0`, `action_script_8C308820`,
  `action_script_8C308858` (trois tables de script voisines de 8C308790).
- `TMaterialFade` (+0x704) : vptr à +0x14, destructeur 8C178424, slot +0x18 = fin du fondu.
  `AccelProfile` (+0x610, +0x634, 0x24 octets, destructeur 8C042C54). Noms de travail.
- `TBoss1DragonEffTail::enable_sweep` / `disable_sweep` sont appelées par `jsr` (8C07C504,
  8C07C4E8, prouvées dans `units/TBoss1DragonEffTail.cpp`).
- `BattleParamMovement` : six flottants puis des entiers à +0x18 (rayons des sphères).

## Usage

Environ 170 appels d'outils. Quatre recherches `permute.py` de 3 minutes.

## Auto-contrôle (graine 2026)

20 fonctions tirées au hasard (`random.seed(2026)`, `random.sample`) parmi les 53 prouvées,
relues contre la sortie de `tools/mw_compare.py` et contre `symbols/functions.csv` :
**20/20** MATCH, nom de la preuve identique au nom appliqué (Classe_méthode ou nom C).
Tirage : 8C065468, 8C0656BC, 8C0656C8, 8C065714, 8C066D48, 8C066E5C, 8C067134, 8C067610,
8C0676FC, 8C067990, 8C067A90, 8C067FFC, 8C068078, 8C068090, 8C0680F8, 8C068160, 8C0685CC,
8C06886C, 8C072B0C, 8C073398.
