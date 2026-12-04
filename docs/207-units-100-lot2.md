# Phase 103, lot 2 : formes de la phase 102 sur les `near` du jeu (mwshc)

Spec : `specs/102-cw-2/`. Worktree `phase103-2`. Cible : les 37 `near` de 13 fichiers d'unités
(brief du lot 2). Compilateur des fichiers : `r3ide`, `-O4`. Aucun script Ghidra, aucun pragma
`opt_*`, aucune valeur de dump. `symbols/proofs.csv` non touché (consigne).

## 0. Résumé

- **8 `near` deviennent `@addr`** (2 132 octets de section) : 5 dans `TObjAction_8C043774`
  (impasse fneg/float P8.1121 levée), 2 dans `TWindowDD`, 1 dans `TObjEneDf2Bringer` (P8.722 levée).
- 1 `near` réduite et gardée : 8C24FC54 230 → 168 octets (taille désormais juste).
- 1 `near` aggravée : 8C0475C4 26 → 47 octets, effet de bord de l'aide commune `undo_def_status`
  qui lève 8C0460C8 et 8C0470C8 (voir §5).
- docs/45 : **P8.2100 à P8.2104** (4 prouvés, 1 observé), 5 lignes d'index après celle de P8.2062.
- Contrôles : `tools/run_proofs.sh` 1 364 fichiers, 0 échec (14 365 fonctions recompilées à
  l'octet) ; `check_proofs_symbols.py -v` : 0 contradiction.

## 1. Bilan par fichier

| Fichier | `near` avant → après | `@addr` avant → après | Levées |
|---|---|---|---|
| `TObjAction_8C043774.cpp` | 12 → 7 | 77 → 82 | 8C047558, 8C045D34, 8C045A00, 8C0460C8, 8C0470C8 |
| `TWindowDD.cpp` | 5 → 3 | 71 → 73 | 8C20ACA0, 8C20B644 |
| `TObjEneDf2Bringer.cpp` | 2 → 1 | 26 → 27 | 8C0F74F4 |
| 10 autres fichiers | 18 → 18 | inchangées | — |

`mw_compare.py` sur les fichiers modifiés : TObjAction 82/82, TWindowDD 73/73, TObjEneDf2Bringer
27/27, TPlayerBattleCtrl 53/53 ; les fichiers dont seuls les commentaires changent restent justes.

## 2. Tableau des `near`

Écart mesuré au début du lot (`near` changée en `@addr` dans une copie, `mw_compare.py`), puis
après le lot. « — » : pas d'essai nouveau (impasse documentée plusieurs fois, ou grosse `near`
de taille fausse).

