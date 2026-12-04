# Phase 103, lot 1 : `near` du jeu, formes de la phase 102

Worktree `phase103-1`. Mission : les 37 `near` du jeu de 13 fichiers d'unités (brief du lot 1),
avec les formes de la phase 102 ([206], P8.2020 à P8.2062), puis CW18/CW17/CW22/CW03, puis les
grosses `near`. Compilateur des fichiers : `r3ide`, `-O4`. Aucun script Ghidra. Aucune valeur de
dump. Aucun pragma `opt_*`. `symbols/proofs.csv` non touché.

## 0. Résumé

- **3 `near` passent en `@addr`** (628 octets de section), toutes dans `TObjPlayer_8C01E5C0.cpp` :
  8C025764, 8C0276C0, 8C0219C4.
- **4 `near` réduites** : 8C02A624 113 → 18, 8C0230E4 222 → 57, 8C02BC00 244 → 174,
  8C02BD40 198 → 156.
- 34 `near` restent ; 15 portent une ligne « Phase 103 » (formes essayées).
- docs/45 : **P8.2080 à P8.2086** (7 patterns, dont P8.2083, P8.2084 mesurés sans MATCH et
  P8.2086 observé), 7 lignes d'index après celle de P8.2062.
- Contrôles : `tools/run_proofs.sh` 1 364 fichiers, 0 échec (14 360 fonctions recompilées) ;
  `check_proofs_symbols.py -v` : 0 contradiction.

## 1. Bilan par fichier

| Fichier | Preuves avant → après | `near` avant → après | Octets levés |
|---|---|---|---:|
| TObjPlayer_8C01E5C0 | 335 → 338 | 14 → 11 | 628 |
| TObjEneBm5Wolf, TProtocol, TBoss4Type3, TObjTombstone, TObjEneSlimeOne, TFogCtrl, TChallenge, TObjEneDarkGunner, TBoss4Type2, TObjEneRe7Berura, TBoss3VoloptP02, TLobby | inchangées | 23 → 23 | 0 |

## 2. Tableau des `near`

Écart « avant » : recompilé au début du lot (`mw_compare.py`, la `near` relue comme une `@addr`,
octets différents de la section). Tous les écarts du brief étaient à jour. « M » : MATCH.
Taille : section mwshc contre distance à la fonction suivante de l'image.

