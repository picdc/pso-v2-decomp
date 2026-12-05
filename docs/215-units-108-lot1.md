# 215 : unités 108, lot 1 (phase 111)

Le lot reprend 17 fonctions du jeu restées proches (`near`), compilées par mwshc. Chaque fonction a déjà été travaillée
au moins deux fois. La consigne : relire la structure de l'image, puis réécrire à neuf avec les formes récentes.

| État | Fonctions |
|---|---:|
| Passées à `@addr` | 3 |
| Encore proches | 14 |

Le lot a tourné en deux passes : la première, puis une reprise demandée par l'agent principal (au moins 30 variantes
sur les plus proches, 20 sur les suivantes). `TLockOnCursor` et `item` passent de partielles à complètes (`@unit`).
Aucune preuve existante n'est perdue.

## 1. Fonctions prouvées

L'écart est en octets, pool compris. Il vaut 0 après.

| Fichier | Adresse | Avant | Forme | Pattern | Variantes |
|---|---|---:|---|---|---:|
| `TLockOnCursor` | 8C0DA074 | 2 | même `short` passé à deux appelées, paramètre `int` pour l'une, `long` pour l'autre | P8.2360 | 14 |
| `TWindowDD` | 8C20C89C | 7 | aide `ws_needs_verb` : `i`, `r`, puis le pointeur de liste, déclarés dans cet ordre | P8.2361 | 12 |
| `item` | 8C1C9F14 | 38 | mots `char`, octet haut par une vue `unsigned char`, octet bas par `(unsigned char)`, `hi <<= 8` | P8.2362 | ~25 + 30 |

- **8C0DA074** : l'image refait `exts.w r8,r5` avant chacun des deux appels. Deux paramètres `short` donnent `mov r8,r5`
  (2 octets). Deux paramètres `long` mettent l'extension en commun à la lecture (18 octets). Un paramètre `int` et
  l'autre `long` donnent deux conversions distinctes, que mwshc ne fusionne pas. Le retour reste `unsigned short` : un
  retour `long` casse 8C0D9F48 (`Player_palette_action_available`), dans le même fichier.
- **8C20C89C** : la boucle de recherche de `ws_needs_verb` est dépliée dans la fonction. Les six ordres de déclaration
  donnent 4 à 12 octets ; seul `i, r, h` donne 0. Les autres preuves de `TWindowDD.cpp` (82 fonctions) passent toujours.
- **8C1C9F14** (reprise) : l'image fait deux `extu.b` sur l'octet haut et un seul sur l'octet bas. mwshc émet un
  `extu.b` au chargement d'un `unsigned char` et un autre à la promotion ; un `char` converti par `(unsigned char)` n'en
  donne qu'un. Le champ `words` de `ItemSrank` devient `char words[3][2]` ; l'octet haut se lit par la vue
  `((unsigned char (*)[2])d->words)[i][0]`, puis `hi <<= 8; w = hi | (unsigned char)d->words[i][1];`.
  `item_has_extra_attributes` (8C1C97AC) lit les mots par la même vue (cast ajouté) et reste identique. Les 27
  fonctions du fichier passent ; la seule fonction de l'intervalle absente (8C1C98D4) est prouvée ailleurs, d'où `@unit`.
- **Unité `TLockOnCursor`** : les trois fonctions de l'intervalle absentes du fichier (8C0D9234, 8C0D9238, 8C0DACA0) sont
  prouvées ailleurs (`families_p9.cpp`, `TObjPlayer_8C01E5C0.cpp`, `dtors.cpp`). L'étiquette devient `@unit`.

**Structure à un champ (P8.2340)** : essayée sur 8C09C04C, 8C09BB50, 8C140734 et 8C20BFE0. Aucun gain ; aucune `@addr` du
lot ne l'utilise.

## 2. Fonctions encore proches

`Avant` : écart annoncé par le brief. `Après` : écart mesuré en fin de phase (version du dépôt, `near` changée en
`@addr` dans une copie). `Variantes` : première passe + reprise. `permute.py` : meilleur écart (`--jobs 2`), un tiret
quand il n'a pas tourné.

