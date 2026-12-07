# 229 — Lot 2 (phase 125) : huit `near` du jeu à 10 octets ou moins (mwshc), en profondeur

_Chantier de `specs/124-near-6/`. Sous-agent mwshc du lot 2, worktree `phase125-2` (base 4e41f96f). 7 fichiers,
8 `near`. 2026-12-07._

## Bilan

- **Une fonction gagnée** : 8C0CC604 `boss1_mound_mesh_build` (6 → **MATCH**). L'unité
  `TObjBoss1MokoHill_SoloM` devient complète (24/24) : `@unit-partial` → `@unit`.
- **Sept `near` restent**, écart inchangé : 8C02DF90 (6), 8C10DB58 (6), 8C10ECC4 (6), 8C21F124 (6),
  8C087E68 (8), 8C19804C (8), 8C120550 (10).
- **Patterns** : P8.2700 (prouvé, 8C0CC604) ; P8.2701 (observé, 8C10ECC4 et 8C10DB58).
- **Méthode** : lecture octet par octet de l'écart (copie de `mw_compare.py` au brouillon qui liste les mots
  différents par adresse : l'affichage `--diff` se décale sur les pools), hypothèse nommée, essai ciblé, puis
  `permute.py` (`--jobs 2`, 15 minutes par recherche, graines 12501 à 12512, deux au plus en parallèle).
  Pour 8C10ECC4/8C10DB58 : fonction réduite au brouillon (60 formes) pour isoler la règle de l'allocateur.
- **Pistes nouvelles sans effet** : options des panneaux du greffon `r3ide` (`CWPLUG_SET` : chaque octet des
  panneaux « SH CodeGen », « SH Global Optimizer », « C/C++ Compiler » basculé, dont l'inlining différé) ;
  `#pragma defer_codegen` ; types des locales (balayages).

## Par fonction

### 8C0CC604 `boss1_mound_mesh_build` : 6 → MATCH (gagnée)

- **Écart lu** (6 mots) : dans les deux dernières boucles, `mov r14,r11` (copie de `vl`) et `extu.w r3,r8` (`nv`)
  dans l'image ; mwshc met la copie en r8 et `nv` en r11. Les autres préservées (`s` r9, compteur r10) sont justes.
- **Hypothèses** : (a) le type de `nv` pèse sur son rang (`long`, `int`, `unsigned long`, `short`) : `long` met `nv`
  en r8 mais fait tourner les trois autres (12) ; (b) déclarations au point d'affectation (`float *w = vl;`,
  `unsigned short nv = …`, `MoundSoloVtx *s = …`) et compteur de fonction ou de bloc dans la boucle finale :
  balayage de 64 formes, 6 au mieux ; (c) curseurs échangés (21) ; (d) **la copie portée par `f`**, pointeur de
  fonction mort depuis la première grille (P8.2460 notait 12 pour ce seul changement).
- **Forme gagnante** : (d) avec (a) : `f = vl; … if (f[1] > 15.0f) { s->dst = &f[1]; s->base = f[1]; … } f += 6;`
  et `long nv; … nv = (unsigned short)(*h++ >> 16);` ; `w` supprimé. Réduction (P8.2461) : `f` seul 12, `long` seul
  12, `int` : MATCH, `unsigned long` : 2, `short` : 13 ; compteur de fonction dans la boucle finale : 6. Même sens :
  `f` n'est plus lu après la première grille ; `nv` garde la même valeur (0 à 65 535).
- **Contrôles** : `mw_compare.py` 21/21 sur le fichier ; `run_proofs.sh` du fichier : 0 échec ;
  `match_units.py --unit` : 24/24 → `// @unit TObjBoss1MokoHill_SoloM` ; `check_proofs_symbols.py` : 0 contradiction.
- `permute.py` 15 minutes (graine 12502, 12 479 essais) avant la trouvaille : 6. Trouvée à la main (essai f_l_0 du
  brouillon), en combinant la piste de P8.2460 (phase 121) et l'élargissement du type.

### 8C10ECC4 `npc_ctrl_update_low_hp_flags` (6) et 8C10DB58 `TNpcPlayer_choose_attack` (6)

- **Écart lu** : `float fpul,fr2 / fr1` (numérateur, diviseur), `fdiv fr1,fr2`, `fcmp/gt fr0,fr2`, `fcmp/eq fr0,fr1` ;
  l'image : numérateur dans `fr1`, diviseur dans `fr2`, `fdiv fr2,fr1`. Même ordre des lectures et des conversions.
- **Hypothèses et essais en place** (8C10ECC4, 24 formes) : `hp` réutilisé pour le numérateur ou le diviseur,
  déclarations en tête ou sans valeur (`float mx, tp;` dans les deux ordres), `tp <= 0.2f`, `0.2f >= tp`, `mx` en
  booléen, `!(mx == 0.0f)`, `if` imbriqués, quotient en `/=` dans le test : 6 partout. `mx` déclaré et converti
  d'abord : registres justes, conversions inversées (6).
