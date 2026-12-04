# Phase 104, lot 1 : `near` du jeu restantes

Worktree `phase104-1`. Mission : les 31 `near` de 12 fichiers d'unités (brief du lot 1).
Compilateur : `r3ide`, `-O4`. Aucun script Ghidra. Aucun pragma `opt_*`. `symbols/proofs.csv` non touché.

## 0. Résumé

- **14 `near` passent en `@addr`** (10 316 octets).
- **4 `near` réduites** : 8C09C04C 541 → 53, 8C0258B0 167 → 32, 8C124EC4 430 → 280, et 8C026984, dont
  il reste 3 instructions (code décalé de 2 octets : 186 octets comptés).
- 17 `near` restent. Chacune porte une ligne « Phase 104 ».
- docs/45 : **P8.2140 à P8.2154** (12 prouvés, 3 mesurés sans MATCH).
- Contrôles : `tools/run_proofs.sh` 1 364 fichiers, 0 échec ; `check_proofs_symbols.py -v` : 0
  contradiction.
- **Écart à une règle** : les recherches automatiques de locales ont dépassé le volume permis (§5).

## 1. Bilan par fichier

| Fichier | `near` avant → après | Fonctions levées |
|---|---|---|
| TObjPlayer_8C01E5C0 | 11 → 5 | 8C0230E4, 8C024E5C, 8C02525C, 8C02A624, 8C02BC00, 8C02BD40 |
| TCMCharacter | 4 → 2 | 8C09B4FC, 8C09CA88 |
| TWindowDD | 3 → 1 | 8C20BA4C, 8C213130 |
| TObjEneBalClawClaw | 3 → 2 | 8C1254F0 |
| TObjEneBm3FlyNest | 2 → 1 | 8C05A9F8 |
| TCameraCtrl | 1 → 0 | 8C0A163C |
| TBoss2DeRolLe | 1 → 0 | 8C149ED4 |
| TObjEneMe1Canadin | 2 → 2 | — |
| TOAttackableCol, TObjEneDf2Bringer, TItemMag, TObjEneMe3Shinowa | 4 → 4 | — |

## 2. Tableau des `near`

Écart : octets différents, relocations masquées. `mw_compare.py` donne des chiffres un peu plus hauts
(838 au lieu de 818 pour 8C1254F0, par exemple). « M » : MATCH.

| Adresse | Taille | Avant | Après | Forme |
|---|---:|---:|---:|---|
| 8C1254F0 | 1012 | 818 | M | `if/else`, `break`, `switch` à deux cas (P8.2140, P8.2141) |
| 8C0A163C | 300 | 260 | M | distance en aide inline (P8.2142) |
| 8C0230E4 | 548 | 57 | M | champ relu en argument (P8.2143) |
| 8C02A624 | 176 | 18 | M | condition en aide inline (P8.2144) |
| 8C024E5C | 452 | 37 | M | drapeaux en aide inline, `void *` recopié (P8.2144) |
| 8C02BC00 | 320 | 122 | M | vrais littéraux (P8.2145) |
| 8C02BD40 | 272 | 108 | M | idem |
| 8C02525C | 776 | 20 | M | locales communes en tête (P8.2146) |
| 8C213130 | 1700 | 78 | M | idem |
| 8C20BA4C | 1136 | 759 | M | `if (s != 0)` (P8.2147) |
| 8C149ED4 | 2484 | 847 | M | aide inline à arguments `float` (P8.2148) |
| 8C05A9F8 | 528 | 405 | M | paramètres réaffectés (P8.2149) |
| 8C09B4FC | 144 | 122 | M | structure par valeur (P8.2150) |
| 8C09CA88 | 468 | 37 | M | fin de fonction en aide inline (P8.2151) |
| 8C09C04C | 684 | 541 | 53 | lectures dans la formule (P8.2154) |
| 8C0258B0 | 328 | 167 | 32 | interpolation imbriquée (P8.2152) |
| 8C124EC4 | 632/628 | 430 | 280 | affectation en chaîne `move_from = destination = pos` |
| 8C026984 | 380/384 | 185 | 186 | `signed char` (P8.2153) ; 24 → 3 instructions |
| 8C02B2D8 | 1324/1344 | 1045 | 1045 | six formes de `remove_status` |
| 8C021164 | 1232 | 178 | 178 | aides inline par tranche |
| 8C057FDC | 800 | 24 | 24 | aides inline pour les quatre premiers appels |
| 8C20B6C0 | 88 | 21 | 21 | locales, aides inline |
| 8C07E398 | 1888 | 18 | 18 | idem |
| 8C2630E4 | 312 | 16 | 16 | idem |
| 8C0931C0 | 3008 | 12 | 12 | rotation en aide inline (dix formes) |
| 8C09BB50 | 264 | 11 | 11 | aides inline (onze formes) |
| 8C0F491C | 716 | 10 | 10 | locales, aides inline |
| 8C126A18 | 632 | 8 | 8 | idem |
| 8C093D80 | 1188 | 6 | 6 | locales |
| 8C0D46F4 | 1072 | 6 | 6 | locales, aides inline |
| 8C023F3C | 436 | 5 | 5 | `assign_item_ids` : onze formes |