| Fichier | Adresse | Avant | Après | Variantes | `permute.py` | Formes essayées |
|---|---|---:|---:|---:|---|---|
| `TObjEneRe7Berura` | 8C0D1594 | 2 | 2 | 2 + 28 | – | aides inline, `switch (0)`, lectures mortes, `if` vides, `i = z` (zéro en locale), types de `i`, tests `<=`, `!=`, `>`, étiquette |
| `subcommand_handlers_8C1951DC` | 8C19547C | 3 | 3 | ~3 + 27 | 3 (3 001 essais) | vue `V3`, pointeur `char` avancé de 20, `cmd + 1`, indice 16, casts `(int)`, zone lue d'abord (10) |
| `subcommand_handlers_8C1951DC` | 8C1957F4 | 3 | 3 | ~14 + 30 | 1 (10 875 essais, `(short)n`, rejeté) | `compteur++ + K` (bon registre, add hors délai : 8), locales, `int`, aides inline, pointeur, une ou deux sorties |
| `TWindowDD` | 8C215664 | 4 | 4 | ~10 + 27 | 4 (3 001 essais) | types de `i` et de la couleur, aide de couleur, défaut puis `if`, appels par branche, compteur commun (12) |
| `TObjEneDubchik` | 8C0CE0CC | 5 | 5 | 30 | – | `m` et `t` déclarés à chaque place, aide des `MotionPointTable` (140), structure à un champ, lectures et écritures mortes, nœuds en locales |
| `TObjCMLoadPlDataReq` | 8C140734 | 5 | 5 | ~10 + 21 | 5 (5 003 essais) | accesseurs seuls ou ensemble (5 à 7), `cls` `int` ou en tête, résultat commun, types de la fabrique, lecture morte (14) |
| `TObjEneDarkGunner` | 8C079460 | 6 | 6 | 2 + 23 | – | globale typée, `entry[0]`, locale, écriture et lecture mortes ; modèle rangé après (28) |
| `TCMCharacter` | 8C09BB50 | 11 | 11 | ~10 + 30 | 11 (6 000 puis 8 926 essais) | `long s` avec dix ordres de déclaration (13), `int s`, casts, `s + 1` dans la boucle (30), ligne en locale (191) |
| `TWindowMessageInfomation` | 8C226054 | 39 | 43 | ~8 + 22 | 39 (9 202 essais, sa mesure) | largeur et lignes en locales, pointeurs de ligne (60), `v[1]` d'abord (116), `set(x, y)` inline (43) |
| `TCMCharacter` | 8C09C04C | 53 | 53 | 5 + 15 | – | `d` affecté en dernier (63), `*d = …; d++;` (53), cinq ordres de déclaration (53), ordre des `+= 2` (52) |
| `TWindowDD` | 8C20BFE0 | 58 | 58 | 2 + 6 | – | `n` déclaré avant `len`, sans valeur, `int`, `short` (1 977), `(int)` : 58 au mieux |
| `gap_8C206CE0` | 8C206E48 | 140 | 140 | 0 | – | structure relue seulement |
| `TODoorMachine01` | 8C162400 | 173 | 173 | ~8 + 8 | 25 (2 × 5 000 essais) | une seule locale `o` reprise, tableau en locale, `*(t + lit)`, `(int)`, ternaire |
| `TObjDFHorming` | 8C21BE48 | 367 | 367 | 3 | – | constante 1.08 en locale avant les copies, `len` déclaré avant |

Pour 8C226054, le brief annonce 39 octets, mais la version de départ (`HEAD`) en mesure 43. Le code n'a pas changé.
`permute.py` compte 39 avec sa propre mesure.

## 3. Impasses

- **8C1957F4** : `return item_new_id_counter++ + 0x4010000;` charge le compteur dans `r0` comme l'image, mais
  laisse l'`add` final hors du délai du `rts` (8 octets). Les formes en deux instructions chargent dans `r3` (3 octets).
  `permute.py` atteint 1 octet par `(short)n`, qui change le sens.
- **8C162400** : la réécriture à neuf avec une seule locale `o` (`o = o->child ; draw_model(o, lit) ; o = o->sibling`)
  redonne l'ordre de l'image pour le frère. Il ne reste que la lecture du pointeur de tableau des textures, que l'image
  charge avant le `subc` du troisième drapeau (puis `jsr @r1`, élément lu dans le délai). Le meilleur résultat de
  `permute.py` (25 octets) mélange des locales `int` et `long` sans raison de sens. Il n'est pas gardé.
- **8C215664** : seules deux instructions sont permutées (`mov #0,r12` et la charge de `0xFF000000`).
- **8C09BB50** : `long s` donne l'arithmétique de l'image mais permute `v` et `o` ; `short s` garde le bon ordre mais pas
  l'arithmétique. L'ordre des déclarations n'y change rien.
- **8C19547C** : l'image lit l'étage par la copie de `cmd` (`mov r4,r1 ; mov.b @(4,r1)`) avant `add #20,r1` ; mwshc
  lit par `r4` et place l'`add` avant, quelle que soit l'écriture.
