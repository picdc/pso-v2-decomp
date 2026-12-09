# 236 — Constructeurs d'ennemis sans artifice, lot 2 (phase 132)

_Chantier de `specs/131-near-13/`, US2, lot 2. Sous-agent ; l'agent principal intègre. 2026-12-09._

But : une forme identique à l'octet sans lecture morte `(void)x;` pour les constructeurs d'ennemis, en partant des
copies chaînées de P8.2961 (`short t2 = max_tp; short t = t2; tp = t;`), puis `permute.py` depuis la forme sans
artifice. Deux `near` visées : 8C124EC4 (`TObjEneBalClawBody`, 4 octets) et 8C0BFBC8 (`TObjEneNanoDrago`, 38).

Brouillon durable : `../scratch/p132/lot2/` (scripts `scripts/harness.py` et
`conf*.py` : forme saine plus copies chaînées par champ, seules et par paires ; `m.py`, `t.sh`, `dd.py`,
`mkperm2.py`, `runperm.sh` ; mesures `h1.tsv` à `h3.tsv` ; formes rangées dans `formes/` ; fichiers d'origine
`*.orig.cpp`).

## Bilan

| Mesure | Valeur |
|---|---:|
| Constructeurs du lot (`(void)` dans le constructeur ou son `init`) | 13 |
| `near` levée | **1** : 8C124EC4 `TObjEneBalClawBody` → `@addr` (3 lectures mortes → 1) |
| `near` rapprochée | 8C0BFBC8 `TObjEneNanoDrago` : 38 → **27** octets, 2 lectures mortes → 1 |
| Lecture morte retirée dans une `@addr` | 8C0FB908 `TObjEneSlimeTailAttack` : 2 → 1 |
| Artifices retirés en tout | **4** (`(void)tp`, `(void)hp`, `(void)params`, un `(void)parent_slime`) |
| Constructeurs sans aucun artifice identiques à l'octet | 0 |
| `@addr` perdues | 0 |
| `tools/run_proofs.sh` sur les fichiers touchés | 3 fichiers, 0 échec (151 fonctions identiques) |
| `tools/check_proofs_symbols.py` | 0 contradiction |
| Patterns versés | P8.3040 (prouvé), P8.3041 (observé), P8.3042 (observé) |
| `permute.py` | 13 formes saines 9 min sans `--types` (graine 1322), 13 avec `--types` (1323), 3 formes à un artifice 9 min (1324, 1325), NanoDrago 27 avec `--types` (1326) |

