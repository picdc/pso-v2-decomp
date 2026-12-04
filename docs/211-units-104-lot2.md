# 211 : unités 104, lot 2 (phase 107)

Le lot reprend les 49 fonctions du jeu encore proches (`near`) de sa liste.

| État | Fonctions |
|---|---:|
| Passées à `@addr` | 12 |
| Proches, écart réduit | 10 |
| Proches, écart inchangé | 25 |
| Non reprises (`word_select_build_text_en` et `_jp`) | 2 |

Huit unités passent de partielles à complètes (`@unit`). Aucune preuve existante n'est perdue.

## 1. Fonctions prouvées

L'écart avant est en octets, pool compris. L'écart après est 0 pour toutes.

| Adresse | Fichier | Avant | Forme | Pattern |
|---|---|---:|---|---|
| 8C05C54C | `TObjEneDD_ST_8C05C01C` | 9 | aide à deux locales en structures (`alive`, `valid`) | P8.2340 |
| 8C05C638 | `TObjEneDD_ST_8C05C01C` | 9 | déroule 8C05C54C | P8.2340 |
| 8C06718C | `TBoss1Dragon` | 10 | compteurs des deux boucles en structures | P8.2340 |
| 8C0A46F0 | `TCameraEditor` | 18 | fin de table en structure | P8.2340 |
| 8C0B6120 | `TTecPlayerInfluence` | 15 | `b` et `n` en structures | P8.2340 |
| 8C0F491C | `TObjEneDf2Bringer` | 10 | pointeur `p` en structure | P8.2340 |
| 8C185814 | `subcommand_handlers_8C1853C4` | 8 | pointeur sur l'élément avant la comparaison | P8.2342 |
| 8C1EB5B0 | `TObjWarpBoss_8C1E7C88` | 15 | pointeur `a` en structure | P8.2340 |
| 8C1EC938 | `TObjWarpBoss_8C1E7C88` | 33 | `lv`, `idx` et `t` en structures | P8.2340 |
| 8C20B6C0 | `TWindowDD` | 21 | somme flottante coupée par `top -= …` | P8.2343 |
| 8C243FBC | `TChallenge` | 9 | décodage écrit à plat dans une aide inline | P8.2341 |
| 8C24AFB0 | `TItemWpnRocketPunch` | 5 | modèle et textures dans une paire | P8.2263 |

## 2. Structure locale : fonctions concernées

Mettre une locale dans une structure change l'ordre d'attribution des registres (P8.2340). C'est un artifice.
L'utilisateur l'admet dans une `@addr` (décision transmise par le coordinateur). Chaque déclaration porte le commentaire
`// structure a un champ : registres seulement (P8.2340)`.

Pour repasser une fonction en `near`, remplacer la structure par des locales simples. L'écart devient alors :

| Adresse | État | Structure | Écart sans l'artifice |
|---|---|---|---:|
| 8C05C54C | `@addr` | `{ long alive; }` et `{ long valid; }`, dans l'aide `entity_valid_pair` | 9 |
| 8C05C638 | `@addr` | la même aide, dépliée | 9 |
| 8C06718C | `@addr` | `{ long m; }` et `{ long j; }` | 10 |
| 8C0A46F0 | `@addr` | `{ CameraEntry *end; }` | 18 |
| 8C0B6120 | `@addr` | `{ TObjEntity *b; }` et `{ long n; }` | 15 |
| 8C0F491C | `@addr` | `{ DfMotionPoint *p; }` | 10 |
| 8C1EB5B0 | `@addr` | `{ Attack *a; }` | 15 |
| 8C1EC938 | `@addr` | `{ signed char lv; }`, `{ short idx; }` et `{ IdPair *t; }` | 33 |
| 8C10DB58 | `near` | `{ long tech; }` | 10 |
| 8C21CE58 | `near` | `{ long cur; }`, dans le constructeur | 14 |

8C24AFB0 n'est pas dans la liste : sa structure groupe un modèle et ses textures, qui vont ensemble.

## 3. Fonctions proches

« Essais » compte les variantes compilées. Le plafond était de 50, plus un `permute.py` de 3 minutes.