| Adresse | Fonction | Avant | Après | Forme essayée |
|---|---|---:|---:|---|
| 8C047558 | `cure_paralysis` | 6 | **MATCH** | `float *pm` pour lire et remettre à zéro (P8.2100) |
| 8C045D34 | `update_freeze` | 13 | **MATCH** | idem sur `status[1]` |
| 8C045A00 | `update_paralysis` | 10 | **MATCH** | idem sur `status[0]` |
| 8C0460C8 | `update_defense_status` | 12 | **MATCH** | idem dans `undo_def_status`, produit `base * -*pm` |
| 8C0470C8 | `clear_status_effects` | 6 | **MATCH** | idem (même aide) |
| 8C20ACA0 | `word_select_build_frame_uvs` | 84 | **MATCH** | v0, u0, v1 calculées avant les rangements (P8.2101) |
| 8C20B644 | `word_select_layout_hslice` | 110 | **MATCH** | locale neuve `s = hw * p->sx` avant `c` (P8.2102) |
| 8C0F74F4 | `TObjEneDf2Bringer_render_edit_mode` | 106 | **MATCH** | pointeurs `ids` et `ms` sur le premier élément (P8.2103) |
| 8C24FC54 | `battle_send_score_6x7D` | 230 | 168 | `BattleRecord *r` (P8.2104), somme en locale ; reste p/alive r14/r13 |
| 8C0475C4 | `reset_all_status` | 26 | 47 | aide commune changée ; `pm` dans `undo_atk_status` : 110, 124 |
| 8C0473EC | `apply_defense_status` | 17 | 17 | `pm` lu et écrit (258), écrit seul (17), `(void)p` (17) |
| 8C047288 | `apply_attack_status` | 18 | 18 | — (même cause que 8C0473EC) |
| 8C043774 | `TObjAction` (ctor) | 14 | 14 | — (ordre du `__construct_array` engendré) |
| 8C048F80 | `receive_player_attack` | 28 | 28 | huit écritures de `atk.power` (commutations, casts, `(void)amount`) |
| 8C0477B8 | `take_physical_damage` | 155 | 155 | — (registres partout, taille juste) |
| 8C04A994 | `enemy_find_nearest_in_range` | 203 | 203 | appel direct de `entity_distance_to_entity` |
| 8C1E7C88 | `TObjWarpBoss_load_assets` | 58 | 58 | — (temporaire de `new`) |
| 8C1EAADC | `player_phase_attack1_local_update` | 114 | 114 | 14 formes (pointeurs, références, `volatile`, `==0`, `||`) |
| 8C1EC938 | `sub6x47_handler` | 33 | 33 | — (P8.1805) |
| 8C1ECC64 | `player_phase_technique_update` | 55 | 55 | locale `short m`, aide déroulée, `short *f` |
| 8C1ED4DC | `sub6x33_handler` | 32 | 32 | aide `slot_set` (six types), indice `long i`, `t.count - 1` |
| 8C1ED880 | `sub6x49_handler` | 26 | 26 | — (P8.1805) |
| 8C20B6C0 | `word_select_layout_func_quads` | 25 | 25 | 14 ordres (top, off, hh/step) |
| 8C20BA4C | `word_select_append_word` | 839 | 839 | — (1 108 octets contre 1 136) |
| 8C213130 | `open_list` | 78 | 78 | e avant cur (97), cur relu (140), arithmétique (78) |
| 8C065928 | `TBoss1Dragon_load_assets` | 169 | 169 | lecture seule (coloriage de deux zones) |
| 8C065F80 | `TBoss1Dragon` (ctor) | 24 | 24 | lecture seule |
| 8C06718C | `pick_fireball_target` | 10 | 10 | — (i/j r10/r11, épuisé en phase 102) |
| 8C0F491C | `TObjEneDf2Bringer_load_assets` | 10 | 10 | — (temporaire de `new`) |
| 8C24D2AC | `TObjHotEyeLine::update` | 21 | 21 | k ou mi en tête du bloc (CW18, P8.2061) : 21 ou 73 |
| 8C0B5BAC | `tech_collect_entity_hits` | 592 | 592 | — (flottants conservés) |
| 8C2630E4 | `sub6x91_handler` | 16 | 16 | lecture morte, copies, `!(<=)`, `(long)`, `break` |
| 8C0A163C | `request_when_player_near` | 272 | 272 | `p != 0`, carrés en place, somme, `Vec3f *a` (267) |
| 8C0FE010 | `TOMineTrap` (ctor) | 116 | 116 | — (P8.1805) |
| 8C07E398 | `mag_check_activation_triggers` | 18 | 18 | `== 0`, `(void)v` (1 233), `if` sans `return`, aide `mag_roll_and_activate` (24) |
| 8C0D46F4 | `TObjEneMe3Shinowa_load_assets` | 6 | 6 | lecture seule (P8.1745) |
| 8C149ED4 | `state_laser` | 947 | 947 | — (2 516 octets contre 2 484) |

Les écarts mesurés égalent ceux du brief, sauf les `9999` (mesurés ci-dessus).

## 3. Bilan forme par forme

