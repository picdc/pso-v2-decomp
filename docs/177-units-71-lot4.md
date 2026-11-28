# Phase 74, lot 4 : TObjEneDf2Bringer, TObjEneBm5Wolf et TObjEneBalClawClaw

Une unité à finir et deux unités neuves (spec `specs/073-units-86/`, consigne
`docs/agents/common.txt`). Compilateur `r3ide`, `-O4`. Plage de patterns : P8.800 à P8.819 (cinq
pris).

## Bilan

| Unité | Avant | Après | Fichier | État |
|---|---|---|---|---|
| `TObjEneDf2Bringer` (8C0F491C-8C0F74F4) | 32/37 | 32/37 | `tests/mwshc/units/TObjEneDf2Bringer.cpp` | `@unit-partial` (une quasi-correspondance de plus) |
| `TObjEneBm5Wolf` (8C060B5C-8C065138) | 6/41 | 23/41 | `tests/mwshc/units/TObjEneBm5Wolf.cpp` (neuf, 17 fonctions) | `@unit-partial` |
| `TObjEneBalClawClaw` (8C124EC4-8C1290E4) | 7/57 | 37/57 | `tests/mwshc/units/TObjEneBalClawClaw.cpp` (neuf, 30 fonctions) | `@unit-partial` |

Total : 47 fonctions nouvelles prouvées. `tools/run_proofs.sh` : 1 200 fichiers, 0 échec, 0 erreur
(11 040 fonctions recompilées dans ce worktree). `check_proofs_symbols.py -v` : 0 contradiction.
`symbols/proofs.csv` n'est pas mis à jour (agent principal).

## TObjEneDf2Bringer (effort borné)

- `load_assets` 8C0F491C (570 octets) est écrit. Il reste 10 octets d'écart : la table neuve
  (`new MotionPointTable`) est en r13 et le compteur de boucle en r14, l'inverse de l'image (P8.804).
  Pile, boucle des points, pool et accès aux motions correspondent. Source gardée (`// near`).
- Les classes `MotionPointTable` et `StripUvTable` de l'unité gagnent leur constructeur
  (8C11926C, 8C0CD8EC), `fill` (8C11935C), `operator new` et les champs `points`/`count`. Les 25
  preuves existantes passent toujours.
- `render_edit_mode` 8C0F74F4 : un essai de plus (tableau membre) ne change rien. Le même idiome
  « base + 4 puis indice » sort pourtant du compilateur dans `load_assets` (complément de P8.722).
- `state_rush` (1068) et `state_tp_drain` (1060) ne sont pas écrits (budget). `state_approach`
  8C0F5D8C n'est pas repris.

## TObjEneBm5Wolf (17 fonctions)

Prouvées : `load_assets` 8C060B80, `release_assets` 8C060CCC, destructeur 8C0610F0, `run_task`
8C0611A8, `on_death` 8C0612D0, `update_center_point` 8C061318, `update_collision_spheres` 8C06137C,
`init` 8C0613A0, `turn_head_toward` 8C061424, `velocity_heading` 8C06162C, `run_phase` 8C061868,
`state_start` 8C0619D0, `state_idle` 8C061DCC, `state_wait` 8C061F18, `state_despawn` 8C064D50,
`head_node_callback` 8C064D70, `update_edit_mode` 8C065004.

Faits établis :

- Listes de la meute : `{head, tail}` en 8C4793C8 (tous) et 8C4793DC (meneurs). Ce sont des
  structures : `&l.head` et `&l.tail` partagent un littéral (P8.8). Nœud de liste : `{prev, next,
  short id}` (+0x3DC et +0x3E8 dans le loup).
- `load_assets` : ordre des écritures `listes, index du nœud, angle, décalage x/y/z` (essai des 120
  ordres, un seul correspond, P8.86).
- `run_phase` : 18 états, table de sauts. `state_despawn` doit être défini après `run_phase`, sinon il
  y est déplié (P4.35).
- `state_start` : recherche du meneur par une aide inline avec `return p` dans la boucle (P8.801).
- `velocity_heading` : branche « vitesse non nulle » d'abord (`!= 0.0f`), locales de pile `v` puis
  `fwd` (P8.30).
- `update_edit_mode` déplie `init` et `update_center_point` ; comparaison `was != e->is_pack_leader`.
- Rang du loup : `entry_param2 >= 1.0f` donne le meneur (modèle `entry[1]`, fiches `[1]`).

Restent 18 fonctions (états longs de 290 à 1492 octets, constructeur 702, rendus 444 et 468,
`pick_circle_destination` 286, `aim_pounce` 284) : non écrites, faute de budget.

## TObjEneBalClawClaw (30 fonctions)

L'unité couvre le corps (`TObjEneBalClawBody`, 0x420) et les griffes (`TObjEneBalClawClaw`, 0x444),
filles de `TObjEneBalClaw`.

Corps (11) : `dispatch_phase` 8C125400, `state_chase` 8C1258E8, `update_claw_visibility` 8C126848,
`state_appear` 8C1268B8, `state_idle` 8C126998, `ai_attack` 8C126E6C, `state_regrow_claws` 8C127398,
`claw_spawn_point` 8C12743C, `collect_claws` 8C1274E8, `request_idle_phase` 8C127970, `ai_idle`
8C1279A4.
Griffe (19) : `create` 8C127D2C, `spawn_for_body` 8C127DCC, `dispatch_phase` 8C128060, `state_chase`
8C128348, `state_dying` 8C1285F8, `state_appear` 8C128900, `state_idle` 8C1289D0, `state_follow_body`
8C128BFC, `launch_from_body` 8C128CF8, `is_free` 8C128D48, `set_target` 8C128D70, `release_target`
8C128DF4, `state_return_to_spawn` 8C128E10, `request_idle_phase` 8C128F0C, `absorb_into_body`
8C128F48, `release_from_body` 8C128F78, `state_fade_out` 8C128FA4, `state_fade_in` 8C129044,
`state_return_to_body` 8C1290E4.

