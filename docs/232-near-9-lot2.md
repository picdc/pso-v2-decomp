# 232 — Lot 2 (phase 128) : `near` du jeu à écart moyen et grand (objets, constructeurs, chargement)

_Chantier de `specs/127-near-9/`, US1, lot 2. Worktree `phase128-2` (base 837a2c34). 15 fichiers, 21 `near`.
2026-12-07._

## Bilan

- **Aucune fonction gagnée.** Les 21 `near` restent. Un seul écart réduit : 8C05F2A0 (`EffSmoke::run_task`),
  66 → 64 octets, par un alias local `Vec3f *d = dirs;` (trouvé par `permute.py --types`, réduit à ce
  changement, sens identique). Les autres écarts sont inchangés (tableau plus bas).
- **Zones `auto_inline off`** : celle de `TObjEneRe7Berura.cpp` (lignes 862-889) est retirée : le fichier
  compile à l'identique (35/35, `near` 8C0D1594 au même octet près, sortie `--diff` identique). Celle de
  `TQuestThread.cpp` (lignes 354-372) est **gardée** : sans elle, le constructeur `TQuestData(TObject *, char *)`
  (8C173050) se déplie dans `quest_script_create` (8C173400), qui passe de 600 à 716 octets (écart 634). Les
  `@addr` du fichier restaient justes (40/40), d'où le verdict « inutile » de la phase 127 ; la `near` en dépend.
