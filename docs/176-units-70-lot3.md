# Phase 73, lot 3 : TObjTombstone, TBoss4Type2 (reprises) ; TOMine (unité neuve)

**Bilan** : **+52 fonctions** prouvées, aucune unité complétée. TObjTombstone 81/90 → 84/90,
TBoss4Type2 54/60 → 55/60, TOMine 18/69 → 66/69. Patterns P8.700 à P8.711 ; P8.644, P8.157, P8.171 et
P7.10 confirmés.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| TObjTombstone (reprise) | 81/90 | +3 | 84/90 | `tests/mwshc/units/TObjTombstone.cpp` |
| TBoss4Type2 (reprise) | 54/60 | +1 | 55/60 | `tests/mwshc/units/TBoss4Type2.cpp` |
| TOMine (neuve) | 18/69 | +48 | 66/69 | `tests/mwshc/units/TOMine.cpp` (nouveau, `@unit-partial`) |

Les deux reprises gardent `@unit-partial` : il leur reste des impasses (ci-dessous).

## TObjTombstone

Prouvées :

- `cmode_get_award_rank` 8C2536D8 : la ligne `cmode.rank_entries[rank_result]` prise dans un pointeur
  (`unsigned long *e = …; e[1]`), P8.700. La structure `CModeRankEntry`, devenue inutile, est retirée.
- `challenge_min_cleared_stage_count` 8C253328 : l'aide inline prend l'indice et recalcule
  `&cmode.records[i]` (le champ `active` est relu, P8.701) ; boucle sur `d->times[n]`.
- `cmode_share_local_record_6x7C` 8C253B88 : `CModeRecord *r = &cmode.records[local_slot];` déclaré
  avant le test de `char_file_part2`, dans un `if` imbriqué (P8.702).

Impasses (gardées en `near`) :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C251B5C | constructeur | 6 octets (r4/r5) | pointeur `BmlEntry *e`, `this->texlist`, `(void *)`, `(*m).entry`, `self->texlist`, `entry[0]`, `(e = …)->texlist`, `void **t = &texlist`, cast `(TObjColli *)this`, aides inline (`set_texlist(this, t)`, `model_texlist()`, `set_model(this, e)`) : toujours 6 octets ; `if (model) { }` au lieu du `return` : 244 octets |
| 8C251E78 | `drop_item` | `mov #-1,r0 ; add r0,r4` | `-1 + count`, `count - 1L`, cast `(long)`, locale `n = count - 1`, `angle -= …`, aides inline (P8.144 : constante `-1` en argument, référence `long &a`, `(n + k) * s / 2`) : toujours `add #-1` ; permute.py 3 000 essais : rien |
| 8C252058 | `build_text_lines` | 29 octets | non retentée |
| 8C252A1C | `cmode_grave_rates_set` | 113 octets | non retentée |
| 8C253C5C | `sub6x7C_handler` | 37 octets (r13/r14) | six ordres de déclaration de `c`, `id`, `r` (avec et sans copie `c = cmd`), `id` en tête et `c` après le test, `unsigned short uid`, `id = (c = cmd)->client_id`, sans pointeur `r`, `CModeRecordData *s`, `!r->active`, corps dans une aide inline (l'aide n'est pas dépliée : 148 octets) |
| 8C252DE4 | `cmode_apply_char_template` | non tentée | 528 octets (fichier de personnage sur la pile, constructeurs de palettes) |

## TBoss4Type2

