# Phase 87, lot 4 : TObjEnePanBARA, TBoss3VoloptP02, TPlayerBattleCtrl, TObjEneDubchik, TObjEneMe3Shinowa

Brief : fonctions jamais tentées, triées par taille, plus le levier `change_state` de
TObjEnePanBARA (P8.1268). Aucun script headless, aucune copie Ghidra. Aucun nom ni type tiré des
dumps. `symbols/proofs.csv` non mis à jour.

## 1. Bilan par unité

| Unité | Avant | Après | Fonctions (octets) | Fichier |
|---|---|---|---|---|
| `TObjEnePanBARA` (8C15E0C0-8C161936) | 39/56 | **54/56** | 15 (5 910) | `tests/mwshc/units/TObjEnePanBARA.cpp` (`@unit-partial`) |
| `TBoss3VoloptP02` (8C151FAC-8C155A30) | 37/42 | **39/42** | 2 (1 860) | `tests/mwshc/units/TBoss3VoloptP02.cpp` (`@unit-partial`) |
| `TPlayerBattleCtrl` (8C24CF9C-8C25016C) | 56/72 | **61/72** | 5 (1 454) | `tests/mwshc/units/TPlayerBattleCtrl.cpp` (`@unit-partial`) |
| `TObjEneDubchik` (8C0CDCF0-8C0D056C) | 20/28 | **23/28** | 3 (1 486) | `tests/mwshc/units/TObjEneDubchik.cpp` (`@unit-partial`) |
| `TObjEneMe3Shinowa` | 72/78 | 72/78 | 0 | non tentée (usage) |
| **Total** | | | **25 (10 710)** | |

Aucune unité complète. Tailles : `symbols/functions.csv`.

### TObjEnePanBARA (+15)

- **Levier `change_state` 8C15ED10 levé** (P8.1680) : `long p = prev_state; if (p != ai_state) {
  p = ai_state; prev_state = p; }`. La locale réaffectée dans le bloc force la lecture de +0x390
  en tête et garde 0x390 en r4. `update_split` 8C15F2BC passe avec.
- `update_flinch` 8C160214 (déjà prouvée) suit l'ancienne forme : avec la nouvelle, son
  `change_state(prev_state)` inverse les opérandes de `cmp/eq` (2 octets ; permute.py 3 001 essais
  sans gain). Elle passe par une aide inline distincte `pb_resume_state` (ancienne forme).
  Hypothèse : deux aides dans la source d'origine.
