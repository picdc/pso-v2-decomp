# Phase 75, lot 2 : TObjEneSaver, TObjEnePanarms, TObjEnePanBARA

Sous-agent du lot 2 (worktree `../wt/p75-2`, branche `phase75-units-2`). Compilateur `r3ide`, `-O4`.
Aucune unité complétée : il manque un constructeur à Saver, deux fonctions à Panarms.

## 1. Bilan par unité

| Unité | Avant | Après | Nouvelles | Fichier |
|---|---|---|---|---|
| `TObjEneSaver` (8C0BC898-8C0BFBBC) | 25/39 | **38/39** | 13 | `tests/mwshc/units/TObjEneSaver.cpp` |
| `TObjEnePanarms` (8C11ADA0-8C11D8E8) | 38/47 | **45/47** | 7 | `tests/mwshc/units/TObjEnePanarms.cpp` |
| `TObjEnePanBARA` (8C15E0C0-8C161936) | 2/56 | **17/56** | 15 | `tests/mwshc/units/TObjEnePanBARA.cpp` (neuf, `@unit-partial`) |

Total : 35 fonctions nouvelles.

### TObjEneSaver

- Prouvées (13) : chargement 8C0BCD04, tâche 8C0BD024, rendu 8C0BD234, recherche de cible 8C0BD4CC,
  mise à jour 8C0BDA7C, poursuite 8C0BDF28, portée (slot 39) 8C0BE148, coups 8C0BE3D4, fente 8C0BE488,
  coup de taille 8C0BEA08, saut 8C0BED20, `was_missed` (slot 40) 8C0BF11C, après un manqué 8C0BF2CC.
- Clés : `turn_toward_clamped` sous `#pragma auto_inline off` (P4.35 : sinon dépliée dans la poursuite) ;
  `TObjEnemy` déclare les slots 12 (`is_in_view`), 20 (`can_search`), 39, 40 et 88 (`init`) ;
  `shell_hp -= f` (P8.841) ; `is_attacking()` inline (`(f & 0xE0) != 0`, `subc`) ; recherche de cible
  (P8.845) ; chargement : ordre des écritures de globales trouvé sur 120 permutations (ordre du pool),
  vecteurs `zero.z, zero.y, zero.x` puis `off.x, off.z, off.y` ; `TObjMotion_set_motion(void *, short)`.
- Reste : constructeur 8C0BC898 (708), voir §2.

### TObjEnePanarms

- Prouvées (7) : `draw_shadow` 8C11B638, `move_toward` 8C11B848, `place_between_halves` 8C11B9D8,
  `path_has_floor` 8C11BBB8, `floor_around_point` 8C11BC80, `update_dying` 8C11CAE4, `update_split`
  8C11D380.
- Clés : incrément avant le dernier appel (P8.842) ; pas de boucle hissé dans une locale
  (`long step = …`) ; statique locale `window` et sa garde (P8.844, noms `window$457` / `init$458` à
  relire si on ajoute du code en amont) ; `update_split` : prédicats inline `in_state(n)` (`movt`,
  P7.31), `is_flag10()` (`subc`), `is_waiting()` (forme `r = 0; if (…) r = 1;`), et comparaisons
  `0 == state_timer` / `0 > state_timer` (P8.840, permute.py).
- Champs ajoutés : `prev_pos` +0x48 ; forme locale `TObjEnePanBARA` : `entity_flags` +0x34, `pos` +0x3C,
  `state_timer` +0x3D0, méthodes `begin_rejoin` 8C15ECA4, `change_state_wait` 8C15ECC8.
- Restent : constructeur 8C11AEAC (816) et `update_choose_action` 8C11C3D4 (1112), non tentés (usage).

### TObjEnePanBARA

- Prouvées (15) : `draw_body` 8C15E9FC, `on_hit` 8C15EC14, `split_from_parent` 8C15EC64,
  `begin_rejoin` 8C15ECA4, `change_state_wait` 8C15ECC8, `change_state_merge` 8C15ECD4,
  `reset_to_merged` 8C15ECE0, `trigger_on_death` 8C15ED00 (appel terminal du slot 71 `on_death`),
  `link_parent` 8C15ED84, `enter_merged` 8C15F1A4, `update_merged` 8C15F1D8, `enter_rejoin` 8C15FB4C,
  `enter_dock` 8C15FE60, `enter_dead` 8C1604B0, `enter_chase` 8C1604D8.
- Déjà prouvées ailleurs, non recopiées : v69 8C15EC54 (entities.cpp), talon 8C1604D4 (families_p14.cpp).
- Disposition : état +0x394, précédent +0x390, table 8C3226A0 (17 états), collision +0x398, flottant
  +0x3CC, minuterie +0x3D0, parent +0x3B8, côté +0x3BC, effets de nœuds +0x3F8. Cohérente avec la forme
  locale de TObjEnePanarms.cpp.