Prouvée : `run_task` 8C1B15C8. Une seule temporaire `TBoss4Type2Func f` pour les deux pointeurs de
méthode (`host`, `update`) ; locales vecteurs déclarées dans l'ordre des adresses de pile (P8.30) ;
test de `dark_falz + 0x394` par une aide inline (`movt ; tst`, P8.704) ; défilement `float n = *v + c;
*v = n; if (1.0f <= n) *v -= 1.0f;` (P8.644). Champ `center` (+0x324) ajouté à la classe. Deux `@sym`
nouveaux : `type2_camera_pos_a` 8C3320A8 et `type2_camera_pos_b` 8C3320B4 (sous-tableaux de
`TBoss4Type2_attack_position_table`, l'image charge chaque adresse par son littéral).

Impasses :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C1B2600 | `update_move` | 4 octets (`fmul`/`add r1,r0`) | temporaires `c` et `w`, pointeur `float *w`, `0.5f * (…)`, `if (state_timer <= 7)` inversé ; permute.py 3 001 essais : 4 octets |
| 8C1B195C | `draw_model` | 197 octets | non retentée |
| 8C1B10DC, 8C1B2A98, 8C1B2FE4 | constructeur, `update_beam`, `update_tenchu_furu` | non tentées | 776, 978, 594 octets |

## TOMine (8C0FC6CC-8C0FF148)

L'unité couvre quatre classes :

- **TWindowLockOn** (TWindowBase, vtable 8C274590, 0x7C octets) : fenêtre de verrouillage de cible.
  Cible +0x68 (u16), délai +0x6C, pointeur de membre de rafraîchissement +0x70 (`__ptmf_test` /
  `__ptmf_scall`). Création par `new` (constructeur déplié, `this` sur la pile). Treize fonctions :
  `run_task`, `render`, `create`, `set_target`, `build_for_target`, `build_player`, `build_item`,
  `build_enemy`, `refresh_player`, `refresh_enemy_glyphs`, `target_is_displayable`, `update_target`.
  `update_target` déplie `drop_target()` (cible à 0xFFFF, délai borné à 15). Les identifiants passent aux
  appelés en `unsigned long` (P8.708) ; comparaison `(long)target_id != 0xFFFF` dans
  `refresh_enemy_glyphs` (P8.157) ; double `extu.b` du genre d'objet par un accesseur inline (P8.171).
- **TWindowPartRollingNumber** (TWindowPartSmallText, vtable 8C2745B0) : valeur roulante +0x24, cible
  +0x28, pas +0x2C. Constructeur, `update`, `rolling_number_set_target_fixed_rate` (pas 0.0211),
  `rolling_number_set_target`, `TWindowMeseta_counter_init`.
- **TOMine** (TObjAction, vtable 8C27475C, 100 slots, 0x390 octets) : constructeur, `render`,
  `run_task`, `update_triggered_static`, `_chain`, `_homing`, `activate`, `trigger`, `receive_attack`,
  `take_physical_damage`, `set_state`, `spawn_burst_particles`, `update_fade`, trois fonctions de son,
  `select_triggered_mode`, `find_hit_sphere`, `roll_hit_from_point`. Aides inline `arm()` (partagée par
  `activate` et `set_state`), `seek_target()` (deux phases de `run_task`), `get_state` / `put_state`
  (états des objets de carte 8C47F80C, comme `units/TOAttackableCol.cpp`). Le couple `blast` (effet,
  dégâts) en +0x364 est une `HitInfo` copiée sur la pile pour `receive_attack`.
- **TOMineTrap** (TOMine, vtable 8C2745C4, 0x398 octets) : `battle_place_trap`,
  `destroy_all_mine_traps`, `activate`, `trigger`, `find_trigger_entity`, `set_phase_explode`,
  `spawn_explosion_particles`, `take_physical_damage`, `send_trigger_6x80`, `sub6x80_handler`,
  `get_name`, `show_owner_message`. Propriétaire +0x390 et numéro +0x392 lus par accesseurs inline
  (double `extu.w`, P8.171).

Impasses :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C0FD6F8 | `TOMine::update_armed` | 13 octets (fr2/fr3/fr4 permutés) | pointeurs `float *s` sur `spawn_pos.y`, locales `v` et `t`, `*y += …`, test `spawn_pos.y + 25.0f <= *y` sans locale, `if ((top = …) <= *y)` |
| 8C0FE010 | constructeur de TOMineTrap | 116 octets (registres sauvés permutés) | locale `floor = current_floor` (143 → 116, gardée), `TObjPlayer *p` en tête, copie locale du paramètre source ; permute.py 2 958 essais : 110 octets |
| 8C0FE70C | `TOMineTrap::run_task` | non tentée | 1 004 octets |

Formes réglées en chemin (toutes prouvées) : `switch` à `default: return` pour la garde de `render`
(P8.705), `case 0: break;` et `case 15: break;` pour les tables des fonctions de son (P8.706),
`default:` en tête du `switch` du mode de déclenchement (P8.707), `long s = st->state` (P8.709),
`w2 = f(); w2 += lw;` (P8.710), `break` dans le dernier cas de `sub6x80_handler` (P8.711), condition
unique en `||` dans `battle_place_trap`, `if (…) drop_target(); return;` dans `update_target` (P7.10).
`is_in_view(400.0f, 20.0f)` : la double de Ghidra (0x43C8000041A00000) se lit fr5 = 20, fr4 = 400.

## Patterns versés dans docs/45

- **P8.700** ligne d'un tableau 2D dans un pointeur (base + i × taille, puis déplacement).
- **P8.701** aide inline à indice : adresse recalculée et champ relu.
- **P8.702** pointeur d'élément déclaré avant un test imbriqué : adresse calculée tôt.
- **P8.703** indice décalé dans une locale (`long k = i + 3; t[k]`).
- **P8.704** aides inline booléennes dans un `||` (`movt ; tst` à chaque terme) ; `long t = …; return t
  != 0;` garde son `rts`.
- **P8.705** garde à deux valeurs : `switch { case a: case b: break; default: return; }`.
- **P8.706** bornes de la table d'un `switch` (cas vides).
- **P8.707** `default` en tête du `switch` (ordre des blocs = ordre du source).
- **P8.708** paramètre `unsigned long` d'un appelé : `extu.w` du champ u16 à l'appel.
- **P8.709** `long s = champ short` : extension dans un autre registre.
- **P8.710** somme avec le retour d'un appel (`w = f(); w += lw;`).
- **P8.711** `return` après un `switch` dont chaque cas sort : `break` dans le dernier cas.
- Confirmés : P8.644 (8C1B15C8), P8.157 (8C0FCD80), P8.171 (8C0FCA98, 8C0FEED0, 8C0FEF14), P7.10
  (8C0FCE74).

## tools/permute.py

| Adresse | Résultat |
|---|---|
| 8C251E78 | 3 000 essais, meilleur 44 (métrique de l'outil) : forme sans gain réel (toujours `add #-1`) |
| 8C1B2600 | 3 001 essais : 4 octets, rien |
| 8C0FCDF8 | **MATCH** en 35 essais avec deux temporaires artificielles ; réduit à la main à `long t = e->enemy_type; return t != 0;` (forme ordinaire, P8.704) |
| 8C0FD3BC | 3 000 essais : 25 octets ; réglé ensuite à la main (`default:` en tête, P8.707) |
| 8C0FE010 | 2 958 essais : 110 octets, rien |

## Points à vérifier par l'agent principal

- Ordre des fonctions : ordre des adresses dans `TOMine.cpp` ; les aides inline sont dans les
  classes (méthodes) ou juste avant leur premier appelant (`player_is`, `is_mine_icon`). Dans
  `TBoss4Type2.cpp`, `run_task` est placée entre `on_death` et `draw_body`.
- Noms : méthodes C++ pour les fonctions `Classe_*` (`this` de la classe), fonctions C pour les
  autres noms de `functions.csv` (`TWindowLockOn_create`, `TWindowLockOn_target_is_displayable`,
  `rolling_number_*`, `TWindowMeseta_counter_init`, `battle_place_trap`, `destroy_all_mine_traps`,
  `sub6x80_handler`). `TWindowMeseta_counter_init` prend une `TWindowPartRollingNumber *` : le nom de
  classe de `functions.csv` semble faux (mêmes champs +0x20..+0x2C que la partie roulante).
- `@sym` nouveaux à vérifier contre `globals.csv` : `lockon_attribute_names` 8C31644C,
  `lockon_attribute_colors` 8C316460 (dans `TWindowLockOn_enemy_callback_table` 8C316434),
  `mine_strings` 8C316524, `type2_camera_pos_a` 8C3320A8, `type2_camera_pos_b` 8C3320B4.
- Champ +0x37C des joueurs lu comme `long floor_no` (`battle_place_trap`, `find_trigger_entity`) :
  `class-fields.csv` le nomme `color_b` (f32) pour TOMine ; c'est l'étage du joueur.
- `symbols/proofs.csv` n'est pas mis à jour (consigne).

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 52 (`random.seed(2026)`, `random.sample`) : 8C0FCBC0, 8C0FD794,
8C0FDEE4, 8C253328, 8C0FEE58, 8C0FCA98, 8C0FD078, 8C0FEC50, 8C0FEDA0, 8C0FE6BC, 8C0FDB08, 8C0FEBF0,
8C0FEED0, 8C0FDE04, 8C0FEC20, 8C0FDC68, 8C0FD0D4, 8C0FC710, 8C0FC9E8, 8C253B88. Pour chacune : `MATCH`
dans `mw_compare.py`, nom de l'`@addr` conforme au nom de `functions.csv` (`Classe_méthode` ou nom C),
corps relu contre la décompilation. Résultat : **20/20** conformes.

## Usage

Environ 200 appels d'outils pour 52 fonctions (≈ 4 appels par fonction ; les reprises en impasse ont
coûté le plus : ~60 appels pour 4 fonctions). TOMine s'écrit vite (48 fonctions en ~110 appels) : les
écarts restants y sont des `switch` et des booléens d'aides inline, réglés par P8.704 à P8.707.