- **Fonction réduite** (brouillon `mini.py`, 60 formes) : mwshc convertit toujours d'abord la valeur qui reçoit
  `fr2`. Seule exception : `(float)max` mis en commun (deux fois dans la source) : `fr1` d'abord, mais pour le
  diviseur. Le seul moyen trouvé d'obtenir l'image : relire `mx` **après** le test (`if (mx > 0.5f)`), ce que la
  source n'a pas ; lectures et écritures mortes de `mx` sans effet (ôtées avant l'allocation). Pattern P8.2701.
- 8C10DB58 : tech porté par `kind` ou `near_` morts (P8.2700, sans la structure à un champ) : 10, comme la forme
  saine ; `mx` converti d'abord : 17.
- **Cause de l'impasse** : registres flottants ; l'image allonge la vie du diviseur sans code visible.

### 8C02DF90 `TProtocol::cmd_0E_handler` (6)

- **Écart lu** : `mov #-1,r6` (found), `mov r3,r5` (drapeau de `operator==`), `mov r5,r0`, `mov r4,r6`, `mov r6,r0`
  dans l'image ; l'inverse chez nous (found r5, drapeau r6). Le drapeau interne reste r7 des deux côtés.
- **Essais** (12 formes) : `&&` développé en place (6), `==` commuté (55), accolades, `1 == (…)`, `eq` local de
  boucle, `found = -1` avant la copie de `meet` (46), `found` initialisé à la déclaration (73), borne `n` en locale,
  `continue`, `while`. Types de `i` et `found` (19 combinaisons de `long`, `int`, `short`, `unsigned`) : 6 au mieux.