- **Constat neuf (P8.2820)** : 8C21BE48 (`TObjDFHorming`). Quand l'adresse de `njSqrt` tombe dans r4, mwshc laisse
  le délai du `jsr @r4` vide et garde `fmov @r0,fr4` avant (forme de l'image). Avec l'adresse en r3, il remplit le
  délai. Essai : un pointeur `Vec3f *c = &center;` déclaré après le test de `difficulty` donne `jsr @r4 ; nop`, le
  bon ordre des quatre copies et le bon réservoir (82 puis 68 octets). La forme n'est pas gardée : prendre
  l'adresse d'un membre fait relire `particles[i]` dans la boucle (l'image ne relit pas). Mais la cause du
  délai vide de P8.162 est confirmée : c'est le registre de l'adresse, pas une forme de l'appel.
- **Cause commune des trois `*_load_assets`** : cherchée, non trouvée. Deux familles distinctes :
  - 8C0D1594 (Berura) et 8C026984 (`player_data_6x70_init`) : délai d'un `bra` d'entrée de boucle laissé vide
    dans l'image (P8.2086) ; 8C0D46F4 (Shinowa) : copie `mov r0,r13` hors du délai du `bt` (P8.1745). Les trois
    sont des créneaux que l'image ne remplit pas. Aucun essai de ce lot ne vide un créneau chez nous (hors
    P8.2820).
  - 8C0CE0CC (Dubchik) : seulement le rang du préservé de la `NodePointTable` (r14 dans l'image, r13 ici).
  - Point commun de Shinowa et Dubchik : `new NodePointTable` (classe à `vptr`, constructeur hors ligne). Essais
    neufs : fabrique inline (4 formes, 663 : l'argument est évalué avant l'allocation), exceptions C++ (octet
    de panneau `EXCEPTIONS`, essai seulement : tout le fichier change, 0/22 justes). Sans effet.
- **`permute.py --types`** (nouveau en phase 127, jamais lancé sur ces fonctions) : 8C129310, 8C0AF604, 8C1B4E78
  et 8C05F2A0 (20 min chacun), 8C21BE48 (deux fois 20 min). Seul 8C05F2A0 en tire quelque chose. Voir le tableau.
- **Patterns** : P8.2820 (nouveau). Plage P8.2820 à P8.2839.

## Méthode

- Mesure : `scratch-2/meas.sh` copie le fichier à côté (`tests/mwshc/units/.sw2_*`, effacé aussitôt), passe la
  `near` en `@addr` et lance `mw_compare.py` sur tout le fichier (autres `@addr` gardées). `var.py` applique des
  remplacements de texte uniques puis mesure. `real.py` filtre `--diff` (décalages du réservoir ignorés).
- Une variante qui fait tomber une autre preuve du fichier est écartée.

## Tableau

| Adresse | Fonction | Avant | Après | Variantes | `permute.py` | Cause |
|---|---|---:|---:|---:|---|---|
| 8C026984 | `player_data_6x70_init` | 198 | 198 | 14 | — | `bra` d'entrée de boucle à délai vide dans l'image (P8.2086) |
| 8C01E920 | ctor `TObjPlayerBase` | 28 | 28 | 0 (relu) | — | temporaire de `scale.y` en r8 (pression) |
| 8C01EF50 | ctor dérivé | 28 | 28 | 0 (relu) | — | idem |
| 8C01F4F0 | ctor dérivé | 28 | 28 | 0 (relu) | — | idem |
| 8C0258B0 | `mkey_lerp_z` | 32 | 32 | 14 | — | `frame` en fr15, destination du `fmul` |
| 8C21BE48 | ctor `TObjDFHorming` | 74 | 74 | ~30 | 2 × 20 min `--types` : 68 (bruit), 134 | délai du `jsr` (P8.2820) ; registres des copies |
| 8C05F2A0 | `TObjEneRe2Flower_EffSmoke::run_task` | 66 | **64** | 47 | 20 + 10 min `--types` : 61 (indice tronqué, rejeté) | registres des bases b28/8d0/8d4 |
| 8C1B4E78 | `TBoss4Type1::add_radar_markers` | 46 | 46 | 0 | 20 min `--types` (10 013 essais) : 46 | registre de `&pos` (r3 contre r11/r5) |
| 8C226054 | `TWindowMessageInfomation` | 43 | 43 | 0 (relu) | `--types` : aucun emplacement | numérotation flottante, ordre du réservoir |
| 8C129310 | `TContainerAncient01` | 41 | 41 | 11 | 20 min `--types` (8 865 essais) : 41 | constantes remontées avant la copie de `pos` |
| 8C0AF604 | `TTecCtrl` | 39 | 39 | 0 | 20 min `--types` (7 698 essais) : 39 | registres |
| 8C105264 | `TRelFileHolder` | 19 | 19 | 0 (relu) | — | rang des préservés (r13/r14) |
| 8C173400 | `quest_script_create` | 15 | 15 | 1 (zone) | — | zone `auto_inline off` nécessaire |
| 8C043774 | `TObjAction` | 14 | 14 | 0 (relu) | — | P8.2720 |
| 8C0475C4 | `TObjAction` | 4 | 4 | 0 (relu) | — | P8.2680 |
| 8C0D1594 | `berura_load_assets` | 740 | 740 | 1 (zone) + 234 balayage | — | délai du `bra` vide dans l'image |
| 8C0D46F4 | `shinowa_load_assets` | 6 | 6 | 1 | — | `mov r0,r13` hors du délai du `bt` |
| 8C0CE0CC | `dubchik_load_assets` | 5 | 5 | 5 | — | NodePointTable en r14 dans l'image |
| 8C087E68 | `TWindowSubStatus` | 8 | 8 | 0 (relu) | — | 60 en r3 contre r4 |
| 8C162400 | `TODoorMachine01` | 173 | 173 | 0 (relu) | — | troisième panneau : ordre du `subc` |

« Relu » : écart lu avec `--diff`, cause nommée, aucune variante neuve (cause déjà épuisée en phases 121 à 127).

## Formes essayées et leur sens

- **DFHorming, forme « 82 »** : `Vec3f *c = &center;` après `if (difficulty == 3) life = 300;`, puis
  `spawn = *p; prev_pos = *p; spawn = *p; *c = *p; float len = njSqrt(1.08f);`. Sens identique (mêmes écritures,
  même ordre que l'image). Elle reproduit `jsr @r4 ; nop`, mais le pointeur sur un membre change l'analyse
  d'alias : `particles[i]` est relu dans la boucle de fin. Non gardée. Les 74 octets actuels viennent d'une copie
  de `spawn` placée après l'appel (sens identique : la valeur est la même, mais l'ordre diffère de l'image).
- **Place de `c`** : avant les copies 82 ; après la première copie 68 (même forme) ; après la deuxième 376 ; après
  la troisième 367 ; affecté entre deux copies 68. Aide inline `vcopy` (4 formes) : 367. `float len;` déclaré en
  tête, `(void)center;`, `life` en locale : 367 à 572.
- **6x70** : vrai constructeur `PlayerData6x70()` à membres construits : même code (198). Non versé : le fichier
  garde la forme de la phase 127 (mêmes octets, moins de lignes).
- **EffSmoke** : 32 combinaisons (copie directe ou accesseur pour `puffs`, `dirs`, `ages` ; ordre ; locale `k`) et
  4 ordres d'instructions de la boucle : 66 au mieux ; accesseur sur `ages` 316 à 325 ; `pos.y` avant `pos.x` 128.
- **TContainerAncient01** : rayon par `->` ou pointeur, `&spheres[0]`, copie par `L3`, par `Vec3f t`, champ par
  champ (173), `y` en locale (41 à 51).
- **Dubchik** : fabrique inline de `NodePointTable` (4 formes) : 663.
- **EffSmoke, forme gardée (64)** : `Vec3f *d = dirs;` puis `d[i].x` dans chacune des deux branches. Sens
  identique (simple alias). Une branche seule : 66 ou 69. Les 61 de `permute.py` demandent `char _t = i;` ou
  `short _t = i;` avant `*dir(_t) = *dir(k);` : indice tronqué au-delà de 127 ou 32 767, sens changé, rejeté.
  `dir(short)`, `dir(char)`, `dir(unsigned short)` en signature : 437 ; `dir(int)` : 64 ; `for (short i…)` : 374 ;
  `short k` : 279. Six autres écritures de la copie de `dir` (locale `long j`, pointeur source ou cible, `(long)i`) :
  64.

## Impasses nommées

- **Exceptions C++** (octet `0x2C` du panneau C/C++ Compiler, par `CWPLUG_SET`, diagnostic seulement) : tous les
  fichiers changent (0/22, 0/36, 0/58). Le jeu n'est pas compilé avec.
- **Octets de panneau** SH CodeGen, Global Optimizer, Project (valeurs 0, 1, 2), sur Berura : aucun ne vide le
  délai du `bra` sans faire tomber d'autres preuves. 234 essais (balayage de script).
- **Types du compteur** de `sub6x70_items_init` : 9 types et constantes, 198 ; `unsigned short` 45 avec `extu.w`.
- **Éléments à constructeur** dans `PlayerData6x70` : `__construct_array` (348 octets).
- **Zone `auto_inline off` de TQuestThread** : nécessaire (voir bilan).

## Dépassements

- 8C21BE48 : 40 min de `permute.py` en deux recherches de 20 min (graines 1284 et 1285, points de départ
  différents) : au-delà des 30 min par fonction. 8C05F2A0 : 30 min (20 + 10), au plafond. Les autres : 20 min au plus. Balayage des panneaux : 234
  (sous 300).
- `tools/run_proofs.sh` sur les 15 fichiers : 0 échec (15/15 conformes).

## Patterns versés

- P8.2820 : délai du `jsr @r4` laissé vide quand l'argument flottant va en `fr4`.

## Auto-contrôle (20 éléments, graine 2026)

Tirage `random.Random(2026).sample` sur les 24 éléments du lot (21 `near`, P8.2820, deux zones, `run_proofs`).
Pour chaque `near` : nouvelle mesure du fichier final et présence de la ligne « Phase 128 » dans son commentaire.

| Élément | Contrôle | Résultat |
|---|---|---|
| 8C01F4F0 | mesure | 28, conforme |
| 8C0AF604 | mesure | 39, conforme |
| 8C0D46F4 | mesure | 6, conforme |
| zone Berura | `--diff` avant et après, 35/35 | identique |
| run_proofs | 15 fichiers | 0 échec |
| 8C1B4E78 | mesure | 46, conforme |
| 8C0CE0CC | mesure | 5, conforme |
| 8C043774 | mesure | 14, conforme |
| 8C0D1594 | mesure | 740, conforme |
| 8C173400 | mesure | 15, conforme |
| 8C0475C4 | mesure | 4, conforme |
| 8C129310 | mesure | 41, conforme |
| 8C087E68 | mesure | 8, conforme |
| 8C162400 | mesure | 173, conforme |
| 8C026984 | mesure | 198, conforme |
| 8C01E920 | mesure | 28, conforme |
| 8C226054 | mesure | 43, conforme |
| 8C01EF50 | mesure | 28, conforme |
| P8.2820 | ligne d'index et section, ancre | présentes |
| zone TQuestThread | sans zone : 716 octets, écart 634 | zone gardée |
