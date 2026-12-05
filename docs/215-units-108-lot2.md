# 215 : unités 108, lot 2 (phase 111)

Le lot reprend les 19 dernières fonctions `near` du jeu de sa liste (`specs/110-cw-7`).

| État | Fonctions |
|---|---:|
| Passées à `@addr` | 3 |
| Proches, écart inchangé | 16 |

Deux unités passent de partielles à complètes : `TBoss1DragonColli_C` et `TWindowMenu`.
Aucune preuve existante n'est perdue.

## 1. Tableau

L'écart est en octets, mesuré par `tools/mw_compare.py`. Les variantes sont comptées une par
compilation (journal du brouillon).

| Adresse | Fichier | Avant | Après | Formes essayées | Variantes |
|---|---|---:|---:|---|---:|
| 8C198E88 | `TBoss1DragonColli_C` | 8 | 0 | pas `radius * 2.0f` écrit dans la boucle (P8.2380) | 1 |
| 8C157674 | `TWindowMenu` | 18 | 0 | `entries[(int)j]` contre la mise en commun (P8.2381) | 15 + permute |
| 8C0427E4 | `gap_8C0422CC` | 20 | 0 | pointeur de ligne, `row` et `y` déclarés avant `i` (P8.2382) | 11 |
| 8C19804C | `TWindowSubCustomEquip` | 8 | 8 | opérandes permutés, locales, structures, aides inline, casts, compilateurs | 56 + permute |
| 8C173400 | `TQuestThread` | 15 | 15 | copies et structures sur `data` et `size`, casts, types, ordre des cas | 25 + permute |
| 8C01E920 | `TObjPlayer_8C01E5C0` | 28 | 28 | ordre des écritures de `PcWarp`, `PcScale`, `PcNpc`, aides, structures, `inline_depth` | ~50 |
| 8C01EF50 | `TObjPlayer_8C01E5C0` | 28 | 28 | même début que 8C01E920 (mêmes variantes) | ~50 |
| 8C01F4F0 | `TObjPlayer_8C01E5C0` | 28 | 28 | même début que 8C01E920 (mêmes variantes) | ~50 |
| 8C0CC604 | `TObjBoss1MokoHill_SoloM` | 30 | 30 | `for (long i)` (51), déclarations, casts, `out[0]` | 18 + permute |
| 8C0258B0 | `TObjPlayer_8C01E5C0` | 32 | 32 | `lerp4`, `frame` en structure (50), `d` séparé (40), lectures mortes | 20 |
| 8C0AF604 | `TTecCtrl` | 39 | 39 | structures, déclarations dans l'ordre de l'image (90), sans `p`, morts | 21 |
| 8C088000 | `lobby_sync_clock_from_rtc` | 40 | 40 | ordre des instructions, `digits2`, `k` en structure, casts | 22 |
| 8C04B924 | `TNECFontEORFunction` | 41 | 41 | ordre de `u` et `v`, copie de `g`, casts, lectures mortes | 21 |
| 8C1B4E78 | `TBoss4Type1` | 46 | 46 | troisième marqueur réécrit (signe, ordre, copie par champ), ordre de `i` et `r` | 21 |
| 8C1001B8 | `slime_anim` | 35 | 35 | aide `set_part`, ordres de `p`, `q`, `e`, structures, casts `(int)` | 23 |
| 8C107B18 | `TDeadSpot` | 64 | 64 | produits groupés (64), dans l'expression (64), `ax *= s` tôt (452) | 3 |
| 8C23AF30 | `TAdQuestVM` | 78 | 78 | forme naturelle, structure sur `t`, `cur` réutilisé (230) | 3 |
| 8C1C47C4 | `TObjRaderCol` | 114 | 114 | `return`, `while`/`return` (18), `for`, `goto`, P7.29 | 22 |
| 8C026984 | `TObjPlayer_8C01E5C0` | 198 | 198 | compteur de l'aide en structure (249) | 1 |

