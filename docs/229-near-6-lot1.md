# 229 — Lot 1 (phase 125) : huit `near` du jeu à 5 octets ou moins, en profondeur

_Chantier de `specs/124-near-6/`, US1. Sous-agent mwshc du lot 1, worktree `phase125-1` (base 4e41f96f). Huit
fichiers, huit `near` (3 à 5 octets). 2026-12-07._

## Bilan

- **Aucune fonction gagnée.** Les huit `near` restent `near`, aux mêmes écarts : 8C19547C (3), 8C0475C4,
  8C124EC4, 8C1D5E64, 8C215664 (4), 8C0CE0CC, 8C140734, 8C168A54 (5). Aucune baisse gardée dans un fichier.
- **Signature commune** (pattern **P8.2680**, observé) : 8C19547C, 8C0475C4, 8C124EC4 et 8C215664 ont le même
  écart. Une instruction indépendante, tirée de l'instruction suivante de la source, passe un cran plus haut que
  dans l'image. Les quatre autres sont des registres conservés ou de travail permutés.
- **Piste nouvelle, fermée** : 283 octets des panneaux du plug-in R3 (`CWPLUG_SET`) par fichier, sur les huit :
  aucune baisse. Les pragmas `opt_*` un à un : aucune baisse ; `#pragma scheduling off` n'existe pas dans mwshc.
- **Forme nouvelle, sans gain** : 8C1D5E64 avec deux pointeurs locaux `u1`/`u2` pour les UV de la première
  boucle, `u1` réutilisé pour `buv` : `buv` passe en r11 comme dans l'image, mais trois autres registres
  tournent (12 octets). 8C140734 avec `l` et `f` en locales et `new` direct : ordre des chargements de l'image,
  registres encore permutés (7 octets).
- **`permute.py`** : 13 recherches, 136 minutes au total, aucune correspondance, aucune baisse (détail au tableau).
- **Pattern** : P8.2680 versé dans docs/45 avec sa ligne d'index. Aucun autre identifiant pris.
- Fichiers modifiés : les huit fichiers du lot (une ligne « Phase 125 » sous chaque `near`), docs/45, ce
  document. `tools/run_proofs.sh` sur les huit : 8/8, 284 fonctions justes (inchangé).

## Méthode

- Copie au brouillon de chaque fichier, la seule `near` passée en `@addr` (script `mk.sh`). Écart lu
  instruction par instruction (`tools/mw_compare.py --diff`). Chaque essai : une forme, une compilation, l'écart
  mesuré sur la `near` et le compte des `@addr` du fichier.
- Hypothèse nommée avant chaque essai (registre, ordre, pool, constante). Les formes déjà notées dans les
  commentaires `// near` et dans docs/208 à docs/228 ne sont pas refaites.
- Deux balayages par script, nouveaux pour ces fonctions : les pragmas `opt_*` un à un autour de la fonction
  (indice seulement, P8.326) et les octets des panneaux du plug-in (`CWPLUG_SET`, ci-dessous).
- `permute.py` (`--jobs 2 --iters 1000000`, graines 1251 à 1257, 2251 à 2254, 3251), deux recherches au plus en
  même temps : d'abord depuis la forme du fichier, puis depuis une forme nouvelle (écart plus grand, autre
  ordre des registres).

## Tableau

Écart en octets (`tools/mw_compare.py`, relogements masqués), la seule `near` en `@addr`. « Var. » : formes
écrites une à une. « Bal. » : compilations par script (pragmas, panneaux, ordres de déclarations). « Perm. » :
minutes de `permute.py` (essais).

| Adresse | Nom | Écart | Var. | Bal. | Perm. (essais) | Cause de l'impasse |
|---|---|---|---:|---:|---|---|
| 8C19547C | `sub6x60_handler` | 3 → 3 | 12 | 307 | 12 + 7 (10 300 + 6 517) | ordre : `add #20,r1` avant la lecture de l'étage (P8.2680) |
| 8C0475C4 | `TObjAction::reset_all_status` | 4 → 4 | 0 | 291 | 12 (5 634) | ordre : `mov r4,r1` avant `mov.l 0x2EC,r0` (P8.2680) |
| 8C124EC4 | ctor `TObjEneBalClawBody` | 4 → 4 | 5 | 291 | 12 (8 748) | ordre : littéral 0x324 avant la lecture de `hp` (P8.2680) |
| 8C1D5E64 | `vt8C2823C4::draw` | 4 → 4 | 22 | 405 | 12 + 12 (12 518 + 13 456) | registres : `buv` r13 contre r11 |
| 8C215664 | `TWindowDD_WS_Func::render` | 4 → 4 | 8 | 291 | 12 + 7 (4 661 + 3 023) | ordre : 0xFF000000 avant `mov #0` du compteur (P8.2680) |
| 8C0CE0CC | `TObjEneDubchik_load_assets` | 5 → 5 | 9 | 291 | 12 (9 315) | registres : `NodePointTable` r13 contre r14 |
| 8C140734 | `TObjCMLoadPlDataReq::state_request_textures` | 5 → 5 | 7 | 303 | 12 + 7 (10 779 + 6 425) | registres : `f` et résultat du `new` permutés (r10/r12) |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 → 5 | 14 | 291 | 12 + 7 (9 774 + 5 749) | registres : `n` et `first` permutés (r0/r1) |

