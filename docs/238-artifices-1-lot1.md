# 238 — Artifices restants du jeu, lot 1 (phase 134)

_Chantier de `specs/133-artifices-1/`, US1, lot 1. Worktree `wt/p134-1`, branche `phase134-1`. Sous-agent ;
l'agent principal intègre. 2026-12-11. Brouillon durable : `../scratch/p134/lot1/`
(`tryfn.py` remplace une définition et mesure, `trysub.py` applique des remplacements et mesure, une `near` est
mesurée comme une `@addr` ; `gen.sh` ; `add45.py`, `idx45.md`, `sec45.md` : ajouts de docs/45 ; `*.orig.cpp` :
fichiers d'origine ; `notes.txt`)._

## Bilan

| Mesure | Valeur |
|---|---:|
| Artifices des `@addr` du lot (début) | **22** (14 lectures mortes, 5 structures à un champ dans 4 fonctions, 1 variable non relue P8.3100, 1 aide P8.3080, 1 ternaire à branches égales) |
| Artifices retirés par une forme ordinaire | **9** dans 9 fonctions : 7 lectures mortes, 1 structure à un champ, la variable non relue de 8C17BAE0 |
| Artifices restants | **13** : 7 lectures mortes, 4 structures à un champ (3 fonctions), 1 aide P8.3080, 1 ternaire |
| Aide signalée P8.3080 ajoutée | 0 (aucune forme P8.3080 nouvelle) |
| `@addr` tombées | **0** ; `near` passées : 0 sur 13 (toutes remesurées, inchangées) |
| `tools/run_proofs.sh` (9 fichiers touchés) | 0 échec |
| `tools/check_proofs_symbols.py` | 0 contradiction |
| Patterns versés | P8.3120 à P8.3123 (prouvés), 4 lignes d'index |

Quatre familles ordinaires retirent les artifices, toutes avec des variables relues :

- **Copie chaînée dans la branche** (P8.3120) : `long a2 = f(…); a = a2;` à la place de `(void)a;` (P8.2122).
- **Tests joints par `||`** (P8.3121) : le second test de sortie rejoint le premier, avec affectation dans la
  condition si la variable est relue ensuite, ou avec le calcul intermédiaire dans une aide en ligne ordinaire.
  Retire 4 `(void)x;` de P8.2045 et une expression sans effet.
- **Locale réutilisée après l'affectation dans la condition** (P8.3122) : retire la variable non relue de
  8C17BAE0 et la lecture morte de 8C11133C.
- **Membre passé directement** (P8.3123) : `&attack` à chaque appel au lieu d'une structure à un champ.

## Tableau par fonction

« Avant » : artifice présent au début de la phase. « Sans » : écart (octets, `tools/mw_compare.py`) sans l'artifice ni
autre changement. « Écart » : écart de la forme gardée. « Var. » : variantes écrites à la main (hors `permute.py`).

| Fichier | Adresse | Artifice avant | Sans | Forme | Écart | Gardé | Var. |
|---|---|---|---:|---|---:|---|---:|
| TBoss4Type1.cpp | 8C1B5074 | `(void)a;` (P8.2122) | 306 | copie chaînée `a2` dans la branche `else` (P8.3120) | MATCH | oui | 4 |
| TCMCharacter.cpp | 8C09B82C | `(void)(n < 0 \|\| load_size > 0x44000);` | 55 | `if (n < 0 \|\| load_size > 0x44000) return;` (P8.3121) | MATCH | oui | 5 |
| TCMCharacter.cpp | 8C09BC58 | `(void)c;` (P8.2045) | 58 | `if (!c \|\| !(v = chara_making_visual)) return;` (P8.3121) | MATCH | oui | 7 |
| TCMCharacter.cpp | 8C09BF70 | ternaire `cell >= 0 ? cell : cell` (P8.2120) | 63 | hors des types de la mission ; non repris | — | non | 0 |
| TItemProUnit.cpp | 8C17BAE0 | `f` affectée dans la condition, non relue (P8.3100) | 5 | `if ((f = s->factor) < factor) { f = factor; s->factor = f; }` (P8.3122) | MATCH | oui | 11 |
| TNpcPlayer.cpp | 8C11133C | `(void)c->attack_b;` (P8.2167) | 42 | `if ((b = c->attack_b) != c->attack_a) …; b = n->combo_step; if (b >= 3) …` (P8.3122) | MATCH | oui | 26 |
| TObjPlayer_8C01E5C0.cpp | 8C02A624 | `(void)p;` (P8.2045) | 92 | `if (!p \|\| !hp_ok(cmd)) return;` (P8.3121) | MATCH | oui | 4 |
| TObjPlayer_8C01E5C0.cpp | 8C02BC00 | `(void)on;` (P8.2045) | 249 | `if (!is_local_player(p) \|\| !battle_scoring_on()) return;`, aide en ligne qui calcule `on` (P8.3121) | MATCH | oui | 24 |
| TObjPlayer_8C01E5C0.cpp | 8C02BD40 | `(void)on;` (P8.2045) | 205 | même forme et même aide (P8.3121) | MATCH | oui | 3 |
| TObjWarpBoss_8C1E7C88.cpp | 8C1EB5B0 | structure à un champ `l.a = &attack` (P8.2340) | 15 | `&attack` passé directement (P8.3123) | MATCH | oui | 6 |
| TObjWarpBoss_8C1E7C88.cpp | 8C1EAADC | `(void)fl;` | 151 | affectation dans la condition (16), `\|\|` (27), aides en ligne (151) | 151 | non (gardé) | 34 |
| TObjWarpBoss_8C1E7C88.cpp | 8C1EBDB4 | `(void)fl;` | 151 | même cause que 8C1EAADC, non reprise à part | — | non (gardé) | 0 |
| TObjAction_8C043774.cpp | 8C048F80 | `(void)s_1CA;` (P8.2167) | 28 | copies, commutations, aides, `dmg = atk.power; dmg = dmg * …` : 28 à 1 904 | 28 | non (gardé) | 31 |
| TObjEneBm3FlyNest.cpp | 8C057FDC | `(void)pos.y;` (P8.2240) | 28 | copies de `pos.y` (9 à 16), `center.y` par aide (14), copies de `model`/`texlist` (13, 28) ; setter de `model` : MATCH, non retenu | 28 | non (gardé) | 26 |
| TObjEneBm3FlyNest.cpp | 8C057FDC | aide `start_motion()` (P8.3080) | 28 | `TObjMotion_set_motion(this, motion_index = 0)`, copies de `motion_index` : 16 à 593 | 16 | non (gardée) | 7 |
| TObjEneBm3FlyNest.cpp | 8C0596F8 | `child_count;` (P8.2021) | 4 | `if` de garde (119), copies, `child_count > i`, `++i`, `this->` : 4 à 10 | 4 | non (gardé) | 7 |
| TObjEnePackBase_8C0E3A94.cpp | 8C0E404C | `(void)q->turn_speed;` (P8.2167) | 26 | `t = q->turn_speed` dans l'argument : MATCH (P8.3100, `t` non relu : non retenu) ; copies, ordres, aides : 21 à 211 | 26 | non (gardé) | 25 |
| TWindowDuelResult.cpp | 8C259A58 | `(void)a->flags;` (P8.2240) | 24 | pointeur d'élément (123), copie chaînée de `a`, locale de la chaîne, `k` réutilisé, `a = t` : 24 | 24 | non (gardé) | 11 |
| TCameraEditor.cpp | 8C0A46F0 | structure à un champ `l.end` (P8.2340) | 18 | 10 formes de boucle, 10 ordres de déclaration, copie chaînée de `end` : 18 à 212 | 18 | non (gardée) | 25 |
| TObjEneDD_ST_8C05C01C.cpp | 8C05C54C (et 8C05C638) | deux structures à un champ dans `entity_valid_pair` (P8.2340) | 9 | `entity_valid`, locales simples (ordres, `alive = valid = 0`), `if` imbriqués : 9 à 96 | 9 | non (gardées) | 21 |
| TObjEneDf2Bringer.cpp | 8C0F491C | structure à un champ `l.p` (P8.2340) | 20 | `p` déclaré à son usage : 10 (registres de `i` et du `new` échangés) ; 18 autres formes : 10 à 441 | 10 | non (gardée) | 23 |

## Décompte par type d'artifice

Artifices des `@addr` des 14 fichiers (les `near` ne comptent pas).

| Type | Avant | Après | Retirés | Forme |
|---|---:|---:|---:|---|
| Lecture morte `(void)x;` ou `x;` | 14 | 7 | 7 | P8.3120 (1), P8.3121 (5), P8.3122 (1) |
| Structure à un champ (P8.2340) | 5 (4 fonctions) | 4 (3 fonctions) | 1 | P8.3123 |
| Variable affectée non relue (P8.3100) | 1 | 0 | 1 | P8.3122 |
| Aide en ligne qui relit le champ (P8.3080) | 1 | 1 | 0 | — |
| Ternaire à branches égales (P8.2120) | 1 | 1 | 0 | non repris (hors mission) |
| Écriture morte `if (0)`, `&x;`, aide constante (P9.946) | 0 | 0 | 0 | — |
| **Total** | **22** | **13** | **9** | |

Les commentaires « écriture morte » de 8C1B5074, 8C09BC58, 8C02BC00 et 8C02BD40 désignaient des `(void)x;` : comptés
comme lectures mortes.

## Méthode

1. Recensement : `grep` des `(void)`, `if (0)`, structures à un champ, `&x;`, aides constantes et commentaires
   « lecture morte », « écriture morte », P8.3100 dans les 14 fichiers ; rattachement de chaque ligne à son `@addr` ou
   à sa `near`. Aucun `&x;`, aucune aide constante (P9.946), aucun `if (0)` dans ces fichiers.
2. Pour chaque artifice : forme saine (artifice retiré), lecture du `--diff`, puis les familles de la mission :
   copie chaînée (P8.3102), locale réutilisée (P8.3101), affectation dans la condition, tests joints, pointeurs à la
   déclaration (P8.3081), aide P8.3080 en dernier.
3. Chaque gagnant est appliqué au fichier et remesuré sur le fichier entier ; `tools/run_proofs.sh` sur les fichiers
   touchés à la fin.
4. `permute.py` lancé en arrière-plan sur les impasses (voir plus bas).

## Ce qui marche

- **8C1B5074** : sans `(void)a;`, mwshc fusionne la copie du tirage à la jonction des branches. La copie chaînée dans la
  branche `else` garde une copie par branche ; `a2` est relu par `a = a2`. Copie après le `if` : 306.
- **8C09BC58, 8C02A624** : les deux tests de sortie se joignent par `||`. Dans 8C09BC58, `v` est affecté dans la
  condition puis relu par la suite de la fonction.
- **8C02BC00, 8C02BD40** : `on` est calculé entre les deux tests. Le calcul passe dans une aide en ligne
  `battle_scoring_on()` (version 2 et règle activée, rend `on`), jointe au premier test. L'aide est partagée par les
  deux fonctions ; elle ne relit aucun champ écrit et ne rend pas une constante : ce n'est ni P8.3080 ni P9.946.
  Avec l'aide mais deux `if` : 249 et 205.
- **8C09B82C** : l'expression sans effet devient un test de garde qui rend la main. Le `cmp/gt` reste dans le délai
  du `rts`, comme dans l'image.
- **8C17BAE0, 8C11133C** : l'affectation dans la condition garde la lecture à sa place (P8.3100) ; la locale reçoit
  ensuite la valeur suivante et elle est relue (`s->factor = f`, `if (b >= 3)`). La première valeur n'est lue que
  par la condition.
- **8C1EB5B0** : `&attack` passé à chaque appel, sans locale ni structure.

## Impasses

- **8C1EAADC, 8C1EBDB4** (`(void)fl;`) : l'image calcule `a + 12` à part (`mov r4,r0 ; add #12,r0 ; mov.l @r0,r0`) ;
  sans la lecture, mwshc plie l'adresse (`mov.l @(12,r4),r0`), 2 octets de moins, pool décalé (151). Formes d'accès
  (`a->flags.has(1)`, `get_flags()`, `AttackFlags *`, cast `char *`, aides à pointeur, copies chaînées de `fl`),
  tests joints par `||` (27, 16 avec `(a = &p->attack)` dans la condition) : la taille juste ne revient pas.
  `permute.py` : 15 par une conversion sans raison de `f_E8` en `signed char` (non retenue).
- **8C048F80** (`(void)s_1CA;`, cas 9) : l'écart (28) est l'allocation du calcul de `atk.power` (registre de
  `amount` et place de `mov #100`), avant la lecture. Le cas 10 a la même source sans lecture morte. Copie de
  `s_1CA` puis `(void)` de la copie : 28 (seule la lecture du champ agit).
- **8C057FDC** (`(void)pos.y;` et `start_motion()`) : l'écart (28) est en tête de fonction (stockage avant `model`).
  Les deux artifices agissent sur le même endroit : sans l'aide mais avec la lecture, 28 aussi. Le setter de `model`
  qui rend le champ (P8.3080, phase 133) passe toujours ; il ne laisse aucune trace dans le code de l'image (`model`
  n'est pas relu) et n'a pas de lien avec `pos.y` : non retenu, faute de raison de code.
- **8C0596F8** (`child_count;`) : le décalage 0x3CC doit être créé avant 0x3D4 (P8.2021). L'image relit
  `child_count` à chaque tour : une copie locale changerait le code.
- **8C0E404C** (`(void)q->turn_speed;`) : seule l'affectation dans l'argument (`t = q->turn_speed`) passe ; `t` ne
  peut pas être relu après l'appel (fin de branche). Non retenu : ce serait une variable non relue de plus.
- **8C259A58** : comme en phase 133 (`a` propagé dans l'argument sans second usage).
- **Structures** 8C0A46F0, 8C05C54C, 8C0F491C : la locale porte une valeur qui change (curseur, pointeur qui
  avance, drapeaux) ; aucune forme sans structure n'a la taille et les registres de l'image.

## `near` des 14 fichiers

Toutes remesurées, toutes inchangées. Une ligne « Phase 134 » ajoutée à chaque bloc.

| Fichier | `near` | Écart | Essais phase 134 |
|---|---|---:|---|
| slime_anim.cpp | 8C1001B8 | 35 | sans `(void)a->obj` : copies de `a->obj`, affectation dans l'argument : 378 à 403 |
| TNpcPlayer.cpp | 8C10DB58 | 6 | sans la structure : `tech` en locale, copie chaînée, `kind` ou `near_` réutilisés : 10 |
| TObjAction_8C043774.cpp | 8C0475C4 | 4 | sans `(void)cur_dfp` : copies de `cur_dfp`, `cur_dfp = cur_dfp + …` : 47 à 90 |
| TBoss4Type1.cpp | 8C1B4E78 | 46 | non reprise |
| TCMCharacter.cpp | 8C09C04C | 35 | non reprise |
| TNpcPlayer.cpp | 8C10ECC4 | 6 | non reprise |
| TObjAction_8C043774.cpp | 8C043774 | 14 | non reprise |
| TObjWarpBoss_8C1E7C88.cpp | 8C1ED4DC | 19 | non reprise |
| TObjPlayer_8C01E5C0.cpp | 8C01E920, 8C01EF50, 8C01F4F0 | 28 chacune | non reprises |
| TObjPlayer_8C01E5C0.cpp | 8C0258B0 | 32 | non reprise |
| TObjPlayer_8C01E5C0.cpp | 8C026984 | 198 | non reprise |

## permute.py

Lancé depuis la forme saine (artifice retiré), `--jobs 2`, sans `--types`. Aucune correspondance.

| Fonction | Départ | Courses | Essais | Meilleur |
|---|---:|---|---:|---|
| 8C1EAADC (`(void)fl`) | 151 | 7 min (3 000 essais) puis 12 min | 7 924 | 15, par `signed char _t = p->f_E8` (conversion sans raison) : non retenu |
| 8C0596F8 (`child_count;`) | 4 | 5 min (3 000) puis 12 min | 11 426 | 4 |
| 8C0A46F0 (structure `l.end`) | 18 | 12 min | 12 059 | 18 |
| 8C0F491C (structure `l.p`, `p` à son usage) | 12 | 12 min | 10 009 | 12 |
| 8C048F80 (`(void)s_1CA`) | 28 | 12 min | 6 047 | 28 |
| 8C05C54C (structures de `entity_valid_pair`, forme `entity_valid`) | 9 | 12 min | 12 304 | 9 |
| 8C057FDC (`(void)pos.y`) | 28 | 12 min | 8 612 | 28 |

Cumul par fonction : 19 minutes au plus (8C1EAADC), sous le plafond de 30.

## Fichiers modifiés

- `tests/mwshc/units/` : `TBoss4Type1.cpp`, `TCMCharacter.cpp`, `TItemProUnit.cpp`, `TNpcPlayer.cpp`,
  `TObjPlayer_8C01E5C0.cpp`, `TObjWarpBoss_8C1E7C88.cpp` (formes nouvelles et lignes « Phase 134 ») ;
  `slime_anim.cpp`, `TObjAction_8C043774.cpp` (lignes « Phase 134 » des `near` seulement).
- `docs/45-codegen-patterns.md` : P8.3120 à P8.3123 et 4 lignes d'index (plage du lot seulement).
- `docs/238-artifices-1-lot1.md` (ce document).
- Aucun fichier de `symbols/`, aucun outil. Aucun début de fonction nouveau.

## Points à trancher

- **8C17BAE0 et 8C11133C** : la première valeur de la locale n'est lue que par la condition (valeur de l'affectation),
  la locale est relue ensuite pour la valeur suivante. Je la compte comme forme ordinaire (toutes les variables sont
  relues). À confirmer.
- **`battle_scoring_on()`** (8C02BC00, 8C02BD40) : aide en ligne ordinaire, non signalée comme artifice (elle calcule
  une valeur des globales et la rend). À confirmer.
- **8C0E404C** : la forme P8.3100 (`t = q->turn_speed` dans l'argument) passe ; je ne l'ai pas posée pour ne pas
  remplacer une lecture morte par une variable non relue. À trancher.
- **8C057FDC** : setter de `model` (MATCH) non retenu, sans raison de code.
- **8C09BF70** (ternaire à branches égales) : artifice hors de la liste de la mission, non repris.

## Plafonds

- Variantes écrites à la main : 34 au plus par fonction (8C1EAADC) ; colonne « Var. » du tableau. Total ~310 (près de 300 sur les `@addr`, 12 sur les `near`).
- Balayages de script : ordres de déclaration de 8C0A46F0 (10) et 8C0F491C (10) ; aucun au-delà de 300.
- `permute.py` : 12 minutes au plus par course ; cumul par fonction sous 30 minutes (voir la section
  `permute.py`). Aucun dépassement.
- Piège noté : un bloc vide en fin de fichier de variantes (`----` final) mesurait la forme d'origine et donnait un
  faux MATCH (8C048F80) ; `trysub.py` ignore désormais les blocs vides. Les formes retenues ont toutes été
  remesurées sur le fichier entier.

## Auto-contrôle

20 éléments tirés au hasard (graine 2026, `autocheck.py` du brouillon) parmi 32 mesures : les 19 `@addr` du tableau
(formes gardées) et les 13 `near` (écarts). Remesurés sur le worktree avec `tools/mw_compare.py` : **20/20
conformes** (8C02BD40, 8C1EBDB4, 8C0A46F0, 8C17BAE0, 8C05C54C, 8C0596F8, 8C0F491C, 8C259A58, 8C0E404C, 8C1B5074,
8C1EAADC, 8C09B82C MATCH ; `near` 8C01F4F0 28, 8C1B4E78 46, 8C026984 198, 8C1001B8 35, 8C043774 14, 8C10ECC4 6,
8C0475C4 4, 8C09C04C 35). `tools/run_proofs.sh` sur les 14 fichiers : 14/14, 0 échec, 1 012 fonctions identiques.
`tools/check_proofs_symbols.py` : 0 contradiction.