| Adresse | Fichier | Avant | Après | Essais | Formes essayées |
|---|---|---:|---:|---:|---|
| 8C0DA074 | `TLockOnCursor` | 2 | 2 | 23 | `slot` en short, non signé, long, référence, structure ; aides inline ; lecture morte. |
| 8C124EC4 | `TObjEneBalClawClaw` | 4 | 4 | 17 | lectures mortes déplacées, copie par pointeur, locale `short`. `permute.py` : 4. |
| 8C126A18 | `TObjEneBalClawClaw` | 8 | 4 | 26 | masque chargé d'abord, puis `fl &= e->flags` (gardé) ; aides inline, structures locales. `permute.py` : 4. |
| 8C215664 | `TWindowDD` | 4 | 4 | 13 | compteur hors du `for`, lectures mortes, test inversé, structures locales. |
| 8C21CE58 | `TWindowSubShortCutList` | 14 | 4 | 15 | structure à un champ dans le constructeur (P8.2340, gardée) ; restent r12 et r13 échangés. |
| 8C0CE0CC | `TObjEneDubchik` | 5 | 5 | 21 | `operator new` réécrit, enveloppe inline, locale du `new`, structures locales, lectures mortes. `permute.py` : 5. |
| 8C02DF90 | `TProtocol` | 6 | 6 | 13 | opérateur en aide inline, références, résultat en locale, structures locales. `permute.py` : 6. |
| 8C0D46F4 | `TObjEneMe3Shinowa` | 6 | 6 | 28 | `operator new` réécrit, enveloppe inline, locale du `new`, structures locales, lectures mortes. `permute.py` : 6. |
| 8C10DB58 | `TNpcPlayer` | 10 | 6 | 18 | structure à un champ pour `tech` (P8.2340, gardée) ; restent fr1 et fr2 échangés. `permute.py` : 6. |
| 8C10ECC4 | `TNpcPlayer` | 8 | 6 | 39 | `tp /= mx` en locales (gardé) ; restent fr1 et fr2 échangés. `permute.py` : 6. |
| 8C19804C | `TWindowSubCustomEquip` | 8 | 8 | 18 | opérandes en locales, aide inline du produit, produit en deux temps. `permute.py` : 8. |
| 8C09BB50 | `TCMCharacter` | 11 | 11 | 39 | indice `short` ou `long`, en deux temps, structures locales, modèle relu. `permute.py` : 11. |
| 8C120550 | `TObjNpcBase` | 12 | 12 | 8 | zéro en structure, écritures chaînées, lectures mortes, pointeur sur le champ. |
| 8C03D954 | `loaders` | 14 | 14 | 18 | structures locales, pointeur d'entrée avancé, ordre des déclarations. |
| 8C157674 | `TWindowMenu` | 18 | 18 | 15 | indice `short`, pointeurs de table en locales, aides inline, structures locales. |
| 8C0DF510 | `TWindowFukidasi` | 143 | 19 | 46 | profondeur lue avant la dernière écriture (P8.2346, gardé) ; affectations composées, aides inline. `permute.py` : 16. |
| 8C1D5E64 | `vt8C2823C4` | 19 | 19 | 33 | copie de `this`, compteur propre, place du chargement de `buv`, structures locales. |
| 8C0427E4 | `gap_8C0422CC` | 20 | 20 | 42 | coordonnée en aide inline, compteurs partagés, pointeur de ligne, structures locales. |
| 8C1ED880 | `TObjWarpBoss_8C1E7C88` | 26 | 26 | 18 | structures locales sur chaque locale (14 formes). |
| 8C1ED4DC | `TObjWarpBoss_8C1E7C88` | 32 | 32 | 21 | zéro en structure de quatre types, zéro calculé, structures locales. |
| 8C1001B8 | `slime_anim` | 362 | 35 | 50 | `@compiler r3ide`, aide inline, lecture morte après le `if / else` (P8.2344), ordre des pointeurs (gardés). `permute.py` : 35. |
| 8C0AF604 | `TTecCtrl` | 39 | 39 | 27 | compteurs par boucle, ordre des déclarations, structures locales. |
| 8C226054 | `TWindowMessageInfomation` | 39 | 39 | 34 | pointeurs de ligne, calcul en deux temps, déclaration avant le pragma suivant (P8.2301). |
| 8C088000 | `lobby_sync_clock_from_rtc` | 40 | 40 | 28 | secondes dans `now`, aide `digits2` réécrite, lecture morte déplacée, structures locales. |
| 8C129310 | `TContainerAncient01` | 41 | 41 | 11 | copie par aide inline, quotient en une ou deux instructions, lectures mortes. |
| 8C09C04C | `TCMCharacter` | 53 | 53 | 18 | ordre des déclarations, pointeur de destination lu en dernier, structures locales. |
| 8C107B18 | `TDeadSpot` | 379 | 64 | 33 | produit fait sur place avant la soustraction (P8.2347, gardé) ; reste le dernier bloc. `permute.py` : 64. |
| 8C19B5C8 | `TAdVMSelect` | 216 | 78 | 45 | curseur copié dans une locale et lecture morte (P8.2345, gardé). `permute.py` : 78. |
| 8C23AF30 | `TAdQuestVM` | 218 | 78 | 6 | curseur copié dans une locale et lecture morte (P8.2345, gardé). `permute.py` : 78. |
| 8C0E0E2C | `TWindowFukidasi` | 236 | 87 | 50 | `0x8000` ajouté dans l'argument (P8.2348, gardé) ; affectations composées, structures locales ; permute.py : 0 octet, mais avec `opt_propagation off`, interdit. |
| 8C1C47C4 | `TObjRaderCol` | 90 | 90 | 52 | `switch`, `if` imbriqués, `return` en double ; l'image a deux `bra ; nop` de suite. |
| 8C162400 | `TODoorMachine01` | 173 | 173 | 22 | frère et drapeau dans un autre ordre, locales propres, lectures mortes, structures locales. |
| 8C21BE48 | `TObjDFHorming` | 367 | 367 | 17 | longueur calculée par aide inline, en deux temps, en structure ; lectures mortes. |
| 8C0D1594 | `TObjEneRe7Berura` | 580 | 580 | 20 | lectures mortes, boucle `while`, `if` mort (22 octets, mais un `tst` reste : non gardé). |
| 8C196CA4 | `TObjCMSprCharSelBG` | 1006 | 1006 | 2 | non reprise, sauf mesure des compilateurs r3 (649) et mars (1 278). |