| Forme | Essais | Gains | Remarque |
|---|---|---:|---|
| Pointeur `float *` sur un champ, lu **et** écrit par lui (P8.2028 voisin) | 8 fonctions | **5** | P8.2100 : la remise à zéro doit passer par le pointeur |
| Ordre des calculs / locale neuve (CW18 élargi) | ~40 variantes | **2** | P8.2101, P8.2102 : ce n'est pas l'ordre des déclarations seul, c'est l'ordre des calculs |
| Premier champ par pointeur (P8.780) | 3 | **1** | P8.2103 : il faut les deux pointeurs |
| Pointeur de sous-structure (P8.1202 voisin) | 2 | 0 (1 gain partiel) | P8.2104 : taille juste en 8C24FC54 |
| `(void)v;` (P8.2045) | 3 | 0 | sur 8C07E398 : bien pire (1 233) |
| `p == 0` / `!= 0` (P8.2024) | 4 | 0 | |
| De Morgan, retour unique en `||` (P8.2025) | 1 | 0 | 8C1EAADC : 113, taille fausse |
| Lecture morte d'un champ (P8.2021) | 1 | 0 | 8C2630E4 |
| CW18 compteur en tête de bloc (P8.2061) | 2 | 0 | 8C24D2AC |
| CW03 constante nommée, casts | 3 | 0 | |
| `volatile`, références | 3 | 0 | 8C1EAADC : le +12 reste replié |

## 4. Impasses

- **P8.1085** (8C1EAADC) : `mov r4,r0 ; add #12,r0 ; mov.l @r0,r0`. Aucune forme (pointeur,
  référence, `volatile`, méthode qui rend une adresse, cast d'octets) n'empêche mwshc de replier
  le +12 dans `@(12,r4)`.
- **Ordonnancement flottant** (8C048F80, 8C20B6C0, 8C0473EC/8C047288) : réécritures sans effet.
- **Temporaire de `new` et registres conservés** (8C0F491C, 8C1E7C88, 8C0D46F4, 8C1EC938, 8C1ED880,
  8C0FE010, 8C065F80, 8C213130) : non repris ou sans gain (P8.1805, P8.1745).
- **Tests gardés d'une aide déroulée** (8C04A994) : l'image teste encore `b` et `&v` ; mwshc les
  supprime quelle que soit la forme d'appel.
- **0 posé par `mov #0,r1 ; mov r1,r0`** (8C1ED4DC) : aides à paramètre, indice en variable : sans effet.
- Grosses `near` de taille fausse (8C20BA4C, 8C149ED4) : non reprises.

## 5. Points à vérifier

- **8C0475C4** passe de 26 à 47 octets. Cause : `undo_def_status` (aide inline commune) prend la
  forme P8.2100, qui lève 8C0460C8 et 8C0470C8. L'ancienne forme écrite à la main dans
  `reset_all_status` redonne 26, mais rendrait la même aide incohérente ; non gardée.
- **P8.1121** (impasse) et **P8.722** (observé) sont levés par P8.2100 et P8.2103 : leurs lignes
  n'ont pas été modifiées (consigne). À annoter à l'intégration.
- `symbols/proofs.csv` : 8 lignes à ajouter (8C047558, 8C045D34, 8C045A00, 8C0460C8, 8C0470C8,
  8C20ACA0, 8C20B644, 8C0F74F4).
- Les formes P8.2100 à P8.2103 sont des écritures ordinaires (pas d'écriture morte) ; aucun
  `(void)` ni lecture morte n'est gardé dans ce lot.
- P8.2100 est à essayer sur les autres impasses « fneg avant conversion » et sur les champs remis à
  zéro après lecture ailleurs dans le jeu.

## 6. permute.py

Non lancé : les formes manuelles ont levé ce qui a bougé ; les autres écarts ont déjà été balayés
(phases 94 à 102, 1 600 à 3 000 essais chacun).

## 7. Auto-contrôle (graine 2026)

20 lignes du brief tirées au hasard (`random.seed(2026)`, `random.sample` sur les 37 lignes),
remesurées après les modifications : 8C047558 (MATCH), 8C20B6C0 (25), 8C0A163C (272), 8C07E398
(18), 8C0473EC (17), 8C1EC938 (33), 8C24D2AC (21), 8C20B644 (MATCH), 8C24FC54 (168), 8C1ED880 (26),
8C1EAADC (114), 8C06718C (10), 8C20ACA0 (MATCH), 8C0F74F4 (MATCH), 8C1ECC64 (55), 8C065F80 (24),
8C2630E4 (16), 8C149ED4 (947), 8C043774 (14), 8C045D34 (MATCH). **20/20** conformes à la colonne
« Après ».
