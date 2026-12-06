# 228 — Lot 2 (phase 124) : 19 `near` du jeu (mwshc), quatrième passage

_Chantier de `specs/123-near-5/`. Sous-agent mwshc du lot 2, worktree `phase124-2` (base 060a5e56). 18 fichiers,
19 `near`. 2026-12-06._

## Bilan

- **Aucune fonction gagnée.** Une `near` baisse : 8C05F2A0 `TObjEneRe2Flower_EffSmoke::run_task`, **102 → 66**
  (forme gardée dans le fichier). Les 18 autres gardent leur écart.
- **Pistes essayées sur toutes** : remontée des locales de bloc (P8.2580), descente des locales de tête dans un
  bloc (inverse, nouveau balayage), niveaux `-O3` et `-O2` (P8.2600), `-cw_inline noauto` (P3.17), puis
  `permute.py` avec la mutation de portée du lot 1 (copie de travail de son `permute.py`, voir § Écarts).
- **Fichiers modifiés** : le corps de la `near` 8C05F2A0 (`TObjEneRe2Flower_EffSmoke.cpp`), et une ligne
  « Phase 124 » sous chacune des 19 `near` (18 fichiers).
- **Aucun pattern nouveau** dans docs/45 : rien n'a été prouvé, et les impasses sont déjà décrites (P8.2580,
  P8.2600, P3.17).

## Tableau

Écart en octets (`tools/mw_compare.py` sur une copie du fichier avec la seule `near` en `@addr`). « Var. » :
formes écrites à la main. « Bal. » : formes produites par script (remontée, descente, niveaux, `noauto`),
comptées à part. « Perm. » : minutes de `permute.py` (`--jobs 2 --iters 1000000 --max-minutes 10`). « Saine » :
« déjà » si le fichier n'a pas d'astuce ; « non » si l'astuce notée est gardée. « Rem. » : remontée P8.2580
(formes mesurées ; 0 = aucune locale de bloc). « Niv. » : écart en `-O3` / `-O2`. Causes : registres, délai,
ordre, constante, autre.

| Adresse | Nom | Écart avant → après | Var. | Bal. | Perm. | Saine | Rem. | Niv. `-O3`/`-O2` | Cause de l'impasse |
|---|---|---|---:|---:|---:|---|---|---|---|
| 8C0475C4 | `TObjAction::reset_all_status` | 4 → 4 | 0 | 4 | 10 | non (lecture morte, P8.2307) | 0 | 17 / 110 | ordre (`mov r4,r1` / `mov.l 0x2EC`) |
| 8C215664 | `TWindowDD_WS_Func::render` | 4 → 4 | 0 | 30 | 10 | déjà | 22 | 4 / 545 | ordre (`mov #0` du compteur et 0xFF000000) |
| 8C0CE0CC | `TObjEneDubchik_load_assets` | 5 → 5 | 0 | 8 | 10 | déjà | 1 | 5 / 637 | registres (NodePointTable r13 contre r14) |
| 8C140734 | `TObjCMLoadPlDataReq::state_request_textures` | 5 → 5 | 0 | 4 | 10 | non (fabrique gardée) | 0 | 5 / 356 | registres (résultat du `new`) |
| 8C02DF90 | `TProtocol::cmd_0E_handler` | 6 → 6 | 0 | 5 | 10 | déjà | 0 | 6 / 206 | registres (`found` r5 contre r6) |
| 8C21F124 | ctor `TObjPlayerEnding` | 6 → 6 | 3 | 4 | 10 | non (`pl`) | 0 | 6 / 281 | ordre (0xB0 chargé avant `pos`) |
| 8C087E68 | `get_internet_time_beats` | 8 → 8 | 0 | 3 | 0 (épuisé) | déjà | 0 | 8 / 8 | registres (60 en r4) |
| 8C120550 | ctor `TObjNpcBase` | 10 → 10 | 0 | 3 | 10 | déjà | 0 | 10 / 327 | ordre (écriture de `use_second_vm`) |
| 8C1188F0 | `LoadPvmFileTls` | 12 → 12 | 0 | 13 | 10 | non (copie `i`) | 1 | 12 / 107 | registres (curseur en r0) |
| 8C043774 | ctor `TObjAction` | 14 → 14 | 0 | 5 | 10 | déjà | 0 | 39 / 501 | ordre (arguments de `__construct_array`) |
| 8C105264 | `load_rel_file` | 19 → 19 | 0 | 6 | 10 | déjà | 0 | 19 / 132 | registres (`h`/`size`) ; `permute.py` : 6 en tronquant `size`, écarté |
| 8C226054 | `TWindowMessageLog::scroll_to_current` | 39 → 39 | 6 | 8 | 10 | déjà | 0 | 43 / 98 | registres et ordre (lignes r6/r1) |
| 8C04B924 | `font_cache_render_glyph` | 41 → 41 | 9 | 17 | 10 | déjà | 0 | 160 / 162 | registres (`g`/`e` r9/r8) ; `permute.py` : 40 sans le cast de `g - 0x20`, écarté |
| 8C129310 | ctor `TContainerAncient01` | 41 → 41 | 0 | 4 | 10 | déjà | 0 | 57 / 243 | ordre (constantes avant la copie) |
| 8C1B4E78 | `TBoss4Type1::add_radar_markers` | 46 → 46 | 0 | 10 | 10 | déjà | 1 | 46 / 437 | registres (copies de `pos`) |
| 8C21BE48 | ctor `TObjDFHorming` | 74 → 74 | 0 | 8 | 10 | déjà | 1 | 74 / 593 | délai (`jsr @r4 ; nop`) |
| 8C05F2A0 | `TObjEneRe2Flower_EffSmoke::run_task` | 102 → **66** | 9 | 10 | 20 | déjà | 7 | 66 / 445 | registres (bases 0xB28/0x8D0/0x8D4) ; forme gardée : copie `k` de `puff_count`, copies de `age` puis de `dir` |
| 8C206E48 | `word_filter_apply` | 114 → 114 | 0 | 14 | 0 | déjà | 0 | 114 / 309 | registres (indices de la double boucle) |
| 8C162400 | `TODoorMachine01::render` | 173 → 173 | 0 | 10 | 0 | déjà | 7 | 253 / 449 | délai (`jsr ; nop` du 3e panneau) |
| **Total** | 19 `near` | **0 gagnée, 1 en baisse** | **27** | **166** | **170** | | **40** | | |