« Bal. » : 283 compilations de panneaux et 8 de pragmas par fonction (24 pour 8C19547C), plus les ordres de
déclarations de 8C1D5E64 (56) et les combinaisons d'accesseurs de 8C140734 (12).

## Par fonction

### 8C19547C `sub6x60_handler` (3)

- **Écart lu** : branche V3. Image : `mov r4,r1 ; mov.b @(4,r1),r0 ; add #20,r1 ; mov.b @r1,r1`. Ici :
  `mov r4,r1 ; add #20,r1 ; mov.b @(4,r4),r0 ; mov.b @r1,r1`. L'image lit l'étage par la copie de `cmd`, avant
  de l'avancer vers la zone.
- **H1** (copie non propagée) : lire étage et zone par un même pointeur local. Vue V3 en bloc, `char *p` avancé
  de 20, `Cmd6x60 *q` avancé d'un, aide inline qui rend la zone et écrit l'étage, aide par références, aide qui
  rend `&area`, structure V3 à champ `ext[4]`, structure à plat avec `area` : **3** partout. Pointeur sur
  l'étage (`p[16]`) : 122.
- **H2** (ordre) : zone lue avant l'étage : 10 ; l'ordre devient celui de la source (pas d'ordonnancement ici).
- **H3** (passe) : chaque pragma `opt_*`, seul, sur la forme du fichier et sur quatre formes de H1 : **3**,
  aucun octet changé. L'`add` remonte même sans propagation des copies.
- `permute.py` : forme du fichier (12 min, 10 300 essais) et forme H2 à 10 (7 min, 6 517) : 3.

### 8C0475C4 `TObjAction::reset_all_status` (4)

- **Écart lu** : `mov r4,r1` (début de l'adresse de `status[4].mult`) passe avant `mov.l 0x2EC,r0`
  (`status[3].frames = 0`). Même famille que 8C19547C.
- Pas de forme nouvelle : 252 ordres d'écritures (phase 121), lectures mortes à 18 places (phase 106),
  pointeurs `pm`/`pm4`, `-O3`/`-O2` déjà faits. Pragmas un à un : 4 au mieux (`opt_common_subs` 110,
  `opt_propagation` 395). Panneaux : 4 au mieux.
- `permute.py` 12 min (5 634 essais) : 4.

### 8C124EC4 constructeur de `TObjEneBalClawBody` (4)

- **Écart lu** : image `mov.w @(r0,r4),r3` (lecture de `hp` pour `prev_hp`) puis `mov.l 0x324,r1` (`center`) ;
  ici l'inverse. En `-O3`, l'ordre de la source revient mais `prev_hp` est rangé avant le littéral (20) : l'image
  est entre les deux niveaux.
- **H1** (P8.2189) : pointeur `q = &pos` pour `move_from`/`destination` et `center` : 430 ; `q` pour `center`
  seul : 4 ; pointeur `d = &center` : 4. `center = move_from` (sens douteux) : 323. Contrôle `-O3` : 20.
- Pragmas un à un : 4 au mieux. Panneaux : 4 au mieux.
- `permute.py` 12 min (8 748 essais) : 4.

### 8C1D5E64 `vt8C2823C4::draw` (4)

- **Écart lu** : `buv` en r13 au lieu de r11. Dans l'image, r11 portait `&icon_uv[1]` (constante sortie de la
  première boucle) et r10 `&icon_uv[2]` ; la seconde boucle met `buv` en r11, son compteur en r10, la borne `k`
  en r12.
- **H1** (partage de registre) : deux pointeurs locaux `u1 = &icon_uv[1]`, `u2 = &icon_uv[2]` avant la première
  boucle, `uv = (i < 9) ? u1 : u2`, puis `u1 = &icon_uv[0]; buv = u1;`. Résultat : `buv` et `u1` en r11 comme
  l'image, mais `u2`, `k` et le compteur tournent (r12/r10/r12 au lieu de r10/r12/r10) : **12**. Sans
  réutilisation : 16 à 20 ; `u1, *u2` déclarés dans l'autre ordre : 15.
- Balayage des places de `u2` et `u1` parmi les déclarations de tête (36 ordres) : 12 au mieux. `k` déclaré à six
  places, compteur `j` propre : 12 à 23. Sélection en `if`/`else`, test inversé : 12 à 335. `buv = icon_uv` :
  4 ; indice `[(i < 9) ? 1 : 2]` : 499.
- Panneaux : 4 au mieux.
- `permute.py` : forme du fichier 12 min (12 518 essais) : 4 ; forme H1 à 12 (12 min, 13 456 essais) : **4**, mais un autre écart :
  `k` déclaré en tête, `u2` affecté avant `u1`, compteur propre à la seconde boucle (déclaré sans valeur). Réduit
  à ces trois changements : `buv`, `k` et les compteurs sont justes ; seuls `u1`/`u2` restent permutés
  (r10/r11). 58 combinaisons autour (ordres de déclaration et d'affectation, `buv` par `u1`, `u2` ou direct,
  place de `k`, compteur) : 4 à 20. Non gardée : même écart, deux locales de plus que la forme du fichier.

### 8C215664 `TWindowDD_WS_Func::render` (4)

- **Écart lu** : image `mov #0,r12 ; mov.l 0xFF000000,r11 ; mov.l 0xFF808080,r9 ; bra ; mov #-1,r10` ; ici le
  littéral 0xFF000000 passe avant `mov #0`. Les trois couleurs sont sorties de la boucle.
- **H1** (variables) : couleurs en locales après ou avant le compteur, la seule 0xFF000000 en locale, compteur
  déclaré avant : 4. **H2** (forme du test) : `if`/`else` réordonné (8), test inversé (26), couleur par défaut
  (237), `!(i != cursor || locked)` : 4.
- Pragmas : 4 au mieux. Panneaux : 4 au mieux.
- `permute.py` : forme du fichier (12 min, 4 661 essais) et forme H1 (7 min, 3 023) : 4.

### 8C0CE0CC `TObjEneDubchik_load_assets` (5)

- **Écart lu** : le résultat du `new NodePointTable` est en r14 dans l'image, r13 ici ; tous les autres `new`
  sont en r13 des deux côtés. Les durées de vie ne se croisent pas.
- **H1** (type) : globale `NodePointTable *` au lieu de `void *`, cast explicite, `*dubchik_motion_points` : 5.
- **H2** (durée de vie) : temporaire `npt` rangé après le `new` suivant : 65 (le second `new` prend r14, le
  premier garde r13) ; après le premier `fill_nodes` : 108 ; rangé tout de suite : 5.
- **H3** (partage avec le compteur de la seconde boucle, r14 dans l'image) : compteur `j` à part : 12 ; `j`
  portant aussi le `new` (cast en `long`, écarté pour le sens) : 12.
- Panneaux : 5 au mieux. `permute.py` 12 min (9 315 essais) : 5.

### 8C140734 `TObjCMLoadPlDataReq::state_request_textures` (5)

- **Écart lu** : premier bloc. Image : liste `l` (+0x50) en r11, drapeaux `f` (+0x40) en r10, résultat du `new`
  en r12. Ici : `l` r11, `f` r12, résultat r10. Dans les deux blocs suivants (accesseurs), le résultat est en
  r12 des deux côtés.
- **H1** (ordre de création) : `l` puis `f` en locales, `new` direct : les chargements suivent l'ordre de l'image
  (l, puis f au délai du `jsr`), mais `l` r12, `f` r11, résultat r10 : 7. `f` puis `l` : 8. `new` direct sans
  locales : 43 (chargements après l'allocation). Résultat déclaré avant `l` et `f` : 7.
- **H2** (accesseurs) : 12 combinaisons (`flags()`, `body()` nouveau, `this->`, fabrique à paramètres
  `(l, f)`) : 5 à 8.
- Panneaux : 5 au mieux. `permute.py` : forme du fichier (12 min, 10 779 essais) et forme H1 à 7 (7 min,
  6 425) : 5.

### 8C168A54 `TPhotonLine_spawn_photon_blast` (5)

- **Écart lu** : image `mov.l @(44,r13),r0` (`n`), `movt r1` (`first`), `add #-1,r0` ; ici `n` en r1 et `first`
  en r0.
- **H1** (forme du booléen) : ternaire, `!(idx == n - 1)`, temporaire `f` rangée après `more` (34) : 5 à 34.
- **H2** (forme de `n - 1`) : `n = count - 1` (6), `--n`, `n -= 1`, `n--` à part : 5 ; déclaration commune
  `idx, n` : 5 ; `n` affecté après `first` : 31.
- **H3** (`d.count`) : `d.count = n` (37), rangé avant `first` (588).
- Panneaux : 5 au mieux. `permute.py` : forme du fichier (12 min, 9 774 essais) et forme H2 à 31 (7 min,
  5 749) : 5.

## Balayage des panneaux du plug-in (`CWPLUG_SET`)

Hypothèse : les huit écarts viennent d'une option du compilateur, pas de la source. Quatre des huit (8C19547C,
8C0475C4, 8C124EC4, 8C215664) ont la même forme : une instruction indépendante de l'instruction suivante de la
source (copie d'adresse, littéral, constante de boucle) passe un cran plus haut que dans l'image. Une autre
option d'ordonnancement pourrait l'expliquer.

- `tools/cw_plugin_host/cwplug.py` applique `CWPLUG_SET="panneau:octet=valeur"` après les options. Pour chaque
  octet des quatre panneaux (« C/C++ Compiler » sauf l'octet du C++, « SH Global Optimizer » sauf le niveau,
  « SH CodeGen », « SH Project »), les valeurs 0, 1 et 2 autres que celle par défaut : 272 compilations par
  fichier, puis les valeurs 3 à 5 des octets 2, 3, 6 et 9 de « SH CodeGen » (11 de plus).
- **Résultat : aucune baisse.** Sept octets seulement changent le code : « C/C++ Compiler » 44, 47 et 50,
  « SH Global Optimizer » 3, « SH CodeGen » 2, 6 et 9. Tous font monter l'écart (de 21 à 825 octets) et font
  tomber d'autres `@addr` du fichier. 54 compilations échouent (octets 4 et 9 du panneau C/C++).
- Les pragmas `opt_*` un à un (8 par fonction) ne rendent rien non plus. `#pragma scheduling off` ne change
  aucun octet : ce pragma n'existe pas dans mwshc (liste de docs/45 §9), l'ordonnanceur reste actif.
- Conclusion : aucune option connue du plug-in R3 ne reproduit cet ordre. L'hypothèse d'un autre build
  (docs/45 §9, « départage de l'ordonnanceur ») reste la seule. Pattern P8.2680 (observé).

## Points à trancher

1. **P8.2680** : quatre `near` (8C19547C, 8C0475C4, 8C124EC4, 8C215664) ont le même écart d'ordonnancement et
   résistent à toutes les formes et options connues. Proposition : ne plus les rouvrir par la source sans un
   autre build du compilateur.
2. **Forme `u1`/`u2` de 8C1D5E64** : 4 octets, comme le fichier, mais seuls `u1`/`u2` y restent permutés (forme
   au brouillon, `8C1D5E64/pb_min.cpp`). Non gardée. Piste la plus proche du lot : à reprendre en premier.
3. **Panneaux** : 7 octets seulement changent le code. La table (`panels.tsv`, brouillon du lot) peut servir à
   d'autres `near`.

## Écarts aux consignes

- **Balayages de script au-delà du plafond de 300** : 8C19547C 307 (283 panneaux, 24 pragmas d'indice),
  8C140734 303 (+12 combinaisons d'accesseurs), 8C1D5E64 405 (+56 ordres de déclarations, +58 combinaisons autour du résultat de `permute.py`). Les ajouts sont venus
  après le balayage des panneaux, chacun pour une hypothèse nommée.
- Aucun pragma, aucun `volatile`, aucune structure à un champ, aucune écriture morte ajoutée. Aucun `@flags` ni
  compilateur changé. Aucun fichier de `symbols/` touché.
- Variantes écrites : 77 en tout, toutes sous le plafond de 100 par fonction. `permute.py` : au plus 24 minutes
  par fonction, deux recherches à la fois.

## Contrôles

- `tools/run_proofs.sh` sur les huit fichiers après l'ajout des lignes « Phase 125 » : 8/8, 284 fonctions
  justes, aucune `@addr` perdue.
- Écarts remesurés sur la forme du fichier (copie, `near` seule en `@addr`) : 3, 4, 4, 4, 4, 5, 5, 5.
- Aucun processus laissé : toutes les recherches finies par `--max-minutes`.
- Auto-contrôle (graine 2026) : 20 mesures tirées au hasard parmi 30 (formes du brouillon, écart attendu du document) puis recompilées : **20/20 conformes**.
