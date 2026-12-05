# 215 : unités 108, lot 3 (phase 111, mwshc)

Le lot reprend les 18 dernières fonctions du jeu encore proches (`near`) compilées par mwshc.

| État | Fonctions |
|---|---:|
| Passées à `@addr` | 4 (dont 1 à la reprise) |
| Proches, écart réduit | 1 |
| Proches, écart inchangé | 13 |

Deux unités passent de partielles à complètes : `TItemWpnHand` et `TWindowSubShortCutList` (`@unit`).
Aucune preuve existante n'est perdue. La section 6 décrit la reprise demandée par le coordinateur.

## 1. Fonctions prouvées

L'écart est mesuré par `tools/mw_compare.py`, en octets. Il est de 0 après pour les quatre fonctions.

« Essais » compte les variantes compilées dans la phase. Les nouvelles formes sont dans [45](45-codegen-patterns.md).

| Adresse | Fichier | Avant | Essais | Forme | Pattern |
|---|---|---:|---:|---|---|
| 8C03D954 | `loaders.cpp` | 14 | 13 | `e` déclaré en dernier dans le bloc, après `i` | P8.2400 |
| 8C17A2FC | `TItemWpnHand.cpp` | 167 | 6 | résultat de `FUN_8c1ab064` passé dans l'indice, sans locale | P8.2401 |
| 8C0931C0 | `TObjEneMe1Canadin.cpp` | 10 | 17 | rotation dans deux locales `nx`, `nz`, champs relus | P8.2402 |
| 8C21CE58 | `TWindowSubShortCutList.cpp` | 4 | 19 + 19 | `operator new` de la classe, résultat dans une locale | P8.2403 |

- **8C03D954** : `TBinModel_load_bml`. Contre-essais : `e` juste avant `i`, 14 octets ; `i` en tête du bloc, taille
  fausse (1 520 octets contre 1 508).
- **8C17A2FC** : le brief notait 143 octets ; la source de départ en donne 167. La forme où les deux termes de l'indice sont inversés donne aussi 0. Celle qui est gardée suit l'ordre
  des appels de l'image.
- **8C0931C0** : la variante qui garde les locales `x` et `z` pour la première formule, puis relit les champs pour la
  seconde, donne aussi 0. Le brief indiquait 12 octets (mesure de la phase 90) : la source de départ en donnait 10.
- **8C21CE58** (reprise) : avec la nouvelle forme, la structure à un champ du constructeur (P8.2340, phase 107) est
  retirée. Le même opérateur sans locale laisse 4 octets.

## 2. Fonctions proches

« Essais » compte les variantes compilées dans la phase, mesures de la source de départ non comprises.
`permute.py` a tourné 10 minutes avec `--jobs 2` et la graine 2026 sur huit fonctions.