- **Cause** : registres (rang du drapeau de l'aide en ligne contre la locale `found`).

### 8C21F124 constructeur `TObjPlayerEnding` (6)

- **Écart lu** : l'image charge `pos.x`, `pos.y` (`mov.l @r6,r5 ; mov.l @(4,r6),r3`) puis la constante 0xB0
  (`rot_y` lu par `p`) ; mwshc charge 0xB0 d'abord. Ordonnancement seul (3 instructions).
- **Essais** : options des panneaux du greffon (40 bascules) : rien ne déplace la constante seule.
- **Cause** : ordre (priorité de l'ordonnanceur).

### 8C087E68 `get_internet_time_beats` (8)

- **Écart lu** : constante 60 en r4 (image r3), minute et somme en r3 (image r4) dans le corps déplié de
  `get_internet_time_frames`.
- **Hypothèses** : (a) dépliage différé (`#pragma defer_codegen`, `beats` défini avant `frames`) : 8 ; options
  `-inline` refusées par le greffon ; octets du panneau C/C++ (14 bascules) : 8 ou 47 ; (b) aide en ligne commune
  à `frames` et `beats` : 8 (43 à deux niveaux) ; (c) balayage des formes de `frames` qui gardent sa preuve : 180
  formes (étapes de l'heure, de la minute, des secondes, `k` lu d'abord comme P8.2461, retour) : `frames` juste
  dans 54, `beats` 8 ou 31 ; types de `t` et `off` (12) : 8 ou 116.
- **Cause** : registres dans le corps déplié ; `permute.py` n'a pas de mutation sur `beats` (une expression).

### 8C19804C `TWindowSubCustomEquip::place_part_triplet` (8)

- **Écart lu** : l'image charge `c->color` dans r0 (double `extu.b`) et `p->color` dans r3, `mul.l r0,r3` ;
  mwshc met `c->color` en r3, `p->color` en r0. Ordre des lectures identique.
- **Essais** : neuf formes du masque et des casts (`(unsigned char)c->color & 0xFF`, `0xFFu`, `unsigned short`…) :
  8 à 91 ; produit commuté : 12 (seul l'ordre du `mul.l` change, `c` reste en r3) ; types de `a` et `i` (13) : 8 à 46.
- **Cause** : registres.

### 8C120550 constructeur `TObjNpcBase` (10)

- **Écart lu** : ordre de l'image (`phase`, `entity_flags`, puis `use_second_vm` après le chargement de 0x374) :
  mêmes instructions, registres différents (zéro r5 contre r6, 0x3A8 r1 contre r5, 0x44000000 r3 contre r1).
- **Essais** : options des panneaux (90 bascules) : rien ; `permute.py` depuis l'ordre de l'image (12) : revient à la
  forme du fichier (10).
- **Cause** : registres.

## Tableau

Écart en octets (`mw_compare.py`, copie avec la seule `near` en `@addr`). « Var. » : formes écrites une à une
(en place). « Bal. » : formes produites par script (types, déclarations, formes de `frames`, bascules d'options),
comptées à part. « Perm. » : minutes de `permute.py` (`--jobs 2`), départ entre parenthèses.

| Adresse | Nom | Écart avant → après | Var. | Bal. | Perm. | Cause de l'impasse |
|---|---|---|---:|---:|---|---|
| 8C0CC604 | `boss1_mound_mesh_build` | 6 → **MATCH** | 22 | 71 | 15 (fichier, 12 479 essais : 6) | — (P8.2700) |
| 8C02DF90 | `TProtocol::cmd_0E_handler` | 6 → 6 | 12 | 109 | 30 (fichier 10 092 ; `&&` développé 10 753) | registres (`found` r5 contre r6) |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 6 → 6 | 24 | 90 + 60 (réduite) | 29 (`mx` d'abord 9 521 ; fichier 10 135) | registres flottants (P8.2701) |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 6 → 6 | 5 | réduite (commune) | 15 (`mx` d'abord, 17 → 6 : forme du fichier ; 9 482) | registres flottants (P8.2701) |
| 8C21F124 | ctor `TObjPlayerEnding` | 6 → 6 | 0 | 40 | 30 (fichier, deux graines : 14 853 et 15 680 essais) | ordre (0xB0 avant `pos`) |
| 8C087E68 | `get_internet_time_beats` | 8 → 8 | 7 | 210 | 0 (aucune mutation) | registres (60 en r4) |
| 8C19804C | `place_part_triplet` | 8 → 8 | 10 | 13 | 29 (fichier, deux graines : 13 503 et 14 795) | registres (`c->color` r3 contre r0) |
| 8C120550 | ctor `TObjNpcBase` | 10 → 10 | 1 | 90 | 30 (ordre de l'image 12 → 10, 12 297 ; fichier 12 541) | registres (zéro, 0x3A8) |

Balayages : au plus 210 par fonction (8C087E68), sous le plafond de 300. Variantes écrites : 24 au plus.

## Points à trancher

1. **8C0CC604** : la forme gagnante porte la copie de `vl` par `f`, pointeur de fonction mort depuis la première
   grille, et déclare `nv` en `long`. Forme ordinaire, même sens (P8.2460 admettait déjà la réutilisation de `p`).
   `w` disparaît. L'unité passe en `@unit` : ligne d'unité complète à intégrer.
2. **P8.2701** : la règle de l'allocateur (conversion vers `fr2` d'abord) vient d'une fonction réduite au
   brouillon ; elle explique les deux `near` flottantes. Aucune forme de source ne donne l'image. Pas de nouvel
   essai sans idée qui allonge la vie du diviseur.
3. **Options du greffon `r3ide`** : aucune bascule d'octet de panneau ne lève une des sept `near`. Ces essais
   passent par la variable `CWPLUG_SET` (hors `@flags`) : rien à verser.

## Écarts aux consignes

- `permute.py` : 14 ou 15 minutes par recherche ; deux recherches (29 ou 30 minutes, sous le plafond) pour
  8C02DF90, 8C10ECC4, 8C21F124, 8C19804C, 8C120550 ; une pour 8C0CC604 et 8C10DB58 ; aucune pour 8C087E68.
  Deux recherches au plus en parallèle. Total : 178 minutes.
- Un `pkill -f` en fin de lot a coupé mon propre shell (motif présent dans sa ligne de commande) ; les recherches
  étaient déjà finies. Aucun autre processus touché.
- Les copies de `mw_compare.py` (affichage par mot) et les scripts d'essai sont restés au brouillon.
- Aucun pragma, aucun `volatile`, aucune option ni compilateur changé dans un fichier, aucune structure ni écriture
  morte ajoutée.

## Contrôles

- `tools/run_proofs.sh` sur les 7 fichiers du lot : 7 attendus, 0 échec, 227 fonctions identiques (dont 8C0CC604).
- `mw_compare.py` sur le fichier de 8C0CC604 : 21/21 ; `match_units.py --unit TObjBoss1MokoHill_SoloM` : 24/24.
  `match_units.py --check` signale seulement `dricas_auth` (antérieur, hors lot).
- `tools/check_proofs_symbols.py` : 0 contradiction. Aucun début de fonction nouveau (même adresse, même taille).
- Écarts remesurés sur les fichiers finaux (copie avec la seule `near` en `@addr`) : 8C02DF90 6, 8C10ECC4 6,
  8C10DB58 6, 8C21F124 6, 8C087E68 8, 8C19804C 8, 8C120550 10 ; conformes au tableau.
- Aucun processus laissé en arrière-plan. Aucun fichier de `symbols/` touché.
- Auto-contrôle : pas de tirage de 20 éléments (aucun nom ni symbole produit) ; les 8 lignes du tableau, la forme
  gagnante et ses deux réductions (12 et 12) ont été remesurées.

## Fichiers modifiés

- `tests/mwshc/units/TObjBoss1MokoHill_SoloM.cpp` : 8C0CC604 en `@addr`, `@unit`, historique gardé.
- Une ligne « Phase 125 » sous chaque autre `near` : `TProtocol.cpp`, `TNpcPlayer.cpp` (deux), `TObjPlayerEnding.cpp`,
  `TWindowSubStatus_8C087974.cpp`, `TWindowSubCustomEquip.cpp`, `TObjNpcBase.cpp`.
- `docs/45-codegen-patterns.md` : P8.2700, P8.2701 et leurs lignes d'index.
- Ce document.
