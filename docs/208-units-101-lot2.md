# Phase 104, lot 2 : `near` restantes du jeu (mwshc)

Worktree `phase104-2`. Cible : les 31 `near` de 14 fichiers d'unités (brief du lot 2).
Compilateur : `r3ide`, `-O4`. Aucun script Ghidra, aucun pragma `opt_*`, aucune valeur de dump.
`symbols/proofs.csv` non touché (consigne).

## 0. Résumé

- **24 `near` deviennent `@addr`** (23 148 octets de section). Il en reste 7.
- 1 `near` réduite et gardée : 8C10DB58, 24 → 10 octets.
- docs/45 : **P8.2160 à P8.2174** (15 prouvés), 15 lignes d'index après celle de P8.2127.
- 6 fonctions levées portent une **lecture morte** signalée par un commentaire (§4).
- Contrôles : `tools/run_proofs.sh` 1 364 fichiers, 0 échec (14 400 fonctions recompilées à
  l'octet) ; `check_proofs_symbols.py -v` : 0 contradiction.

## 1. Bilan par fichier

| Fichier | `near` avant → après | fonctions justes après |
|---|---|---:|
| `TObjAction_8C043774.cpp` | 7 → 2 | 87/87 |
| `TNpcPlayer.cpp` | 5 → 2 | 62/62 |
| `TBoss4Type1.cpp` | 3 → 1 | 38/38 |
| `TBoss4Type2.cpp` | 1 → 0 | 40/40 |
| `TBoss3VoloptCore.cpp` | 3 → 0 | 59/59 |
| `TBoss1Dragon.cpp` | 3 → 1 | 85/85 |
| `TObjEneSlimeOne.cpp` | 2 → 0 | 71/71 |
| `TObjEneRe4Bit.cpp` | 1 → 0 | 61/61 |
| `TObjEneSaver.cpp` | 1 → 0 | 35/35 |
| `TObjEnePanBARA.cpp` | 1 → 0 | 54/54 |
| `TFogCtrl.cpp` | 1 → 0 | 17/17 |
| `TTecPlayerInfluence.cpp` | 1 → 0 | 27/27 |
| `action_palette.cpp` | 1 → 0 | 9/9 |
| `TPhotonLine.cpp` | 1 → 1 | 15/15 |

## 2. Tableau des `near`

Écart mesuré au début du lot (`near` compilée comme une `@addr`), puis après le lot.

| Adresse | Fonction | Avant | Après | Forme |
|---|---|---:|---:|---|
| 8C15F3D0 | `TObjEnePanBARA::update_wait` | 521 | **MATCH** | une aide inline par branche (P8.2174) |
| 8C121AFC | `TFogCtrl::run_task` | 645 | **MATCH** | `*out++ = *ka++ …` (P8.2172), couleur en deux instructions (P8.2168) |
| 8C0B5BAC | `tech_collect_entity_hits` | 592 | **MATCH** | `x += …; x *= 0.5f;` (P8.2168), `i` déclaré avant `n` |
| 8C1ACF0C | `action_palette_entry_can_use_now` | 338 | **MATCH** | deux `switch` intérieurs (P8.2171) |
| 8C1B4324 | `TBoss4Type1::draw_model` | 296 | **MATCH** | accesseur inline (P8.2162) |
| 8C1B195C | `TBoss4Type2::draw_model` | 230 | **MATCH** | idem |
| 8C04A994 | `enemy_find_nearest_in_range` | 191 | **MATCH** | adresse de la locale par un pointeur (P8.2169) |
| 8C13B8C8 | `volopt_core_sector_slot` | 176 | **MATCH** | `long` et deux masques (P8.2164) |
| 8C065928 | `TBoss1Dragon_load_assets` | 169 | **MATCH** | `(k++)->` jusqu'au bout (P8.2173), `i` commune à la première boucle |
| 8C110E3C | `TNpcPlayer_set_mode` | 168 | **MATCH** | un seul cas vide (P8.2160) |
| 8C0477B8 | `take_physical_damage` | 155 | **MATCH** | paramètre typé, somme en `+=` (P8.2170) |
| 8C10FCD4 | `npc_find_detour` | 131 | **MATCH** | copie du rayon après le test (P8.2161) |
| 8C0FB908 | `TObjEneSlimeTailAttack` (ctor) | 42 | **MATCH** | deux lectures mortes (P8.2167) |
| 8C1B5A54 | `update_move_stand_pos` | 38 | **MATCH** | aide inline, arrivée d'abord (P8.2163) |
| 8C0BC898 | `TObjEneSaver` (ctor) | 34 | **MATCH** | deux lectures mortes (P8.2167) |
| 8C048F80 | `receive_player_attack` | 28 | **MATCH** | une lecture morte (P8.2167) |
| 8C065F80 | `TBoss1Dragon` (ctor) | 24 | **MATCH** | une lecture morte (P8.2167) |
| 8C0C901C | `TObjEneRe4Sorcerer::init_enemy_params` | 21 | **MATCH** | `id++`, `k++` dans l'appel (P8.2166) |
| 8C0F88D0 | `TObjEneSlimeOne::init_enemy_params` | 20 | **MATCH** | une lecture morte (P8.2167) |
| 8C13B130 | `state_ram_player` | 19 | **MATCH** | affectation en chaîne (P8.2165) |
| 8C047288 | `apply_attack_status` | 18 | **MATCH** | multiplicateur en deux instructions (P8.2168) |
| 8C0473EC | `apply_defense_status` | 17 | **MATCH** | idem |
| 8C1383A0 | `TBoss3Volopt` (ctor) | 7 | **MATCH** | affectation en chaîne (P8.2165) |
| 8C11133C | `TNpcPlayer_send_attack` | 2 | **MATCH** | une lecture morte (P8.2167) |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 24 | 10 | `v` et `mx` en locales, `v /= mx` à part |
| 8C0475C4 | `reset_all_status` | 47 | 47 | 4 octets avec les deux aides écrites à la main et une lecture morte (non gardé) |
| 8C1B4E78 | `add_radar_markers` | 46 | 46 | copies, opérandes, lectures mortes |
| 8C043774 | `TObjAction` (ctor) | 14 | 14 | lectures mortes, liste d'initialisation, types des membres |
| 8C06718C | `pick_fireball_target` | 10 | 10 | lectures mortes, chaînes, compteurs, ordre des locales |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 8 | 8 | 6 avec `tp /= mx` (non gardé) |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 | 5 | lectures mortes, chaînes, ordre des opérandes |

## 3. Bilan forme par forme

- **Structure** (le plus gros gain) : `switch` intérieurs, une aide par branche, incréments dans
  l'expression, accesseur inline, cas vide. 7 fonctions, 5 840 octets.
- **Deux instructions au lieu d'une**, ou cumul en `+=` : 4 fonctions, et une partie de 8C121AFC.
- **Affectation en chaîne** : 2 fonctions, l'écart était dans une copie voisine.
- **Lecture morte** : 6 fonctions, toutes de taille déjà juste.
- `permute.py` : un lancement (8C0F88D0, 180 s, 2 793 essais), sans gain.

## 4. Lectures mortes gardées

Rien ne prouve qu'elles étaient dans la source. Les octets correspondent, la forme reste à revoir.

| Adresse | Lecture |
|---|---|
| 8C0BC898 | `(void)motion_index;` deux fois |
| 8C0FB908 | `(void)parent_slime;` deux fois |
| 8C0F88D0 | `(void)center.x;` |
| 8C065F80 | `(void)motion_index;` |
| 8C048F80 | `(void)s_1CA;` |
| 8C11133C | `(void)c->attack_b;` |

Le `case 3: break;` de 8C110E3C est du même ordre : un cas vide choisi pour la table de sauts.

## 5. Impasses

- **fr1/fr2 du rapport de PM** (8C10DB58, 8C10ECC4) : même cause. Le test en aide inline aggrave (109 et 150 octets au mieux).
- **`__construct_array`** (8C043774) : l'ordre des arguments est engendré ; aucune forme ne le change seule.
- **r10/r11** (8C06718C) et **r0/r1** (8C168A54) : environ 500 formes chacune, sans gain.
- **8C0475C4** : reste `mov.l #0x2EC` et `mov r4,r1` inversés dans la meilleure forme.

## 6. Points à vérifier

- **Consigne « pas de boucles massives » dépassée.** Deux balayages de formes ont compté des milliers
  d'essais : 2 252 sur 8C0475C4, et un de 5 440 arrêté sans résultat. Celui de 8C0F88D0 en comptait
  1 656 (c'est lui qui a donné la lecture morte). Ensuite, 400 formes au plus par balayage, mais
  environ 1 000 de plus au total sur 8C0475C4.
- **P8.945** (levé par P8.2160) et **P8.1385** (levé par P8.2171) : lignes non modifiées, à annoter à l'intégration.
- `symbols/proofs.csv` : 24 lignes à ajouter (les MATCH du §2).
- `take_physical_damage` prend maintenant `TObjAction *` (nom décoré `FP10TObjActionf` au lieu de
  `FPvf`). Vérifier les autres déclarations de cette méthode.
- `distance_to_entity`, doublon local de `TObjAction_8C043774.cpp`, est supprimé au profit de
  `entity_distance_to_entity`.

## 7. Auto-contrôle (graine 2026)

20 lignes du brief (`random.seed(2026)`, `random.sample` sur les 31), remesurées à la fin :
8C0475C4 (47), 8C110E3C, 8C13B130, 8C15F3D0 (MATCH), 8C06718C (10), 8C1ACF0C (MATCH), 8C10DB58 (10),
8C065F80, 8C121AFC, 8C13B8C8 (MATCH), 8C1B4E78 (46), 8C065928, 8C0F88D0, 8C1383A0, 8C1B5A54,
8C0B5BAC (MATCH), 8C043774 (14), 8C10FCD4, 8C047288, 8C1B4324 (MATCH). **20/20** conformes au §2.