## 4. Impasses et pistes

- **Délai laissé vide** (8C0D1594, 8C1C47C4, 8C21BE48) : une cause est trouvée sur 8C1001B8, qui a le même symptôme.
  Une lecture morte placée après la jonction d'un `if / else` laisse le `bra` seul dans son bloc (P8.2344).
  - 8C1C47C4 : piste à essayer en premier. Le plafond était atteint quand elle est apparue.
  - 8C0D1594 : le `bra` précède une boucle, sans `if` juste avant. Un `if` mort descend à 22 octets, mais laisse un `tst`.
  - 8C21BE48 : le délai vide est celui d'un `jsr`. La cause est différente et reste inconnue.
- **8C0E0E2C** : `permute.py` trouve 0 octet, avec `#pragma opt_propagation off`, interdit. La même copie sans le
  pragma reste à 87 octets, en locale, avec une lecture morte ou en structure.
- **8C0DF510** : `permute.py` descend à 16 octets en inversant deux facteurs. L'image les multiplie dans l'ordre de
  notre source. Forme non gardée.
- **8C10ECC4 et 8C10DB58** : même rapport de PM, même échange de fr1 et fr2.
- **Compteur de boucle en structure** : la réduction de force disparaît souvent, avec des centaines d'octets d'écart.

## 5. Points à vérifier

- **Plafond dépassé** : 8C1C47C4 a 52 essais. Les deux derniers mesurent la source inchangée avec les compilateurs r3 et
  mars. Cette mesure a été faite sur les 37 fonctions alors proches, par un script : c'est un petit balayage automatique.
- **Comptes d'essais** : ils contiennent des reprises de la même variante (8C1ED4DC et 8C20B6C0 surtout).
- **8C243FBC** : `cmode_decode_slot_time` refait le calcul de `cmode_decode_time`. Rien ne prouve que la source
  avait deux écritures.
- **`slime_anim.cpp`** : l'unité passe au compilateur `r3ide`. Ses trois preuves restent justes.
- **`translation-units.csv`** n'est pas régénéré alors que huit unités deviennent complètes.

## 6. Autocontrôle

Graine 2026 : 20 éléments tirés parmi les 57 lignes des tableaux et les 9 patterns. Pour une fonction, l'écart avant est
recalculé sur la version de départ et l'écart après sur la version actuelle. Pour un pattern, la section et la ligne
d'index sont vérifiées. Résultat : 20 sur 20 exacts.
