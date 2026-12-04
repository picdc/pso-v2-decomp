# Phase 102, lot 1 : recettes CodeWarrior sur les `near` du jeu

Spec : `specs/101-cw-1/`. Worktree `phase102-1`. Mission : reprendre les 48 `near` du jeu de
11 fichiers d'unités, avec les recettes de l'autre décompilation PSO (docs/205, CW01 à CW22).
Compilateur des fichiers : `r3ide`, `-O4`. Aucun script Ghidra. Aucune valeur de dump. Aucun
pragma `opt_*`. `symbols/proofs.csv` non touché.

## 0. Résumé

- **24 fonctions passent en `@addr`** (2 738 octets de section) : 20 `near` du brief et 4
  quasi-correspondances de `TChallenge.cpp` hors brief (sans `@addr` jusqu'ici).
- 1 `near` réduite : 8C243FBC 18 → 9 octets. 28 `near` restent ; 13 portent une ligne
  « Phase 102, sans gain » avec les formes essayées.
- Aucune unité ne devient complète (chaque fichier garde au moins une `near`).
- docs/45 : **P8.2020 à P8.2031** (12 patterns), 12 lignes d'index après celle de P8.2001.
- Contrôles : `tools/run_proofs.sh` 1 364 fichiers, 0 échec ; `check_proofs_symbols.py -v` :
  0 contradiction.
- Écarts du brief : la plupart des « 9999 » sont mesurés ici (tableau du §2).

## 1. Bilan par fichier

| Fichier | Preuves avant → après | `near` avant → après | Octets levés |
|---|---|---|---:|
| TObjPlayer_8C01E5C0 | 318 → 335 | 31 → 14 | 1 674 |
| TChallenge | 36 → 42 | 3 → 1 | 928 |
| TObjEneBm3FlyNest | 115 → 116 | 3 → 2 | 136 |
| TObjEneBalClawClaw, TObjEneSlimeOne, TTecPlayerInfluence, TObjEneDarkGunner, TOMine, TItemMag, TObjEneMe3Shinowa, TBoss2DeRolLe | inchangées | 12 → 12 | 0 |

## 2. Tableau des `near`

Écart « avant » : mesuré au début de la phase avec la source du dépôt (`mw_compare.py`, octets
différents de la section). « M » : MATCH.

| Adresse | Fonction | Avant | Après | Recette ou forme |
|---|---|---:|---:|---|
| 8C02C148 | TObjPlayer_is_in_current_area | 2 | M | CW03, valeur nommée (P8.2020) |
| 8C0596F8 | TObjEneBm3FlyNest::target_has_room | 4 | M | lecture morte `child_count;` (P8.2021) |
| 8C028E74 | player_can_use_palette_recovery_item | 5 | M | échec en `||`, return 0 puis 1 (P8.2022) |
| 8C0272D8 | local_player_can_interact | 7 | M | idem (P8.2022) |
| 8C244134 | cmode_update_total_best_time | 6 | M | clé `lo16l(v >> 16)` (P8.2023) |
| 8C243AA4 | cmode_validate_saved_record | 12 | M | idem (P8.2023) |
| 8C0243EC | player_find_item_id_by_code | 10 | M | `it == 0` (P8.2024) |
| 8C02445C | player_find_item_id_by_type | 10 | M | idem (P8.2024) |
| 8C027138 | local_player_get_lock_on_target_id | 13 | M | `p->lock_on == 0` (P8.2024) |
| 8C02452C | player_swap_inventory_items | 33 | M | `if (a == -1 || b == -1) return;` (P8.2025) |
| 8C02C048 | player_battle_store_meseta_pickup | 53 | M | retour unique en `||` (P8.2025) |
| 8C0277BC | TObjPlayer_charge_photon_blast | 63 | M | idem (P8.2025) |
| 8C026144 | player_palette_set_entry | 20 | M | indice puis pointeur d'entrée (P8.2026) |
| 8C027C80 | char_palette_init_defaults | 59 | M | aide `pal_set` (P8.2026) |
| 8C028430 | inventory_copy_items | 25 | M | `long`, `return 1`, `long i` en tête, CW18 (P8.2027) |
| 8C029A48 | player_get_display_stats | 28 | M | `long`, `return 1` (P8.2027) |
| 8C026934 | player_is_outside_hold_area | 46 | M | `float *c` sur HoldState (P8.2028) |
| 8C025F7C | player_get_active_palette_set | 53 | M | aides inline + ternaire (P8.2029) |
| 8C0263A4 | player_lock_on_find_target_entry | 64 | M | champs `short`, `long i` avant `e`, CW18 (P8.2030) |
| 8C027F48 | char_file_capture_local_player_create_TPlyOnCreated | 84 | M | structure corrigée (P8.2031) |
| 8C243FBC | cmode_update_stage_best_time | 18 | 9 | clé signée ; reste r8/r10 du décodage déplié |
| 8C0D46F4 | TObjEneMe3Shinowa_load_assets | 6 | 6 | sans gain (§4) |
| 8C023F3C | player_rebuild_inventory | 5 | 5 | sans gain |
| 8C126A18 | TObjEneBalClawBody_set_form | 8 | 8 | sans gain |
| 8C025764 | s16_add_clamped | 15 | 15 | sans gain |
| 8C07E398 | mag_check_activation_triggers | 18 | 18 | sans gain |
| 8C02525C | player_recompute_stats_for_level | 20 | 20 | sans gain |
| 8C0F88D0 | TObjEneSlimeOne::init_enemy_params | 20 | 20 | sans gain |
| 8C057FDC | TObjEneBm3FlyNest (ctor) | 28 | 28 | sans gain |
| 8C024E5C | sub6x30_handler | 37 | 37 | sans gain |
| 8C0FB908 | TObjEneSlimeTailAttack (ctor) | 42 | 42 | sans gain |
| 8C0790B4 | TObjEneDarkGunner (ctor) | 45 | 45 | regardé, non repris |
| 8C0276C0 | player_clear_photon_chain_flags | 73 | 73 | regardé, non repris |
| 8C02A624 | sub6x2F_handler | 113 | 113 | sans gain |
| 8C0FE010 | TOMineTrap (ctor) | 116 | 116 | sans gain |
| 8C0258B0, 8C026984, 8C02BD40, 8C0230E4, 8C021164, 8C0219C4, 8C02BC00 | (TObjPlayer) | 167 à 244 | idem | non repris |
| 8C05A9F8, 8C124EC4, 8C0B5BAC, 8C1254F0, 8C149ED4, 8C02B2D8 | (divers) | 405 à 1 197 | idem | non repris |

Hors brief, même fichier (`TChallenge.cpp`, quasi-correspondances sans `@addr`) :

| Adresse | Fonction | Forme |
|---|---|---|
| 8C2438C4 | cmode_decode_obfuscated_value_raw | clé `lo16l(v >> 16)` |
| 8C244410 | cmode_get_minimum_time | idem |
| 8C243900 | cmode_decode_obfuscated_value | idem + `#pragma inline_depth(3)` avant elle |
| 8C24397C | cmode_decode_time | idem + `return 0` direct (au lieu de `r = 0; return r;`) |

## 3. Bilan recette par recette

| Recette | Essais | Gains | Remarque |
|---|---:|---:|---|
| CW18 (ordre des déclarations, décalage nommé) | ~15 | 2 | `long i` déclaré avant le pointeur (8C028430, 8C0263A4) ; décalages nommés : pire |
| CW01/CW21 (`T *self; T **home = &self;`) | 5 | 0 | souvent bien pire (76 à 546 octets) |
| CW03 (valeur nommée) | ~8 | 1 | 8C02C148 |
| CW19 (barrière de cast) | 3 | 0 | |
| CW17 (pointeur local vers un champ) | 3 | 0 (1 voisin) | P8.2028 est un pointeur de bloc, pas un lecture-modification-écriture |
| CW12, CW14, CW15, CW10, CW20 | 2 | 0 | peu de cas applicables (pas de prototype flottant/entier ni de cast d'adresse en cause) |
| CW22 (validité d'abord, échec en dernier) | ~10 | 0 tel quel | c'est la forme **inverse** qui correspond ici : échec en `||` d'abord (P8.2022, P8.2025) ; `== 0` au lieu de `!` (P8.2024) |
| Écriture morte `if (0) g = 1;` | 6 | 0 | jamais d'effet ici |
| Lecture morte `x;` (variante) | 10 | 1 | 8C0596F8 seulement (P8.2021) |

Formes nouvelles hors recettes, les plus rentables : retour unique en `||` (3), `== 0` (3),
`return 1` d'une fonction écrite `void` (2), aides inline du fichier (3), clé signée (6 fonctions).

## 4. Impasses (essais de la phase 102)

- 8C0D46F4 : copie du résultat de `new NodePointTable` avant le test (P8.1745). Lecture morte,
  `if (0)`, `T **home`, `operator new` à locale / `static` / cast, frame nommé (440), objet nommé (535).
- 8C023F3C : e/slot permutés dans `assign_item_ids` inline. Ordre slot/i (8), pointeur `q` (16 à
  21), lectures mortes, locale `ents` : 5.
- 8C126A18 : drapeaux en r1, masque en r0. Pointeur de champ (CW17), masque nommé, lecture morte,
  `volatile`, CW19, aides inline : 8.
- 8C025764 : somme en r0 au lieu de r1/r3. Locales, zéro nommé, pointeur, `(short)v` : 15.
- 8C07E398 : `kind` en r11 dans les branches 2 à 4. `kind` en tête, `kind = 0`, `if (0)`, appels
  directs (24) : 18.
- 8C02525C, 8C0F88D0, 8C057FDC, 8C024E5C, 8C0FB908, 8C02A624, 8C0FE010 : voir les commentaires
  « Phase 102, sans gain » des sources.
- 8C243FBC : valeur et résultat du décodage déplié partagent r8 dans l'image ; `v ^ key` (15),
  décodage écrit en place (9 ou 193).

## 5. permute.py

Non lancé : les formes manuelles ont suffi ou les écarts sont des permutations déjà balayées en
phase 94 (3 000 essais chacune).

## 6. Points à vérifier par l'agent principal

- `proofs.csv` : 24 lignes à générer (adresses du §2 et du tableau hors brief).
- **Types de retour** : 8C028430 `inventory_copy_items` et 8C029A48 `player_get_display_stats`
  deviennent `long` (rendent 1). Accord avec `symbols/signatures.csv` (int) et les déclarations
  de `areas_8C1630BC.cpp`, `TWindowHelpItem.cpp`, `unit_8C10BEB8.cpp` (void : à aligner ?).
- **8C027F48** : la sémantique change (sans joueur : capture différée et retour 0 ; avec joueur :
  copie et retour 1). Le nom reste juste ; relire le commentaire d'unité si besoin.
- **Champs** `palette_action_type` / `palette_action_id` (+0x6D4/+0x6D6) de `TObjPlayer` deviennent
  `short` (signés, 8C0263A4).
- **Lecture morte** `child_count;` dans 8C0596F8 : admise par analogie avec la règle des écritures
  mortes (commentée dans la source). À confirmer.
- P8.425 et P8.557 (clé) sont levés par P8.2023 : leurs lignes n'ont pas été modifiées (consigne
  de ne pas toucher aux lignes existantes) ; à annoter à l'intégration.
- `#pragma inline_depth(3)` ajouté avant 8C243900 dans `TChallenge.cpp` (pragma d'inlining admis).

## 7. Auto-contrôle (graine 2026)

20 éléments tirés au hasard (`random.seed(2026)`) parmi les 24 `@addr` nouvelles et les 28
`near` restantes, relus contre le code : MATCH présent pour les `@addr`, ligne `near` présente
sans `@addr` et écart égal au tableau pour les autres. **20/20 conformes** (8C026144, 8C243900,
8C0276C0, 8C07E398, 8C126A18, 8C027138, 8C0277BC, 8C243FBC, 8C124EC4, 8C02BC00, 8C023F3C,
8C02BD40, 8C057FDC, 8C026984, 8C021164, 8C02525C, 8C0263A4, 8C02C148, 8C02452C, 8C149ED4).