Fichiers modifiés : `tests/mwshc/units/TObjEneBalClawClaw.cpp`, `tests/mwshc/units/TObjEneNanoDrago.cpp`,
`tests/mwshc/units/TObjEneSlimeOne.cpp`, `docs/45-codegen-patterns.md` (P8.3040 à P8.3042 et trois lignes
d'index), ce document.

**Ce qui marche.** La copie chaînée d'une valeur lue juste avant le bloc fautif remplace une ou deux lectures
mortes, pas toutes :

- 8C124EC4 : `short h2 = max_hp; short h = h2; hp = h;` remplace `(void)tp;` et `(void)hp;` → **MATCH** avec
  `(void)motion_table;` seul (P8.3040).
- 8C0FB908 : `long v2 = parent_slime->variant_index; long v = v2; long k = slime_tail_model_index[v];` remplace la
  première `(void)parent_slime;` → MATCH, la seconde reste. Trouvé par `permute.py` (42 → 24 sans artifice), réduit à
  la main.
- 8C0BFBC8 : copie de `hp_max` et `long k = entry_param6;` lu avant `entry_param7 = rec->param7;` remplacent
  `(void)params;` (38 → 27).

**Ce qui reste.** Deux blocs communs résistent à toute forme ordinaire essayée :

1. **(A) rangement de `motion_table`** : l'image charge le décalage 0x110 avant de relire `this` de la pile ;
   mwshc fait l'inverse sans `(void)motion_table;` (4 octets dans Gyaranzo, BalClaw, NanoDrago). Copies chaînées de
   la table, de `this`, des arguments de l'appel suivant, ordre `motions`/`motion_table` : sans effet ou pire
   (P8.3001 reste vrai).
2. **(B) bloc `prev_hp = hp; center = pos;`** : l'image charge 0x330 puis 0x324 (`center`) avant de lire `hp` ;
   mwshc charge 0x324 après le rangement de `prev_hp`. La copie chaînée de `prev_hp` rapproche beaucoup
   (Dimedian 681 → 26, NanoDrago 589 → 58), sans passer (P8.3041). Dans BalClaw, c'est la copie de `max_hp` qui le
   règle.

## Tableau par constructeur

« Avant » : artifices de la preuve au début de la phase. « Sans » : écart sans aucun artifice (forme saine).
« Meilleure forme » : meilleure forme mesurée (octets, `tools/mw_compare.py`) ; « perm. » : `permute.py` 9 min
depuis la forme indiquée, sans puis avec `--types`.

| Fichier | Adresse | Artifice avant | Sans | Meilleure forme | Écart | Gardé |
|---|---|---|---:|---|---:|---|
| TObjEneBalClawClaw.cpp | 8C124EC4 (`near` 4) | `(void)motion_table; (void)tp; (void)hp;` | 280 | copie chaînée de `max_hp`, `(void)motion_table` gardé | **MATCH** | **oui** : `@addr` |
| TObjEneBalClawClaw.cpp | 8C124EC4 | id. | 280 | sans artifice : copies de `hp` et `prev_hp` ; perm. 24 / 24 | 24 | non (rangée `formes/bc_sans_artifice_24.cpp`) |
| TObjEneNanoDrago.cpp | 8C0BFBC8 (`near` 38) | `(void)motion_table; (void)params;` | 589 | copie de `hp_max`, `k` avant `entry_param7`, `(void)motion_table` gardé ; perm. 27 | **27** | **oui** (`near` 27, un artifice de moins) |
| TObjEneNanoDrago.cpp | 8C0BFBC8 | id. | 589 | sans artifice : copies de `hp` et `prev_hp`, `k` avant `entry_param7` ; perm. 51 | 47 | non (`formes/nano_sans_artifice_47.cpp`) |
| TObjEneSlimeOne.cpp | 8C0FB908 | 2 × `(void)parent_slime;` | 42 | copie chaînée de `variant_index`, seconde lecture gardée | **MATCH** | **oui** (une lecture de moins) |
| TObjEneSlimeOne.cpp | 8C0FB908 | id. | 42 | sans artifice : copie de `variant_index` ; perm. 24 ; copies de `angle`, `*p`, `striking`, `motion_index`, ordres : 24 à 72 | 24 | non (`formes/tail_sans_artifice_24.cpp`) |
| TObjEneGyaranzo.cpp | 8C108AF0 | `(void)motion_table;` | 4 | copies de `motion_table`, `hit_state`, `hp`, `motions`, `this`, arguments de l'appel : 4 ; `tp`/`prev_hp` : 230 à 401 ; perm. 4 / 4 | 4 | non |
| TBoss1Dragon.cpp | 8C065F80 | `(void)motion_index;` | 24 | copies de `motion_table`, `motion_index`, `variant_params`, de l'indice `bp_stats_slot` ; globales `slot` en tableaux de 5 (P8.3042) ; perm. 24 / 24 | 24 | non |
| TObjEneBeast.cpp | 8C0E54AC | `(void)motion_table; (void)variant_params;` | 51 | une lecture seule : 31 ; copies de `k`, `variant`, `motion_index` : 31 ; `variant_params`/`prev_hp` : 574 à 584 ; perm. 51 | 31 | non |
| TObjEneBm3FlyNest.cpp | 8C057FDC | `(void)pos.y; (void)motion_index;` | 28 | `(void)pos.y` retiré, `center.y` par copie chaînée, `(void)motion_index` gardé ; perm. 16 | 16 | non (`formes/nest_un_artifice_16.cpp`) |
| TObjEneDarkGunner.cpp | 8C0790B4 | `(void)motion_table; (void)motion_index;` | 37 | `(void)motion_table` seul : 6 ; copies de `k`, `variant_params`, `current_hp` : 6 à 37 ; `current_tp`/`prev_hp` : 396 à 404 ; perm. 37 | 6 | non |
| TObjEneDimedian.cpp | 8C0E614C | `(void)motion_table; (void)variant_params;` | 681 | sans artifice, copie chaînée de `prev_hp` : 26 ; `(void)motion_table` gardé + copie : 22 ; perm. 26 et 22 | 22 | non (`formes/dim_*.cpp`) |
| TObjEneMoja.cpp | 8C038448 | `(void)motion_table; (void)motion_index; (void)variant_params;` | 62 | `motion_index` seul retiré : 6 (déjà connu) ; deux retirés : 40 à 58 ; copie de l'indice `entry_param6` : 6 ; perm. 62 | 6 | non |
| TObjEneSaver.cpp | 8C0BC898 | 2 × `(void)motion_index;` | 34 | une seule gardée : 28 ou 34 ; copies de `attack_index`, `step_frames`, `variant`, `entry_param6`, `k` : inchangé ; perm. 34 | 28 | non |
| TObjEneShark.cpp | 8C0371E0 | `(void)motion_table; (void)variant_params;` | 34 | une lecture seule : 442 ; copies : 34 à 671 ; perm. 34 | 34 | non |
| TBoss3VoloptHiraisin.cpp | 8C150810 (`init`) | `(void)motion_table;` | 52 | perm. 40 (`unsigned short`, rejeté), réduit en types signés : `long t = max_tp;` lu avant `prev_hp = current_hp;` (41) ; `--types` 38 (paramètre `short n` rejeté), réduit : `short h = max_hp; drop_rt_index = 46; current_hp = h;` (38) | 38 | non (`formes/volopt_sans_artifice_38.cpp`) |

Les résultats `--types` : voir « permute.py --types » plus bas.

## Méthode

1. Forme saine : lignes `(void)…;` retirées (`harness.py`, paramètre `dele`).
2. Copies chaînées P8.2961 (`T c2 = expr; T c = c2; champ = c;`, type du champ) sur chaque écriture du constructeur
   qui touche le bloc : `motion_table`, `motion_index`, `variant_params`, `hp`, `tp`, `prev_hp`, `center.y`,
   `parent_slime`. Seules, par paires, toutes ensemble (`h1.tsv`).
3. Même balayage en gardant une partie des lectures mortes (`h2.tsv`), puis avec les copies des indices (`k`,
   `variant`, `entry_param6`, `bp_index`, `bp_stats_slot`) (`h3.tsv`).
4. `permute.py` 9 min depuis la meilleure forme sans artifice de chaque constructeur, sans puis avec `--types`, et
   depuis trois formes à un artifice (NanoDrago 27, Dimedian 22, Bm3FlyNest 16).
5. Chaque gagnant réduit au seul changement utile, relu (même sens : copies de valeurs, ordres de champs distincts).

## Hypothèses testées (bloc B, Dimedian)

| Forme | Écart |
|---|---:|
| forme saine | 681 |
| `short h2 = current_hp; short h = h2; prev_hp = h;` (ou trois copies) | 26 |
| une seule copie, `long`, `long` puis `short` | 661 à 681 |
| copie posée après `center = pos;` | 47 |
| copie posée avant `variant_params = …` | 50 |
| `Vec3f *cp = &center;` avant `prev_hp = current_hp;` (avec ou sans copie, ou référence `Vec3f &`) | 39 |
| `Vec3f *cp = &center;` entre les deux | 681 |
| copie de `prev_hp` et pointeur sur `pos` ou `center` | 446 à 449 |
| aides en ligne `hp_value()`, `set_prev_hp(h)`, `save_hp()` | 681 |
| copie chaînée de `variant_params` en plus | 469 |

## Hypothèses testées (bloc A, Gyaranzo)

Copie chaînée de `this` (`s2 = this; s = s2; s->motion_table = …`), de la table, des arguments de
`entity_alloc_collision_spheres` (`spheres`, `1`), de `motions` : 4. `motion_table` rangé avant `motions` : 32. Type
enveloppe à `operator=` pour `motion_table` : refusé par mwshc (classe locale), abandonné (serait un artifice).

## permute.py --types

13 formes saines (ou à copie de la table ci-dessus), 9 min chacune, graine 1323, 4 en parallèle sur une machine
chargée (1 800 à 3 000 essais) : aucun gain sauf `TBoss3VoloptHiraisin` (52 → 38 par un paramètre `short n`
d'`entity_alloc_collision_spheres`, rejeté : la réduction en source ordinaire garde 38 sans lui). Gyaranzo 4,
NanoDrago 51, BalClaw 24, Dragon 24, Beast 51, Bm3FlyNest 28, DarkGunner 37, Dimedian 26, Moja 62, Saver 34,
Shark 34, Tail 42 (la passe sans `--types` y trouvait 24). Depuis la `near` 27 de NanoDrago (graine 1326) : 27.
Résumé complet : `permute_summary.txt` du brouillon.

## Impasses

- Bloc A (rangement de `motion_table`, 4 octets) : sans forme ordinaire, comme en phase 131.
- Bloc B dans les constructeurs de `TObjEnePackBase` (Dimedian, Shark, Beast) et Moja/Saver (pas d'écriture de
  `hp` avant `prev_hp`) : la copie de `prev_hp` rapproche (Dimedian 26) sans passer.
- Ordre des arguments après `TObjMotion_set_motion` (Dragon 24, Saver 28) : aucune copie de valeur ni d'indice n'y
  touche.

## Autres constructeurs à lecture `(void)` (hors `near` des autres fichiers)

Recensés par `grep` sur `tests/mwshc/units/` (constructeurs `__ct__` à `(void)x;`) : les 12 du lot, plus
`TEffFreeze.cpp` 8C178634 (`(void)frozen_entity;`, effet, pas un ennemi) et `TPhotonYoulla.cpp` 8C174C54
(`(void)prev_motion;`, photon de boss, phase 131 : 23 sans elle). Non touchés (hors lot).

## Points à trancher

- **8C124EC4** devient `@addr` : l'unité `TObjEneBalClawClaw` (8C124EC4-8C1290E4, 57 fonctions de
  `symbols/functions.csv`) n'a plus de fonction manquante. L'en-tête reste `// @unit-partial TObjEneBalClawClaw` ;
  à passer en `// @unit` si l'agent principal le juge bon (je n'y ai pas touché). Même cas pour
  `TObjEneNanoDrago` (8C0BFBC8 est la seule fonction manquante de son unité), mais elle reste `near`.