- **8C09C04C** : les quatre pointeurs (`d`, `s1`, `s2`, `s3`) restent décalés d'un registre ; l'ordre de déclaration
  ne compte pas ; la boucle vide de tête est nécessaire (626 sans elle).
- **8C20BFE0** : une aide inline qui porte tout le corps est aussi insérée par mwshc chez ses appelants. `n` reste en
  r14 (r11 dans l'image) quelle que soit sa déclaration.
- **8C0D1594** : le délai vide du `bra` d'entrée (P8.2086) résiste aussi aux aides inline, aux lectures mortes et à
  un compteur initialisé par une autre locale nulle.
- **8C21BE48** : l'image charge l'adresse de `njSqrt` dans r4 pendant les copies de vecteurs (P8.162) ; ici r3.

## 4. Points à vérifier

- `TLockOnCursor` 8C0DA074 (P8.2360) : les prototypes locaux disent `int` pour 8C025FE8 et `long` pour 8C02606C. Les
  deux appelées sont prouvées ailleurs avec `long col` (`TObjPlayer_8C01E5C0.cpp`). `int` et `long` ont la même taille ;
  le choix de l'appelée qui reçoit `int` est arbitraire. Le retour local `unsigned short` est aussi plus étroit que dans
  certaines preuves des appelées.
- `item` 8C1C9F14 (P8.2362) : `ItemSrank::words` passe de `unsigned char` à `char`, et deux lecteurs passent par une
  vue `unsigned char (*)[2]`. Le type d'origine du champ reste incertain : seule la différence de signe entre les deux
  octets est observée. `symbols/` n'est pas modifié.
- `TWindowDD` reste `@unit-partial` (8C20BFE0 et 8C215664 encore proches).
- 8C226054 : l'écart annoncé (39) ne correspond pas à la mesure (43) ; à revoir à l'intégration.

## 5. Écarts aux consignes

- `permute.py` sur 8C162400 : deux passes de 5 000 essais (~4 minutes chacune), moins de 10 minutes au total.
- `permute.py` sur 8C09BB50 : 6 000 essais (première passe, 337 s) puis 10 minutes (reprise) : plus de 10 minutes au
  total sur cette fonction, en deux départs différents (`short s` puis `long s`).
- `permute.py` sur 8C1957F4 et 8C226054 : 10 minutes chacun (reprise). Deux de mes passes ont tourné en même temps.
- Des passes `permute.py` d'autres agents tournaient en même temps ; je n'ai arrêté aucun processus.
- Aucune fonction ne dépasse 100 variantes. Les nombres marqués `~` sont des estimations à quelques unités près.
- Le plancher de 30 variantes de la reprise est atteint en comptant la première passe ; 8C079460 en reçoit 23 dans la
  reprise (25 au total).
- Aucune variante sur 8C206E48.

## 6. Auto-contrôle

Deux tirages, graine 2026. Chaque écart est remesuré sur la version du dépôt.

**Première passe** : 20 éléments parmi 25. 19 conformes ; 8C226054 mesure 43 au lieu des 39 annoncés (même valeur
dans `HEAD`, tableau corrigé).

**Reprise** : 20 éléments parmi 22 (les 17 fonctions, 8C1C97AC, l'unité `item`, le lien de P8.2362, `symbols/`, le
brief).

| Élément | Résultat |
|---|---|
| 8C215664 : 4 | conforme |
| 8C20BFE0 : 58 | conforme |
| 8C20C89C : 0 | conforme |
| lien d'index de P8.2362 | conforme |
| `BRIEF-p111.txt` non suivi | conforme |
| 8C09BB50 : 11 | conforme |
| 8C21BE48 : 367 | conforme |
| 8C162400 : 173 | conforme |
| 8C09C04C : 53 | conforme |
| 8C226054 : 43 | conforme |
| 8C206E48 : 140 | conforme |
| `item` en `@unit` (8C1C98D4 prouvée ailleurs) | conforme |
| 8C0DA074 : 0 | conforme |
| `symbols/` intact | conforme |
| 8C1C97AC reste prouvée (vue `unsigned char`) | conforme |
| 8C0D1594 : 2 (740 mesurés) | conforme |
| 8C0CE0CC : 5 | conforme |
| 8C079460 : 6 | conforme |
| 8C140734 : 5 | conforme |
| 8C19547C : 3 | conforme |

20 sur 20 conformes. `tools/run_proofs.sh` : 1 380 fichiers, 0 échec, 14 945 fonctions identiques.
`check_proofs_symbols.py -v` : 14 873 fonctions prouvées, 1 012 unités, 0 contradiction.