## Pistes nouvelles de ce passage

- **Descente des locales de tête** (`lower.py` du brouillon) : chaque locale de tête est mise dans un bloc `{ }`
  qui couvre ses usages, ou dans le seul bloc qui l'utilise. 69 formes sur 15 fonctions : aucune baisse. Quand
  la portée change quelque chose, c'est en pire (8C1188F0 : 12 → 27 à 54 ; 8C226054 : 67 à 85).
- **Remontée** (`hoist.py`) : une locale à la fois, toutes, puis les paires. 40 formes sur 7 fonctions (les
  autres n'ont pas de locale de bloc) : aucune baisse. 8C215664 : 4 ou 18 (le compteur `i` remonté coûte 14).
- **`-cw_inline noauto`** (P3.17) sur les 18 fichiers : écart égal partout, sauf 8C087E68 (47 : `get_internet_time_frames`
  n'est plus dépliée, alors que l'image la déplie). Non retenu.
- **Niveaux** : `-O3` égal ou pire partout (déjà mesuré en phase 123) ; `-O2` bien pire, sauf 8C087E68 (8).
- **`permute.py` avec les mutations de portée** (version du lot 1) : une baisse, 8C05F2A0 (ci-dessous). Les
  autres résultats changent le sens : 8C105264 à 6 (`size` en `unsigned char`), 8C04B924 à 40 (sans le cast
  `(unsigned short)(g - 0x20)`), 8C05F2A0 à 61 (`i` copié dans un `unsigned short`). Écartés.

## Forme gardée : 8C05F2A0 (102 → 66)

- `permute.py` (essai 2 459, mutations de portée) : copie `long _t = puff_count;` avant les deux copies d'éléments,
  dont l'ordre est échangé (`age_at` puis `dir`). Réduite à la main (7 formes) :
  `long k = puff_count; *age_at(i) = *age_at(k); *dir(i) = *dir(k);`. Même sens : `k` vaut `puff_count` déjà
  décrémenté ; `ages` et `dirs` sont deux tableaux distincts, l'ordre des deux copies est libre.
- Les deux changements sont nécessaires : l'ordre seul donne 164, la copie seule 102. `k` aussi pour la copie
  de `puffs` : 443 ; `k = --puff_count` : 273 ; `k` déclaré en tête (P8.2580) : 66 ; en `-O3` : 66.
- Reste (66) : les bases de tableaux 0xB28, 0x8D0, 0x8D4 sont en r3/r5/r4 ici, r4/r3/r5 dans l'image ; l'image
  relit `puff_count` pour chaque copie. Une seconde recherche de 10 minutes depuis 66 : 61 seulement en
  tronquant `i`.

## Points à trancher

1. **8C05F2A0** : la nouvelle forme vaut 66 aux deux niveaux ; le point 2 du lot 5 de la phase 123 (86 en `-O3`)
   tombe. Forme gardée dans une `near` : copie ordinaire (pas d'astuce à signaler).
2. **Écart de 8C226054** : la note du fichier et `p124-g.txt` disent 39 ; `mw_compare.py` donne 43 (relocations
   vérifiées : l'ordre du pool diffère). `permute.py` mesure 39. À unifier dans la liste des écarts.
3. **8C206E48 et 8C162400** : pas de `permute.py` dans ce passage (écarts de 114 et 173, causes de délai et de
   registres de boucle déjà notées) ; balayages seulement.

## Écarts aux consignes

- `permute.py` : les recherches après les deux premières ont tourné avec une **copie de travail** du
  `permute.py` du lot 1 (`scratch-2/permute-l1.py`, ROOT fixé sur ce worktree), prise en cours de lot, non
  relue en entier. Deux recherches au plus en parallèle.
- 8C140734 et 8C226054 : recherche avec l'ancienne version seulement (lancées avant la copie).
- 8C05F2A0 : deux recherches de 10 minutes (20 minutes, plafond de 10 dépassé) : la seconde part de la forme à 66.
- Un `pkill -f` trop large a coupé mon propre shell une fois (aucun autre processus touché).
- Aucun pragma, aucun `volatile`, aucune option ni compilateur changé dans un fichier, aucune structure ni
  écriture morte ajoutée.

## Contrôles

- `tools/run_proofs.sh` sur les 18 fichiers du lot : 18 attendus, 0 échec, 472 fonctions identiques.
- `tools/check_proofs_symbols.py` : 0 contradiction.
- Écarts remesurés sur les fichiers finaux (19 `near`, toutes) : conformes au tableau (8C226054 : 43 avec
  relocations vérifiées).
- Aucun processus laissé en arrière-plan.
- Pas d'auto-contrôle à 20 éléments : aucun nom ni symbole produit ; les 19 lignes ont été remesurées.