| Adresse | Fichier | Avant | Après | Essais | `permute.py` | Formes essayées |
|---|---|---:|---:|---:|---|---|
| 8C05F2A0 | `TObjEneRe2Flower_EffSmoke.cpp` | 102 | 102 | 15 | | `continue`, copie de la bouffée, `n = --puff_count`, place de `p`, `*p = …` |
| 8C087E68 | `TWindowSubStatus_8C087974.cpp` | 8 | 8 | 28 | 8 (11 226 essais) | étapes du calcul, aide qui rend 60 (P9.946), `inline_depth` |
| 8C0BFBC8 | `TObjEneNanoDrago.cpp` | 38 | 38 | 22 | 38 (9 187) | accesseurs, aide `set_model`, lectures mortes, ordre de `motion_table` |
| 8C0D46F4 | `TObjEneMe3Shinowa.cpp` | 6 | 6 | 0 | | non reprise (P8.1745) |
| 8C0DF510 | `TWindowFukidasi.cpp` | 19 | 19 | 10 | | produit coupé avant la lecture de `depth`, pointeur sur `depth` |
| 8C0E0E2C | `TWindowFukidasi.cpp` | 87 | 87 | 12 | | `t.x += r * c`, `t.x + r * c`, cosinus ou produit en locale |
| 8C105264 | `TRelFileHolder.cpp` | 19 | 19 | 17 | 6, `unsigned short size` (écarté) | ordres, structures, `register`, fabriques, sortie anticipée |
| 8C1188F0 | `str_LoadPvmFileTls_s_load_er.cpp` | 12 | 12 | 14 | 12 (11 922) | cinq `pvm_read16`, `n` tiré de `h.count`, lecture morte |
| 8C118EF0 | `TAttackTrace_Polygon.cpp` | 8 | 8 | 28 | | 23 ordres de déclaration, pas en tête ; 51 compilations |
| 8C119140 | `TAttackTrace_Polygon.cpp` | 8 | 8 | 8 | 8 (11 545) | place du pas, indice ou pointeur unique |
| 8C120550 | `TObjNpcBase.cpp` | 12 | **10** | 9 | 10 (10 621) | `use_second_vm` écrit avant `entity_flags` (gardé), lectures mortes |
| 8C19B5C8 | `TAdVMSelect.cpp` | 78 | 78 | 25 | | place de `t` et `cur`, aide `drive_dist` |
| 8C2159D0 | `TWindowDD_WS_ScrollBar.cpp` | 20 | 20 | 20 | | `x1` en locale, place de `x0`, `x0 -= w`, ordre des produits |
| 8C21CE58 | `TWindowSubShortCutList.cpp` | 4 | 4 | 19 | 4 (9 512) | locale du résultat, `PageSelector` en locale ; prouvée à la reprise |
| 8C21F124 | `TObjPlayerEnding.cpp` | 6 | 6 | 16 | 6 (12 342) | copie de `pos` et `rot_y` par locales ou par champs |

Total de la phase : 304 compilations de variantes. Les trois fonctions prouvées en comptent 38, dont 2 contre-essais
de la relecture. Aucune fonction ne dépasse le plafond de 100.

## 3. Impasses et pistes

- **Registres préservés échangés** (8C105264, 8C118EF0, 8C119140) : P8.2400 et P8.2422 ne suffisent pas. Sur ces
  trois fonctions, l'ordre des déclarations ne change rien, dans un sens comme dans l'autre. 8C21CE58, du même type,
  est levée à la reprise par P8.2403.
- **Copie avant le test** (8C0D46F4, P8.1745) : 31 variantes à la reprise, sans gain (section 6).
- **Ordonnancement des flottants** (8C0DF510, 8C0E0E2C, 8C2159D0) : l'image lit une valeur après une écriture, ou
  range une écriture dans le créneau d'un `jsr`. Couper l'expression ou déplacer la lecture ne change rien ou grossit
  l'écart.
- **8C19B5C8** : sans la lecture morte de `cur`, l'ordre des appels est juste, mais la valeur mise en pile n'est pas la
  bonne. Une aide `drive_dist` qui regroupe le calcul de distance donne le même écart (228).
- **8C087E68** : la constante 60 et la somme des minutes échangent r3 et r4. L'aide en ligne qui rend 60 (P9.946)
  n'est dépliée qu'avec `#pragma inline_depth`. Elle laisse alors l'écart à 8.

## 4. Points à vérifier

- **8C120550** : l'écart passe de 12 à 10 en écrivant `use_second_vm` avant `entity_flags`. L'image écrit pourtant
  `entity_flags` d'abord. La forme gardée est donc plus loin de l'ordre de l'image, bien que l'écart soit plus petit.
  À la reprise, 30 variantes dans l'ordre de l'image restent à 12 : mêmes instructions, registres différents.
- **`TWindowSubShortCutList`** passe à `@unit` : ses 6 fonctions sont prouvées dans le fichier.
- **`rv.py`** (script de brouillon) cachait l'échec d'une fonction placée avant la fonction visée. Toutes les formes
  gardées ont été vérifiées par `tools/mw_compare.py` sur le fichier entier.
- **`TItemWpnHand`** passe à `@unit`. Ses 8 fonctions sont prouvées : 7 dans le fichier, plus 8C17A478 dans
  `floats.cpp`.
- **`loaders.cpp`** reste `@unit-partial`.
- **`translation-units.csv`** et **`proofs.csv`** ne sont pas régénérés.

## 5. Autocontrôle