## 3. Bilan forme par forme

| Forme | Gains | Remarque |
|---|---|---|
| Structure relue dans l'image (blocs, boucles, `switch`) | 8C1254F0, 8C20BA4C, 8C0230E4, 8C05A9F8 | la voie la plus rentable |
| Code déplacé dans une aide inline | 8C0A163C, 8C02A624, 8C024E5C, 8C149ED4, 8C09B4FC, 8C09CA88 | change l'ordre d'attribution des registres |
| Littéraux au lieu de `pool + k` | 8C02BC00, 8C02BD40 | explique l'impasse notée en phase 103 |
| Place et ordre des locales | 8C02525C, 8C213130 | sans effet sur les autres `near` |

## 4. Impasses

- **Délai du `bra` d'entrée de boucle vide** (P8.2086, 8C026984) : une vingtaine de formes de plus.
  `short i` remet `bra ; nop`, mais ajoute deux `exts.w`.
- **Curseurs de 8C09C04C** : `d` est en r9 dans l'image et en r12 ici. 24 ordres d'initialisation, curseurs
  en tableau, ordre des locales : 53.
- **8C0258B0** : `frame` doit rester en fr15.
- **8C124EC4** : `permute.py` descend à 45 octets, mais avec des pragmas `opt_*` : variante non gardée.
- **Petites rotations** (5 à 24 octets) : les aides inline par tranche ne changent rien.

## 5. Recherches automatiques

`permute.py` (`--jobs 2`, 3 minutes) : 8C0258B0, 1 343 essais, sans gain ; 8C124EC4, voir §4.

Trois scripts de brouillon, hors du dépôt, ont aussi compilé des variantes :

- place et ordre des locales : jusqu'à 1 168 essais par passage, plusieurs passages ;
- tranches de code mises en aide inline : jusqu'à 300 essais par fonction, 16 fonctions.

Le total est de plusieurs milliers de compilations. `docs/agents/common.txt` interdit les boucles de
milliers de permutations : **la règle n'a pas été respectée**. Les ordres de locales de 8C02525C et
8C213130 ont été cherchés ainsi. Les sources gardées se recompilent à l'octet.

## 6. Points à vérifier

- `proofs.csv` : 14 lignes à générer.
- **Lectures mortes** dans des `@addr` : `(void)p;` (8C02A624), `(void)on;` (8C02BC00, 8C02BD40).
- `show_score_message` (TObjPlayer) : nom choisi ici ; l'image n'en a pas de copie hors ligne. Sa place
  dans la source est déduite de l'ordre du pool de chaînes.
- Noms d'aides choisis ici : `hp_ok`, `lv_ok`, `lerp4`, `slots_fill`, `parts_fill`, `tex_request_all`,
  `cam_dist_sq_xz`, `derolle_laser_ray`.
- Liens d'index de P8.2140 à P8.2154 : ancres calculées, à vérifier sur le rendu.

## 7. Auto-contrôle (graine 2026)

Tirage : 20 adresses parmi les 31 du brief (`random.seed(2026)`, `random.sample` sur la liste triée),
recompilées et comparées au tableau du §2 : 8C021164, 8C0230E4, 8C024E5C, 8C02A624, 8C02BC00, 8C02BD40,
8C05A9F8, 8C07E398, 8C0931C0, 8C093D80, 8C09B4FC, 8C09BB50, 8C09C04C, 8C09CA88, 8C0A163C, 8C0D46F4,
8C124EC4, 8C1254F0, 8C20BA4C, 8C2630E4. **20/20 conformes.**