| Adresse | Fonction | Taille | Avant | Après | Forme essayée |
|---|---|---|---:|---:|---|
| 8C025764 | s16_add_clamped | 36/36 | 15 | M | un seul `return`, `over = 0` déclaré (P8.2080) |
| 8C0276C0 | player_clear_photon_chain_flags | 196/196 | 73 | M | `ChainLink *l` (16, P8.2081) puis champ relu (P8.2082) |
| 8C0219C4 | player_draw_body_model | 396/396 | 233 | M | `ShrinkState *s` puis `FVec3 *v` (P8.2085) |
| 8C02A624 | sub6x2F_handler | 172/176 | 113 | 18 | `{ (void)p; return; }` (30, P8.2045) puis `sent_by_self` (P8.2083) |
| 8C0230E4 | TObjPlayer_pick_up_item | 548/548 | 222 | 57 | non trouvé d'abord, `return 0` final en fin (P8.2084) |
| 8C02BC00 | battle_score_add_kill | 316/320 | 244 | 174 | `{ (void)on; return; }` (P8.2045) |
| 8C02BD40 | battle_score_add_death | 268/272 | 198 | 156 | retour anticipé + `{ (void)on; return; }` |
| 8C023F3C | player_rebuild_inventory | 436 | 5 | 5 | ordre des paramètres de l'aide, `e++`, `e == 0` (§4) |
| 8C02DF90 | TProtocol::cmd_0E_handler | 264 | 6 | 6 | `operator==` (cinq formes) |
| 8C15231C | TBoss3VoloptP02_load_assets | 776 | 7 | 7 | non repris (3 002 permutations déjà) |
| 8C06219C, 8C0629F8 | visée `atan2f` (P8.885) | — | 8, 8 | = | `dx`/`dz` locaux, `TObjEneDD_ST *t`, `Vec3f *tp` |
| 8C062018, 8C063E68 | visée `atan2f` (P8.885) | — | 27, 27 | = | idem (même aide) |
| 8C243FBC | cmode_update_stage_best_time | 376 | 9 | 9 | `v` réutilisé dans `decode_time`, `v = lo16l(key ^ v)` |
| 8C02525C | player_recompute_stats_for_level | 776 | 20 | 20 | De Morgan + `continue`, `!= 0`, ordre des locales |
| 8C0F88D0 | TObjEneSlimeOne::init_enemy_params | 600 | 20 | 20 | regardé (`fldi0` avant la copie de `center`) |
| 8C016340 | TLobby_make_team_handle_input | 184 | 29 | 29 | types de `diff`, ordre, `mode != 1`, `(void)mode` |
| 8C024E5C | sub6x30_handler | 452/452 | 37 | 37 | `is_flag4` en retour, `p == 0`, `(void)p`, `f4` nommé |
| 8C0FB908 | TObjEneSlimeTailAttack (ctor) | 340/340 | 42 | 42 | regardé (registre du modèle, `fldi1`) |
| 8C1B84D8 | TBoss4Type3::draw | 364/364 | 43 | 43 | regardé (ordonnancement, 2 841 permutations déjà) |
| 8C0790B4 | TObjEneDarkGunner (ctor) | 768/768 | 45 | 45 | non repris |
| 8C1B7F50 | TBoss4Type3::run_task | 1016/1016 | 61 | 61 | regardé (réservoir intermédiaire plus long dans l'image) |
| 8C0258B0 | player_motion_root_step_velocity | 328/328 | 167 | 167 | aide d'interpolation (six formes) |
| 8C026984 | player_data_6x70_init | 384/384 | 193 | 193 | délai du `bra` vide (P8.2086), six formes |
| 8C252058 | TObjTombstone::build_text_lines | 688/692 | 217 | 217 | non repris |
| 8C021164 | TObjPlayer_reset | 1232/1236 | 230 | 230 | regardé (ordonnancement de la copie inline) |
| 8C251E78 | TObjTombstone::drop_item | 480/480 | 230 | 230 | `(-1 + count)` et cinq autres écritures |
| 8C02EDF8, 8C02EF5C | send_(update_)chara_data_v2 | 352/356, 356/360 | 259, ~260 | = | non repris |
| 8C1B195C | TBoss4Type2::draw_model | 392/388 | 274 | 274 | regardé (réservoir) |
| 8C030110 | TProtocol::cmd_02_handler | 580/584 | 335 | 335 | non repris |
| 8C060CF0 | TObjEneBm5Wolf (ctor) | 1024/1024 | 550 | 550 | non repris |
| 8C121AFC | TFogCtrl::run_task | 764/856 | 701 | 701 | non repris (taille fausse) |
| 8C0D1594 | TObjEneRe7Berura_load_assets | 936/940 | 740 | 740 | délai du `bra` vide (P8.2086), six formes |
| 8C1BA168 | TBoss4Type3::update_homing_attack | 924/912 | 848 | 848 | non repris (taille fausse) |
| 8C02B2D8 | battle_rules_apply_to_players | 1324/1344 | 1 193 | 1 193 | non repris (taille fausse) |

## 3. Bilan forme par forme

| Forme | Essais | Gains | Remarque |
|---|---:|---:|---|
| Retour anticipé unique en `||` (P8.2025) | 3 | 0 | déjà en place dans la plupart des `near` |
| `p == 0` au lieu de `!p` (P8.2024) | 6 | 1 | 8C0230E4 : `if (l == 0) { new } else { … return 0; }` (P8.2084) |
| Clé signée, `long` qui rend 1 | 1 | 0 | une seule `near` concernée (8C243FBC) |
| Affectation dans les deux branches (P8.2043) | 3 | 1 | 8C025764 : `over` dans les deux branches, un seul `return` (P8.2080) |
| `{ (void)v; return; }` (P8.2045) | 7 | 3 | 8C02A624, 8C02BC00, 8C02BD40 (réductions) ; 8C024E5C pire |
| Lecture morte d'un champ (P8.2021) | 1 | 0 | |
| Champ relu au lieu d'une locale (P8.2060) | 3 | 1 | 8C0276C0 (P8.2082) |
| Premier champ par indice, second par pointeur (P8.2026/P8.2040) | 2 | 1 | 8C0276C0 : pointeur d'entrée pour les deux champs (P8.2081) |
| Pointeur sur un bloc (P8.2028) | 5 | 1 | 8C0219C4 : deux niveaux de pointeurs (P8.2085) ; Wolf : pire |
| CW18 (ordre des déclarations) | ~20 | 0 | 8C02A624, 8C02BD40, 8C024E5C, 8C02525C, 8C016340, 8C023F3C |
| CW17 (pointeur local vers un champ) | 3 | 0 | 8C023F3C (`q`), Wolf |
| CW22 et sa forme inverse | 4 | 1 | 8C0230E4 : retour final après le bloc de succès (P8.2084) |
| CW03 (valeur nommée) | 3 | 0 | 8C251E78, 8C024E5C |
| Aide inline du fichier au lieu du test en ligne | 1 | 1 | 8C02A624 : `sent_by_self` (P8.2083) |
| `if (0) g = 0;`, instruction vide, `goto` | 3 | 0 | 8C0D1594 |
| permute.py (`--jobs 2`, 3 min) | 1 | 0 | 8C02A624 : 1 303 essais, 18 octets |

## 4. Impasses

- **Rotation de registres conservés ou de travail** (P8.1805) : 8C02A624 (p/ok/local), 8C02BC00 et
  8C02BD40 (paramètres p/k/n : r12/r14/r13 dans l'image, ordre des paramètres chez mwshc ;
  déclarations et méthode de `TObjPlayer` avec `this` sans effet), 8C024E5C (p et drapeau de
  `is_flag4`), 8C023F3C, 8C15231C, 8C02DF90, 8C02525C (troisième boucle), 8C016340 (mode r5,
  difficulté r1 étendue dans le délai du `jsr`).
- **`player_strings + 59` gardé en registre** chez mwshc (8C02BC00, 8C02BD40) : l'image le relit à
  chaque appel (4 octets de plus). Une chaîne littérale par appel expliquerait ce rechargement ; non
  reproductible avec la table de chaînes du fichier.
- **Délai du `bra` d'entrée de boucle vide** (P8.2086) : 8C026984, 8C0D1594.
- **`mov #-1,r0 ; add r0,r4`** pour `count - 1` (8C251E78) : six écritures de plus, toujours
  `add #-1`.
- **Valeur du `switch` dans r4** (8C0230E4) : locale, casts, chaîne de `if` sans succès.
- **Interpolation flottante** (8C0258B0) : `frame` en fr15 de bout en bout dans l'image, découpé
  (fr4 puis fr15) chez mwshc.
- **Visée `atan2f`** (P8.885) : aide `bm5wolf_look_at_target` réécrite trois fois, quatre `near`
  inchangées (27/8/8/27).

## 5. permute.py

Lancé une fois : 8C02A624 (forme à 18 octets), 3 minutes, `--jobs 2`, 1 303 essais : 18 octets.

## 6. Points à vérifier par l'agent principal

- `proofs.csv` : 3 lignes à générer (8C025764, 8C0276C0, 8C0219C4).
- **Écritures mortes** `(void)p;` (8C02A624) et `(void)on;` (8C02BC00, 8C02BD40) : signalées par un
  commentaire dans des `near` (pas dans une `@addr`).
- **8C0276C0** : la boucle relit `a->links[0]` à chaque tour (comme avant) ; l'image lit bien la même
  adresse (`@r4` constant). Le nom reste juste ; la sémantique (lien 0 et non `i`) est à relire.
- **8C025764** : `s16_add_clamped` garde sa sémantique (somme bornée à 0, excès rendu).
- docs/45 : liens d'index de P8.2080 à P8.2086 écrits à la main (ancres GitHub à vérifier).

## 7. Contrôles et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` (worktree) : 1 364 fichiers, 0 échec, 0 erreur ; 14 360 fonctions
  recompilées à l'octet ; 30 contre-épreuves en échec attendu.
- `check_proofs_symbols.py -v` : 14 290 fonctions prouvées, 0 contradiction.
- Tirage : 20 adresses parmi les 37 du brief (`random.seed(2026)`, `random.sample`), relues contre
  le code (étiquette et écart recompilé) : 8C016340 (29), 8C021164 (230), 8C0230E4 (57), 8C025764
  (`@addr`, MATCH), 8C0258B0 (167), 8C02BD40 (156), 8C02DF90 (6), 8C02EDF8 (259), 8C060CF0 (550),
  8C062018 (27), 8C0629F8 (8), 8C063E68 (27), 8C0790B4 (45), 8C0D1594 (740), 8C0F88D0 (20),
  8C0FB908 (42), 8C1B84D8 (43), 8C1BA168 (848), 8C243FBC (9), 8C252058 (217). **20/20 conformes**
  au tableau du §2.