Graine 2026 : 20 éléments tirés parmi les 21 du lot (18 fonctions et 3 patterns). Seul 8C0BFBC8 n'est pas tiré.

- Fonctions : l'écart avant est recalculé sur les fichiers de `HEAD`, l'écart après sur le worktree, avec
  `tools/mw_compare.py`.
- Patterns : la section et la ligne d'index sont vérifiées.

Résultat : 20 sur 20 exacts après correction. La relecture a corrigé deux erreurs :
- l'écart de départ de 8C17A2FC : 167 octets, et non 143 ;
- le contre-essai de P8.2400, mesuré à nouveau.

## 6. Reprise (même phase)

Le coordinateur a demandé une reprise des 14 fonctions proches, avec au moins 30 variantes nouvelles pour les sept plus
proches et 20 pour cinq autres. Les formes des autres lots ont été transposées : P8.2360, P8.2362, P8.2381, P8.2421,
P8.2422, et P8.2400 à P8.2402.

| Adresse | Avant | Après | Variantes | Formes essayées |
|---|---:|---:|---:|---|
| 8C21CE58 | 4 | **0** | 19 | locale du sélecteur placée (P8.2422), structures, lectures mortes ; `operator new` à locale (P8.2403) |
| 8C0D46F4 | 6 | 6 | 31 | `operator new` à locale, à deux retours ou externe ; `new` de placement ; allocation puis test ; classe sans fonction virtuelle (essai) ; P8.2422, P8.2340 |
| 8C21F124 | 6 | 6 | 30 | `pl` sans valeur, référence, pointeur sur `pos`, `const`, lectures mortes, ordre de `f_037C` |
| 8C087E68 | 8 | 8 | 53 | 16 formes de `get_internet_time_frames`, constante 60 en locale, résultat en locale, corps recopié dans `beats` |
| 8C118EF0 | 8 | 8 | 33 | types du pas, pas constant, `d` et `s` partagés, ordre des affectations, `while` |
| 8C119140 | 8 | 8 | 30 | mêmes formes, P8.2400 et P8.2422 |
| 8C120550 | 10 | 10 | 30 | ordre de l'image : zéro en locale ou en structure, aide `reset_and_decode`, décodage à plat (P8.2341), `switch` en `if` |
| 8C1188F0 | 12 | 12 | 21 | lectures propres au nombre, `(unsigned char)` (P8.2362), lecture de `h.count`, aide d'en-tête |
| 8C0DF510 | 19 | 19 | 20 | écriture par `pc.p[2].y`, pointeurs sur `p[2]`, `set_point` |
| 8C105264 | 19 | 19 | 21 | `operator new` à locale (P8.2403), `size` `int` ou non signé (P8.2360), lectures mortes |
| 8C2159D0 | 20 | 20 | 26 | échelle en locale, `x1` en locale, variantes de `column_set_x`, réemploi de `f` ou `w` |
| 8C0BFBC8 | 38 | 38 | 21 | `k` sans valeur (P8.2422), `(int)k` dans l'indice (P8.2381), pointeur sur l'entrée |

P8.2421 (`*p = v; p++;`) ne s'applique à aucune de ces fonctions : aucune ne copie par `*p++`.
Total de la reprise : 335 compilations.

Pistes notées :
- **8C087E68** : `t = (t + d.minute) * 60` dans `get_internet_time_frames` donne 5 octets dans `beats`, mais frames
  perd alors sa preuve (5 octets). Un corps recopié dans `beats` donne aussi 5. Aucune des deux formes n'est gardée.
- **8C0DF510** : écrire `pc.p[2].y` place la lecture de `depth` après l'écriture, comme dans l'image. L'adresse est alors
  calculée autrement (25 octets).
- **8C2159D0** : `x0 = -w + cx` donne 12 octets avec un `fneg` absent de l'image. La forme n'est pas gardée.
- **8C120550** : dans l'ordre de l'image, seuls six registres diffèrent (zéro r5 contre r6, décalage `0x3A8` r1
  contre r5).

Autocontrôle de la reprise : 8C21CE58 et les deux unités touchées relues par `tools/mw_compare.py` (6 sur 6, 11 sur
11). Les écarts après de la table sont remesurés sur le worktree.