`permute.py --jobs 2` : 8C157674 (1 430 essais, correspondance seulement avec un pragma
interdit, qui a donné la forme P8.2381), 8C19804C (3 000 essais, 8), 8C0CC604 (3 002 essais,
51 à 50 sur la base `for (long i)`, sous l'écart gardé de 30).

## 2. Impasses

- **8C19804C** : l'image met `c->color` en r0 et `p->color` en r3 avant `mul.l`. La première
  valeur définie prend r3 ; aucune forme ne fait définir `p` d'abord.
- **8C173400** : `data` attendu en r12 et la taille en r13/r14. Le résultat de `new` est en r13
  dans l'image (cas 3 et 4), échangé chez nous.
- **Constructeurs de `TObjPlayerBase`** : l'image charge `0x5f8` en r0 avant `scale.x` et garde
  r8 ; écart commun aux trois constructeurs.
- **8C0CC604** : `out`/`i` et `w`/`nv` échangés ; fixer `i` en r11 décale les registres de travail.
- **8C04B924** : image `e` en r9, `g` en r8 (`u` fusionné dans `g`) ; l'ordre des déclarations
  ne change rien.
- **8C0AF604** : `techs` reste en r11 quel que soit l'ordre ; r14 dans l'image.
- **8C088000** : pointeur de l'heure en r3 et `k` en r5 dans l'image, l'inverse chez nous.
- **8C1C47C4** : l'image a un `bra test` d'entrée de boucle et un `bra fin ; nop` mort.
  `while (TObjPlayer_is_hidden(p)) return;` donne la bonne taille et 18 octets d'écart, mais avec
  le test en tête. `goto` dans un `do/while` et la forme P7.29 donnent le même code. Le code du
  fichier reste la forme `switch` (choix des phases 106 et 107).
- **8C0258B0**, **8C107B18**, **8C1001B8**, **8C23AF30**, **8C026984** : registres de travail
  permutés ou délai du `bra` ; aucune forme nouvelle ne réduit l'écart de la phase 107.

## 2 bis. Reprise (demande du coordinateur)

Le lot a repris les 16 `near` restantes, avec les mêmes règles. Aucune ne passe, aucun écart ne baisse.

- **8C19804C** : 35 variantes de plus. La valeur qui reçoit deux `extu.b` prend toujours r3, quel que
  soit l'opérande, le cast ou l'aide. Dans l'image, elle est en r0. Les compilateurs `r3` et par
  défaut donnent 234 octets.
- **8C173400** : 22 variantes. Le paramètre `size` en `unsigned long` ou `int` change tout le code.
  Le reste ne change rien. `permute.py` 10 minutes : 15 octets (6 113 essais).
- **Constructeurs de `TObjPlayerBase`** : environ 50 variantes du début commun. L'écart vient des
  temporaires d'adresse de `PcScale` (r0 chez nous, r4 et r8 dans l'image). Écrire `y` avant `x`
  donne 26 octets, mais l'ordre des rangements n'est plus celui de l'image : non retenu.
  `leader` en `short` donne 26 avec `mov #-1` au lieu de la constante du pool : non retenu.
- **8C0258B0** : `frame` en structure à un champ réunit ses valeurs dans un registre, mais fr0 et
  non fr15 (50 octets).
- **8C0AF604** : déclarer `techs`, `j`, `f`, `i` en tête dans l'ordre des rangs de l'image ne
  déplace pas `techs` (90 octets). Le rang ne suit pas l'ordre des déclarations ici.
- **8C088000**, **8C04B924**, **8C1001B8**, **8C1B4E78**, **8C0CC604** : 18 à 23 variantes
  chacune, sans gain (détail dans les commentaires `near`).
- `permute.py --jobs 2`, 10 minutes : 8C173400 (6 113 essais, 15) et 8C0CC604 (9 031 essais,
  30, depuis la forme gardée). Un appel sur 8C19804C s'est arrêté à 3 000 essais (8).
- Les formes P8.2380 à P8.2382 ont été transposées (calcul laissé en place, casts `(int)`, ordre
  des déclarations) : aucun effet sur ces fonctions.
- 8C1C47C4 garde la forme `switch` (consigne du coordinateur).

## 3. Patterns

| Identifiant | Titre | Preuve |
|---|---|---|
| P8.2380 | Pas écrit dans la boucle, sorti par le compilateur | 8C198E88 |
| P8.2381 | Cast `(int)` de l'indice contre la mise en commun | 8C157674 |
| P8.2382 | Pointeur de ligne local déclaré avant le compteur | 8C0427E4 |

Les trois lignes d'index suivent celle de P8.2348 ; les sections suivent la section P8.2348.

## 4. Points à vérifier

- `@unit-partial` devient `@unit` dans `TBoss1DragonColli_C.cpp` et `TWindowMenu.cpp`. Les
  autres fonctions de leurs plages sont prouvées ailleurs (`families_p8`, `families_p9`,
  `families_p14*`). L'agent principal doit régénérer les unités (`translation-units`).
- `gap_8C0422CC.cpp` n'a pas d'étiquette d'unité.
- 8C1C47C4 : la note de la phase 107 donnait 90 octets ; `mw_compare.py` en mesure 114 sur le
  fichier actuel. 8C026984 : 198 mesurés, 186 « comptés » dans la note de la phase 104.
- 8C1C47C4 : `while (…) return;` (18 octets, taille exacte) n'est pas retenu, comme en phase 106.
  À reprendre si une forme plus proche est jugée préférable pour une `near`.
- `symbols/proofs.csv` n'est pas mis à jour (consigne).

## 5. Autocontrôle

Graine 2026 : 20 éléments tirés parmi les 19 lignes du tableau et les 3 patterns. Pour une
fonction, l'écart est remesuré sur le fichier actuel. Pour un pattern, la section et la ligne
d'index sont vérifiées. Résultat : 18 sur 20 exacts au premier tirage. Deux écarts de notes ont
été corrigés : 8C1C47C4 (114 et non 90) et 8C026984 (198 et non 186).