- Restent (37) : 8C15ED10 `change_state` (presque, §2) et toutes les fonctions moyennes et grandes, non
  tentées. Indice pour la suite : `update_split` 8C15F2BC et `update_flinch` 8C160214 déplient
  `change_state` ; `update_flinch` l'appelle avec `prev_state` (retour à l'état précédent).

## 2. Impasses et formes essayées

- **8C0BC898** constructeur Saver (premier jet sans `@addr`, 34 octets d'écart) : `this` sur la pile
  (P3.5) ; copies de `pos` par deux pointeurs locaux (P8.15, gain de 171 octets) ; `shell_max_hp =
  shell_hp = …` ; index `long k = entry_param6` partagé. Restent l'ordre des arguments de
  `entity_alloc_collision_spheres` (`this` relu en tête dans l'image, en délai chez nous, cf. §9 de
  docs/45) et de `TObjEnemy_set_battle_params`. Essais : forme méthode des deux appels, locales pour les
  arguments, chaîne `step_frames = attack_index = 0`, conversions de l'index ; permute.py sans gain.
- **8C15ED10** `change_state` PanBARA (premier jet sans `@addr`) : l'image lit `prev_state` avant
  `ai_state` et garde 0x390 en r4. Essais : ordre inverse, locales, `if/else` vide, pointeur
  `long *pp = &prev_state` (13 octets) ; permute.py sans correspondance.

## 3. Patterns versés dans docs/45

P8.840 à P8.845 (plage réservée P8.840-P8.859), avec lignes d'index :

- P8.840 comparaison à constante écrite en premier (`0 == x`, `0 > x`) : membre relu.
- P8.841 champ `short` moins (ou plus) un flottant : affectation composée.
- P8.842 incrément écrit avant le dernier appel du corps : délai du `jsr`.
- P8.843 cas groupés qui sortent par `return` : bloc mort `bra fin` gardé.
- P8.844 statique locale : nom ELF `nom$N` pour `@sym`.
- P8.845 recherche à deux meilleurs : ordre des locaux flottants et `short` (observé).

Confirmés sans nouvel identifiant : P4.35 (`auto_inline off`), P8.15 (pointeurs locaux de copie,
gain partiel), P8.30 (premier local déclaré à l'adresse la plus haute : quatre fonctions), P8.406,
P7.31, P7.33 (`case 2: default:` en fin), P3.5.

## 4. permute.py

| Fonction | Essais | Résultat |
|---|---|---|
| 8C0BC898 | 2 975 (180 s) | 34 octets, sans gain |
| 8C11D380 | 39 | **MATCH** ; sous-ensemble minimal isolé à la main : `0 == x` et `0 > x` (P8.840) |
| 8C15ED10 | 3 001 (138 s) | 73 octets au mieux, sans correspondance |

## 5. Points à vérifier par l'agent principal

- Noms de méthodes (rôles de `functions.csv` gardés) : `state_attack_slash` pour
  `TObjEneSaver_update_8C0BEA08` (signalé « À RELIRE » par check_proofs_symbols, 0 contradiction),
  `can_search` (slot 20 de Saver, appelé avec 30), `is_flag10` (bit 0x10 de `entity_flags`).
- Champs Saver : `entity_id` +0x20, `model` +0x38, `prev_pos` +0x48, `scale` +0x6C, `hit_center` +0x78,
  `motion_table`/`motion_list` +0x110/+0x114, `move_origin` +0x158, `dest` +0x164, `action_frames`
  +0x180, `stats` +0x184, `dfp` +0x1B0, `attribute_flags` +0x2BC, `bp_attack` +0x33C, `variant` +0x350,
  `target_id` +0x354, `idle_wait_frames` +0x356, `variant_params` +0x36C, `entry_param1/2` +0x370/+0x374,
  `entry_param6` +0x384, `target_mask` +0x394, `step_frames` +0x39A, `missed_attacker` +0x3A8.
  Cible (joueur) : `atp_min/max` +0x1AA/+0x1AC, `action_flags` +0x310, `floor` +0x37C, `char_flags` +0x818.
- Globales : `saver_motion_table` 8C311450, `saver_bml` 8C311440, `delsaber_bp_stats` 8C47FEA0,
  `delsaber_bp_resist` 8C47FEA8, `TObjEneSaver_search_target_zero_const2` 8C311558 (seconde constante
  nulle), `saver_spheres` 8C31151C, `saver_variant_params` 8C311500, `TObjEneSaver_name` 8C311548,
  `panarms_motion_table` 8C31C3D8.
- `symbols/proofs.csv` non mis à jour.

## 6. Usage

Environ 215 appels d'outils ; trois lancements de permute.py.

## 7. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 35 nouvelles (`random.seed(2026)`), recompilées et comparées, nom de rôle
relu dans `functions.csv` : 20/20 `MATCH`, rôles concordants. `tools/run_proofs.sh` : 1 207 fichiers,
0 échec (11 243 fonctions identiques) ; `check_proofs_symbols.py -v` : 0 contradiction.