Faits établis :

- Changement d'état : aide inline `if (!(flags & 1) && resume_state != s) { next_state =
  resume_state; state = s; }` (+0x3A4, +0x30A, +0x39C, +0x390). Sous-état +0x398 : `switch` dans
  l'ordre `0, 1 (suite de 0), -1`.
- Prédicat « enragé » (`flags & 0x1000000`) : en argument d'une autre aide inline, il faut une
  locale (P8.800). `is_free` en ternaire `? 0 : 1` (P8.802).
- `create` : constructeur inline à deux paramètres ; le constructeur de `TObjEneBalClaw` est déclaré
  avec un seul paramètre (P8.803). `spawn_for_body` appelle le constructeur hors ligne 8C127A20 à
  sept paramètres.
- Champs : `target_dist` en +0x3DC (base), `body_entity_id` +0x3E2, `return_frames` `short` +0x3E4,
  `target_id` `unsigned short` +0x354, `target` +0x334, `move_from` +0x158, `destination` +0x164,
  `velocity` +0x318, `center` +0x324, `variant_params` +0x36C (float [1] vitesse, long [2] pas de
  rotation), `enemy_type` +0x38C (38 = griffe), `wave_id` +0x2C. Corps : `claw_ids[4]` +0x3E0,
  `form` +0x3F0, `claw_count` `short` +0x3F4.
- `get_entity_by_id` et `get_enemy_by_id` prennent un `unsigned short` (sinon `extu.w` en double).
- `collect_claws` : boucle de `num_players` à `(long)(num_players + num_enemies)` (comparaison
  signée), second compteur `j` déclaré après `i`.
- Fondu `TMaterialFadeColorAlpha` (+0x3AC) : slots `show` +0x10, `hide` +0x14, `is_faded_out` +0x18,
  `is_faded_in` +0x1C.

Restent 20 fonctions : constructeur et destructeur du corps (434, 190), `run_task` (268, 404),
`select_phase` (754, 432), `state_flinch` (416, 270), `state_dying` du corps (402), `state_attack`
(1134, 464), `state_rush_attack` 762, `set_form` 526, rendus (364, 344), `state_launch_claws` 852,
`state_circle_target` 412, `state_return_to_spawn` du corps 320, constructeur 8C127A20 (190), `init`
8C127B00 (312). Non écrites, faute de budget.

## Impasses

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C0F491C | `TObjEneDf2Bringer_load_assets` | 10 octets | r13/r14 permutés (P8.804). Ordre de `t` et `i`, globale avant/après la boucle, `new` direct dans la globale, `long j` et `for (long i…)` ; `permute.py` 3 000 essais : 10 octets. |
| 8C0F74F4 | `TObjEneDf2Bringer_render_edit_mode` | 106 octets | Tableau membre en plus des formes de docs/176 ; `@compiler r3` et `mars` : même écart (P8.722). |

## permute.py

Un lancement (`--jobs 2 --max-minutes 3`) : 8C0F491C, 10 octets au départ et à la fin (3 000
essais, 164 s).

## Patterns versés dans docs/45

- P8.800 Aide inline en argument d'une autre aide inline : appel non déplié (prouvé, 8C126E6C).
- P8.801 Recherche dans une liste : `return` dans la boucle d'une aide inline (prouvé, 8C0619D0).
- P8.802 Drapeau rendu : `? 0 : 1` contre `!` (prouvé, 8C128D48).
- P8.803 Constructeur de base déclaré avec un seul paramètre (prouvé, 8C127D2C).
- P8.804 r13/r14 permutés entre `new` et un compteur (observé, 8C0F491C).
- P8.722 complété (même idiome produit dans 8C0F491C).

Lignes d'index ajoutées après P8.723. Aucun pattern contredit.

## Points à vérifier par l'agent principal

- `@confirms` posés sur les 47 adresses (noms de `symbols/functions.csv`).
- Noms de globales choisis dans les fichiers, différents de `symbols/globals.csv` : 8C4793B0
  `bm5wolf_node_offset` (csv : `TObjEneBm5Wolf_load_assets_data_8C4793B0`), 8C4793C8 `bm5wolf_list`
  et 8C4793DC `bm5wolf_leader_list` (csv : `…_head` ; ce sont des structures `{head, tail}`),
  8C308478 `bm5wolf_bml`, 8C3085BC `bm5wolf_strings`.
- Signature du constructeur de `TObjEneBalClaw` (P8.803) et de 8C127A20 (sept `long`).
- `TObjEneBalClawClaw_launch_from_body(e, Vec3f *pos, long angle, short hp)` ; `set_target(e, short)`.
- Fonctions appelées sans nom sûr : 8C1089AC `enemy_play_appear_effect`, 8C0447E4
  `entity_move_with_floor` (noms de `functions.csv`).
- Slots : `ai_idle` en +0x108 (index 64 depuis la première virtuelle), `load_record` en +0x168.

## Auto-contrôle (graine 2026)

20 fonctions tirées au hasard parmi les 47 preuves (`random.seed(2026)`, `random.sample`) :
`mw_compare.py` rejoué et nom de `symbols/functions.csv` comparé au symbole de `@addr`. Résultat :
20/20 (correspondance et nom cohérents).

## Usage

Environ 150 appels d'outils pour le lot, dont ~25 pour le Chaos Bringer.