- `TObjEneNanoDrago.cpp` 8C0BFBC8 : la `near` garde `(void)motion_table;` à 27 octets ; sans elle, 47.
- Globales `TBoss1Dragon_bp_*_slot` en tableaux de 5 (P8.3042) : mêmes octets, type plus juste ; non appliqué (hors
  but, aucune lecture retirée).

## Plafonds

- Variantes écrites à la main : au plus ~30 par fonction (Dimedian : 28 formes du bloc B ; NanoDrago ~20 ; Tail 13).
- Balayages de script (`harness.py`) : ~950 compilations en tout, au plus ~150 par fonction (Dimedian, Moja) ;
  sous le plafond de 300 par balayage.
- `permute.py` : 18 min par fonction (9 sans, 9 avec `--types`), 27 pour Dimedian et Bm3FlyNest. **Dépassement** :
  NanoDrago 36 min (forme saine 9 + 9, forme à un artifice 9 + 9), sur une machine chargée (charge ~25 sur 16 cœurs).

## Auto-contrôle

20 mesures tirées au hasard (graine 2026, `scripts/autocheck.py`) parmi 27 (trois preuves du worktree, formes
rangées, formes saines), remesurées à la fin par `m.py` / `tools/mw_compare.py` : **20/20** conformes au tableau
(BalClaw MATCH, NanoDrago 27, Gyaranzo MATCH, formes `bc` 24, `nano` 47, `nest` 16, `volopt` 41, `gy` 4, Dragon
à tableaux MATCH, formes saines nest 28, beast 51 et 31, saver 34, moja 62, dg 37 et 6, nano 589, dragon 24, shark
34, volopt 52). `tools/run_proofs.sh` sur les trois fichiers modifiés : 0 échec (151 fonctions identiques).
`tools/check_proofs_symbols.py` : 0 contradiction. Aucun début de fonction nouveau (8C124EC4 est dans
`symbols/functions.csv`) ; `symbols/` non touché.