- 13 nouvelles : `run_task` 8C15E630 (placé avant `change_state`, qu'il appelle par `jsr`),
  `update_rejoin` 8C15FB74, `update_dock` 8C15FE94, `update_merge` 8C1600CC, `update_dying`
  8C160364 (statique locale gardée, P4.17), `update_chase` 8C16051C, `update_back_off` 8C160A50,
  `update_melee_attack` 8C160D58, `update_heal_wait` 8C160F9C, `update_rush` 8C161264,
  `update_rush_recover` 8C1615A4, `update_cast_resta` 8C1616F4, `update_turn_to_heading` 8C161898.
- Réglages : prédicats à drapeau `pb_rushing`, `pb_must_turn`, `pb_heal_side` / `pb_heal_ready` /
  `pb_should_heal` (P8.1683) sous `#pragma inline_depth(2)` puis `(4)` en fin de fichier ;
  `pb_in_state` (`movt`, P8.1266) ; étincelle `pb_emit_spark` en aide inline (sa locale passe sous
  celles des `change_state` dépliés, P8.1462) ; `pos.y += -0.15625f` (`fadd`) ; branches
  inversées (`if (--state_timer > 0)`, `if (!(njScalor(&d) > 0.01f))`, `if (!(rush_distance >=
  25.0f))`) ; `v.z` puis `v.y = 0` dans `update_back_off`.
- Champs nommés localement : `motion_frame` +0xF8, `stats` +0x184 (`height` +0x10), `move_speed`
  +0x3CC (ancien `f_03CC`, nom de class-fields.csv). Globales de preuve : `panbara_motion_table`
  8C3223C8 (absente de globals.csv), `panbara_melee_angle_offsets` 8C291968, statiques
  `window$554` / `init$555` (8C4EBCC0 / 8C4EBCC4, `panbara_dying_window(_guard)` du csv).
- Restent : `update_wait` 8C15F3D0 (1 510) et le constructeur 8C15E12C (880), non tentés (usage ;
  le constructeur garde `this` sur la pile à chaque accès).

### TBoss3VoloptP02 (+2)

- `state_regenerate` 8C153EEC : l'obstacle de la phase 82 (« chaîne du pool ») est levé par
  P8.1682 : la chaîne « HP » est à +16 de la base du pool (8C321A5C), après « TBoss3VoloptP02 ».
  `TBoss3VoloptP02_name` (8C321A04) devient une définition `= "TBoss3VoloptP02"` dans le fichier.
  `new TFontSmallTask(&center, 0xFF00FF00, 30, "HP", n)` (constructeur 8C0EE5A0). Aide
  `volopt_kill_particle` (trois usages). `MoveParams` gagne `iparam[6]` à +0x18.
- `state_pillar_attack` 8C152DB4 : du premier coup. Champs `pillar_rounds` +0x3B4 et `pillar_wave`
  +0x3B6 (shorts, noms de preuve). `new TObjVoloptPillar(&front_points[i], this)` (8C15ACE4).
- Les deux fonctions sont placées avant `push_players_away` (8C154D94) et les aides de cible, qu'elles
  appellent par `jsr`.
- Restent : `state_cage_attack` 8C15345C (1 348) et `state_pillar_spiral` 8C155308 (1 144), non
  tentés (usage ; cage : faisceau, cage, lasers, table de nœuds 0x410).

### TPlayerBattleCtrl (+5)

- `state_playing` 8C24DEAC, `state_hold_message` 8C24ECA8, `battle_record_result_in_char_file`
  8C24F3F8, `battle_start_round` 8C24F5C8, `battle_clear_stage_objects` 8C24F908.
- Les trois dernières et `state_hold_message` déplient `battle_hold_player_and_lock_windows`
  (définie plus haut, P8.420). `battle_clear_stage_objects` est placée avant
  `battle_send_final_score`, qu'elle appelle par `jsr`.
- Prototypes : `battle_send_score_6x7D` et `battle_is_over_by_survivors` reçoivent `this` en r4
  (image) : paramètre `TPlayerBattleCtrl *c` inutilisé ajouté aux définitions (corps inchangés,
  toujours MATCH / near). `mode_init` déclarée membre.
- Décréments bornés : P8.1681 (`long v = f; v - 1 > 0 ? v - 1 : 0` contre `long d = f - 1`).
  Rang du joueur : `long r = -1;` déclaré avant `long i;` (registres r13 / r12).
- Vues locales (aucun nom tiré des dumps) : `BattlePlayerFlags` (+0x34), `BattlePlayerStats`
  (bloc +0x6DC, champs `f_XX`), `CharFilePart2` (+0x11AC, +0x11B4), `BattleRulesTime` (+0x24),
  `BattlePadSystem`, `battle_hold_window_pos` / `_size` (8C347A38 / 8C347A40, dans la table
  8C347A18 du csv), `TWindowCtrl::timer_window` +0x4C.
- Restent : `mode_init` 8C24F77C et `battle_show_score_and_start` 8C24FDB0 (chaînes à +0x2E0 du
  pool du fichier, qui commence à 8C347A68 avec « MODE_INIT » et contient des chaînes SJIS : il
  faudrait écrire tout le pool, P8.1682), `TObjHotEyeLine_run_task` 8C24CFF4, `update` 8C24D2AC,
  `battle_compute_rankings` 8C24F1F8, `battle_rules_apply_quest_rules` 8C24E8E0, `state_announce`
  8C24DBC4, `state_result` 8C24DFE0 (non tentés).

### TObjEneDubchik (+3)

- `select_phase` 8C0CE94C : aide `dubchik_request_phase` (forme de `request_phase` de P02).
  Virtuel `v22_test(long)` à +0x58 : les noms `V(n)` du fichier sont décalés de deux rangs
  (`V(22)` est à +0x60). Branches dans l'ordre de l'image (`>= 80`, cible trouvée, cible
  présente). Incrément du compteur en instruction séparée, relu ensuite.
- `state_chase` 8C0CEB90 : branches `if (prev_phase)` et `if (target)` en tête.
- `state_flinch` 8C0CEDC4 : aides `dubchik_guard_on/off` ; `if (is_ultimate_difficulty() &&
  rand > 0.2f)` en tête ; `p.x = vel.x + p.x` ; `if (!entity_is_view_blocked(...))` en tête ;
  `state_timer--;` puis test.
- Champs (noms de preuve) : `spheres` +0xDC, `motion_state` +0xEC, `motion_frame` +0xF8, `hp`
  +0x330, `hp_before_flinch` +0x35A, `entry_param1` +0x370, `pre_attack_counter` +0x3AC,
  `chase_distance` +0x3C0, `flinch_timer` +0x3E8, `search_range` +0x3EC. Attention : l'export
  Ghidra place `search_range` et `entry_param1` à l'inverse de l'ordre de leurs littéraux ; le
  pool de l'image tranche (+0x3EC est lu avec `+ 50.0f`).
- Restent : `state_attack` 8C0CF6C4 (vues sur les virtuels de la cible), `ctor`, `load_assets`,
  `state_laser`, `state_death` (non tentés).

### TObjEneMe3Shinowa

Non tentée (usage). Les six fonctions restantes font 712 à 1 174 octets.

## 2. Impasses et formes essayées

- **8C15ED10** (levée). Formes sans effet avant P8.1680 : aide inline `(long *prev, long cur)`,
  `(cur, long *prev)`, `(p, c, long *dst)`, `(c, p, long *dst)`, aide à `this` en premier,
  aide qui fait aussi `ai_state = s`, pointeur `long *st = &prev_state; st[0] != st[1]`, `prev -
  cur`, `register` sur deux locales, `else prev_state = prev_state`, `goto`, `!(==)`, ternaire,
  `(p = prev_state) != ai_state`, champs `int`/`long` croisés. Forme proche : `long p =
  prev_state; if (p != ai_state) p = ai_state; prev_state = p;` (15 octets, écriture sans
  condition).
- **8C160214** `update_flinch` avec la nouvelle forme : `long s = prev_state;` avant l'appel,
  `(int)prev_state`, retour anticipé : 2 octets. Résolu par une aide distincte (hypothèse).
- **Pools de chaînes** (TPlayerBattleCtrl) : non tentés, voir P8.1682.

## 3. Patterns versés dans docs/45

P8.1680 à P8.1684 (lignes d'index après P8.1643, sections avant « ## 9. Limites connues ») :

- P8.1680 mémorisation de l'état précédent : locale réaffectée dans le bloc (lève P8.1268, prouvé).
- P8.1681 décrément borné à 0 : locale de la valeur contre locale du résultat (prouvé).
- P8.1682 chaîne à un décalage du pool : définir les chaînes qui la précèdent (prouvé).
- P8.1683 prédicat à drapeau `long r` et imbrication sous `inline_depth` (prouvé).
- P8.1684 statique locale : numéro `$NNN` décalé par un ajout plus haut (essai).

Confirmés sans nouvel identifiant : P8.420 (ordre des fonctions, cinq placements), P8.1462
(locale d'aide inline sous celles de l'appelant), P8.1266 (`movt`), P4.17 (statique locale),
P8.1281 (`inline_depth(2)`), P8.1627 (lecture avant écriture : `p.x = vel.x + p.x`).

## 4. permute.py

| Fonction | Essais | Résultat |
|---|---|---|
| 8C160214 `update_flinch` (forme P8.1680) | 3 001 (159 s) | 2 → 2 octets, sans correspondance |

## 5. Points à vérifier par l'agent principal

- `symbols/proofs.csv` : non mis à jour (25 fonctions nouvelles, quatre fichiers existants).
- `symbols/globals.csv` : `panbara_motion_table` 8C3223C8 absente ; `volopt_p02_regenerate_const`
  (8C321A38) et `volopt_p02_pillar_attack_const` (8C321A14) sont des `Vec3f` (csv : `f32`) ;
  `battle_hold_window_pos` / `_size` 8C347A38 / 8C347A40 sont dans
  `TPlayerBattleCtrl_state_announce_data_8C347A18` ; `TBoss3VoloptP02_name` est maintenant défini
  dans la preuve.
- Signatures déduites de l'image : `battle_send_score_6x7D(TPlayerBattleCtrl *)` et
  `battle_is_over_by_survivors(TPlayerBattleCtrl *)` (paramètre inutilisé en r4),
  `battle_compute_rankings(TPlayerBattleCtrl *)`, `battle_rules_apply_quest_rules(c, long)`,
  `battle_show_score_and_start(c, long secondes)`.
- Dubchik : décalage de deux rangs des macros `V(n)` du fichier (le premier virtuel `V(04)` est en
  réalité au rang 6) ; noms des slots à relire.
- `TObjEnePanBARA.cpp` : les `@sym` `window$554` / `init$555` sont à relire après tout ajout au-dessus
  de `update_dying` (P8.1684).
- `update_flinch` : aide distincte `pb_resume_state` (hypothèse de deux aides d'origine).

## 6. Usage

Environ 190 appels d'outils. `tools/run_proofs.sh` complet depuis le worktree et
`check_proofs_symbols.py -v` (0 contradiction) en fin de lot.

## 7. Auto-contrôle (graine 2026)

20 éléments tirés (`random.seed(2026)`) parmi les 25 fonctions nouvelles et 5 contrôles
(`update_flinch`, `init` de P02, `battle_send_final_score`, `state_idle` de Dubchik, relocations
9/9 de `update_dying`), relus par `tools/mw_compare.py` : **20/20 conformes**.
