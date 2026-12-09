# 233 — Lot 1 (phase 129) : `near` du jeu à grand écart, par d'autres formes de départ

_Chantier de `specs/128-near-10/`, US1. Sous-agent du lot 1, worktree `phase129-1`. Six fichiers, huit `near`.
2026-12-09._

## Bilan

- **Aucune fonction gagnée**, mais quatre écarts baissent nettement :
  - `TPhotonLine_apply_blast_to_targets` (8C168D64) : **332 → 44** octets.
  - `run_task__12TObjRaderCol` (8C1C47C4) : **114 → 18** octets, taille exacte.
  - `try_place_opposite_side` (8C0E0E2C) : **87 → 35** octets.
  - `fog_entry_animate` (8C121E6C) : **83 → 58** octets.
- **Taille de `fog_entry_animate`** : la forme du fichier est déjà à la bonne taille. L'image fait **1 686** octets
  (`rts` en 8C1224FE, délai en 8C122500, bourrage en 8C122502, fonction suivante en 8C122504). Le chiffre de
  1 682 de la phase 128 venait de l'ancienne forme, 4 octets trop courte. Aucun dépassement de taille à corriger.
- Inchangés : `TObjCMSprCharSelBG_draw_polygon_8C196CA4` (505), `TPhotonLine_spawn_photon_blast` (5), `draw_tail`
  (19), `word_filter_apply` (114).
- **Méthode** : lire l'écart, nommer la cause, écrire une forme de départ qui la vise. Trois des quatre baisses
  viennent de formes écrites à la main d'après l'écart (drapeau, diviseurs en locales, pointeur retiré) ; la
  quatrième (`while`) était connue depuis la phase 106 sans avoir été gardée. `permute.py` lancé depuis ces formes
  n'a rien ajouté (sauf 2 octets non gardés sur 8C168D64).
- **Patterns** : P8.2860, P8.2861, P8.2862 (plage P8.2860 à P8.2879).
- **Preuves** : `tools/run_proofs.sh` sur les six fichiers touchés : 0 échec (voir « Contrôles »).

## Tableau

| Adresse | Fonction | Avant | Après | Cause de l'écart restant | Point de départ qui a servi |
|---|---|---:|---:|---|---|
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | 332 | **44** | drapeau en r6 (`mov #0` dans le délai du `bt.s`) au lieu d'un `mov #0,r0` refait après l'appel | drapeau nul remis à 0 dans le `if (p)` (P8.2860) |
| 8C1C47C4 | `run_task__12TObjRaderCol` | 114 | **18** | ordre des blocs : `bra test` en tête, test en bas | `while (h) return;` (P8.2862) |
| 8C0E0E2C | `try_place_opposite_side` | 87 | **35** | bloc des deux divisions | diviseurs `w`, `h` en locales (P8.2861) |
| 8C121E6C | `fog_entry_animate` | 83 | **58** | `n` et `hi` permutés (r13/r9) ; ordonnancement de la boucle sinus du côté `d > 0` | lecture de l'écart de la boucle de fin du côté `d < 0` |
| 8C196CA4 | `TObjCMSprCharSelBG_draw_polygon_8C196CA4` | 505 | 505 | pile, créneau de `s3.x`, registres de la boucle des textes et du polygone | (pile de l'image + ordre de l'image : voir plus bas) |
| 8C0DF510 | `draw_tail` | 19 | 19 | lecture de `depth` remontée avant le rangement de `p[2].y` | — |
| 8C206E48 | `word_filter_apply` | 114 | 114 | `mask[i]` relu par l'image ; indices de la boucle du masque | — |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 | 5 | r0/r1 permutés | non repris (relu) |

## Par fonction

### 8C168D64 `TPhotonLine_apply_blast_to_targets` : 332 → 44

- **Écart lu** : après `p->receive_attack(…)`, l'image a `mov #0,r0 ; tst r0,r0 ; bt suite` sans test de `p`.
  L'aide `photon_debug` (`r = 0; if (p) r = 0; return r;`) laissait un `tst r10,r10` en plus et décalait tout.
- **Hypothèse** : il faut une jonction de deux chemins qui portent 0, sans test nouveau. Le test `if (p)` existe
  déjà : la jonction peut être la sienne.
- **Forme** : `long r = 0; if (p) { p->receive_attack(…); r = 0; } if (r) { particules }`. 44 octets, taille
  exacte (1 264). L'aide `photon_debug` est retirée.
- **Variantes** : drapeau écrit dans les deux branches (`else r = 0`) : 545 ; `r = 0` avant l'appel dans le `if` :
  80 ; drapeau déclaré avant `p` : 544 ; `if (!p) r = 0; else {…}` : 579 ; `char r` : 366 ; `if (p != 0)`,
  `if (r != 0)` : 44 ; `if (p && r)` : 560 ; drapeau en tête de fonction (avec ou sans `r = 0` avant chaque
  boucle) ou dans l'en-tête du `for` : 1 228 ; `if (r)` dans le `if (p)` : 848 (test replié).
- **Reste** : `r` reçoit r6 et son 0 part dans le délai du `bt.s` du test de `p` ; l'image refait le 0 en r0 après
  l'appel et fait sauter le chemin `p == 0` droit à la fin du tour.
- `permute.py` 12 min (4 773 essais) depuis cette forme : 42, avec une copie `unsigned long *q = b->partners` et
  `short r` dans la seconde boucle. Réduit : les deux sont nécessaires, chacun seul ne donne rien (44 ou 261 ;
  392 avec `long r`). Non gardé (2 octets, forme moins nette ; voir « Points à trancher »).

### 8C1C47C4 `run_task__12TObjRaderCol` : 114 → 18

- **Écart lu** : l'image a `jsr is_hidden ; tst r0,r0 ; bt corps ; bra fin ; nop ; bra fin ; nop`. Le second
  `bra` est mort. Le `switch` du fichier le perd : 184 octets contre 188.
- **Forme** : `while (TObjPlayer_is_hidden(p)) return;` puis le corps. 188 octets, 18 d'écart : même nombre
  d'instructions, blocs dans un autre ordre (`bra test ; nop ; bra fin ; nop ; test: … bf fin`). Mesurée à 18 en
  phases 106 et 111, jamais gardée : elle bat nettement la forme du fichier.
- **Variantes** (23) : `for (; h;) return;`, `while (h) { return; break; }`, `while (h) { return; }` : 18 ;
  `if (h) { return; break; }`, `if (h) return;`, `if/else` avec `return`, `break` ou `goto`, `if (h) ; else`,
  `do { if (!h) break; return; } while (1)`, `for (;;)` avec `break`, `if (h) for (;;) return;`,
  `if (h) do return; while (h);`, `do { if (h) break; … } while (0)`, `while (h) goto fin;` : 118 (180 octets) ;
  `switch` avec `default: return;`, `default: break; break;`, `case 0: break; default: return;`, `goto` vers un
  `case` : 114.
- `permute.py` 5 min depuis la forme `while` (3 000 essais) : 18 ; 10 min depuis `while (h) { return; break; }`
  (5 319 essais) : 18.

### 8C0E0E2C `try_place_opposite_side` : 87 → 35

- **Écart lu** : `0x8000` chargé tôt dans r1 (l'image : r0 après `ftrc`) ; `t.x` lu avant `r * cos` ; rangement
  hors du créneau de `jsr njSin`. Les formes de `t.x = r * c + t.x` (`+=`, opérandes échangés, sur un bloc ou les
  deux : 8 formes) donnent toutes 87 : mwshc les ramène au même code. `float t[2]` : 87.
- **Hypothèse** : la cause est en amont (allocation), pas dans ces lignes. L'ancien résultat « 0 octet avec
  `opt_propagation off` » (phase 107) désigne des locales non propagées.
- **Forme** : `float w = rect_width + 19.0f; float h = rect_height + 13.0f; t.y /= h; t.x /= w;`. Toute la suite
  devient juste ; seul le bloc des divisions diffère (l'image fait chaque division juste après son addition, x
  d'abord). Ordre `t.x` puis `t.y` : 37 ; `h` puis `w` déclarés : 37 ; `t.x = t.x / w` : 37 ; `19.0f + rect_width` :
  37 ; `float w, h` en tête : 37 ; `w` et `h` calculés chacun juste avant sa division : 87 ; `w` seul, `h` seul : 87 ;
  `w = rect_width; t.x /= w + 19.0f` : 43.
- `permute.py` 12 min depuis la forme à 37 (3 001 essais) : 37 ; 12 min depuis la forme à 35 (5 506 essais) : 35.

### 8C121E6C `fog_entry_animate` : 83 → 58

- **Écart lu** : en plus de l'échange `n`/`hi`, la boucle de fin du côté `d < 0` (`for (; left < n; left++)`) :
  l'image relit `s->tables` avant chaque rangement ; le fichier gardait `float *t = s->tables` (gain de la
  phase 122, sur une autre forme).
- **Forme** : pointeur `t` retiré, deux `s->tables[…] = v;`. 58 octets, 1 686 (taille juste). Forme plus simple.
- **Reste** : `n` en r13 (image : r9), `hi` l'inverse ; l'ordonnancement de la boucle sinus du côté `d > 0` (copie de
  `from` prise tôt, `from++` et `done++` avant le rangement, `ang += step` dans le délai).
- **Essais** : `n` déclaré à cinq places (portée de fonction ou de bloc, partagé avec la branche `mode & 2`) : 58 ;
  24 ordres des quatre instructions de la boucle sinus : 58 au mieux (65 à 300) ; `hi` unique au bloc `mode & 4`
  (trois places) : 76 ; `hi` calculé une fois avant le `if` : 489 ; `hi` à six places dans son bloc : 58 à 76 ;
  formes des boucles (`for (j = left; j < n; j++)`, `n > j`, compte à rebours) : 58 ou 309.
- `permute.py` : 5 min depuis la forme à 58 (3 000 essais) : 58 ; 12 min depuis `hi` unique (76) : 69 ; 12 min
  depuis la forme à 58 (autre graine) : 58. 29 min au total.

### 8C196CA4 `TObjCMSprCharSelBG_draw_polygon_8C196CA4` (505, inchangé)

- **Écart lu** : la forme du fichier a la pile fausse (`sz2` en +0, `s3` en +16 ; l'image : `s3` +0, `s1` +8, `s4`
  +16, `s2` +24, `sz3` +32, `p` +40, `d` +48, `sz2` +56, `pos2` +64). Chaque accès à la pile diffère. Après l'appel
  82, l'image fait `pos2.x = e`, puis `a *= 369.0f`, puis `sz2.x = a / 32.0f` ; la forme du fichier fait `a *= 369`
  avant l'appel.
- **Point de départ** : pile de l'image (déclarations `pos2, sz2, d, p, sz3, s2, s4, s1, s3`) et ordre de l'image
  après l'appel 82. Mesure : 1 057 octets (1 616 octets, 4 de trop). Mais l'écart n'est presque qu'un décalage de
  2 octets dû au créneau de `s3.x` (r2 au lieu de r0, P8.2660). Compté en instructions alignées (`difflib`) :
  **106 instructions différentes contre 164** pour la forme du fichier. Restent : `s3.x`, `n`/`i` permutés (r11/r12)
  dans la boucle des textes, l'ordonnancement de la boucle du polygone (copie de `poly[i]`, rangement de `s4`), le
  `fmul` du délai avant `cm_center_class`.
- **Essais** : `s3` déclaré à quatre places (fonction, bloc, juste avant l'usage, en dernier) : 1 057 ; ordre de
  `n`, `color`, `i` (6 ordres) : 1 057 ou 1 059 ; forme du fichier avec l'ordre de l'image après l'appel 82 : 511 ;
  avec `a = a * a * a` avant `n = …` : 523.
- `permute.py` 15 min depuis la pile de l'image (5 813 essais) : 774 (il réordonne les déclarations) ; 12 min depuis
  la forme à 511 (7 302 essais) : 505, pas mieux que le fichier.

### 8C0DF510 `draw_tail` (19, inchangé)

- **Écart lu** : seul l'ordonnancement change : l'image fait le produit, range `p[2].y`, puis lit `depth`. mwshc
  remonte la lecture de `depth` avant le produit. Une lecture après un rangement qui ne bouge pas fait penser à un
  rangement que mwshc croit pouvoir viser `depth`.
- **Essais** : rangement par `pc.p[2].y` (`depth` lu bien après) : 25 (mais `pc.p` relu de la pile) ;
  `((float *)p)[5]` : 257 ; `(p + 2)->y`, `(&p[2])->y`, `*(&p[2].y)`, `float *q = &p[2].y` : 143 ; `Vec2f *q` : 255 ;
  `set_point(&p[2], …)` : 305 ; produit coupé en deux temps (trois places) : 19 à 42 ; `z = depth + 0.04485f` : 153.
- `permute.py` 10 min depuis la forme naturelle (143) : 88 ; 10 min depuis la forme `pc.p` (25) : 25.

### 8C206E48 `word_filter_apply` (114, inchangé)

- **Essais** : deux `if` séparés (le second refait le test du mot) : `mask[i]` est bien relu comme dans l'image,
  mais le test `cmp/eq #32` est refait aussi (175, 344 octets) ; `if` imbriqués, `continue`, `pos + i <= 0` :
  114 ; écriture dans `out` lue depuis `buf` : 119.
- `permute.py` 12 min depuis la forme à deux `if` : 107 avec `pos`, `i`, `k`, `j`, `n` en `unsigned int`
  (`pos >= 0` toujours vrai : sens changé, écarté). `buf[pos + i]` seul : 175 et 181.

### 8C168A54 `TPhotonLine_spawn_photon_blast` (5, inchangé)

- Relu (`b->count` dans r0 chez l'image, r1 ici). Plus de 200 variantes sur dix phases. Non repris.

## Formes acceptées et leur sens

- **8C168D64** : drapeau local `r` toujours nul, remis à 0 dans le `if (p)`, testé après. Le code des particules
  sous `if (r)` est mort comme avant (l'aide `photon_debug` rendait déjà 0). Écriture et test morts, signalés par un
  commentaire (`// drapeau toujours nul : ecriture et test morts (P8.2860)`).
- **8C1C47C4** : `while (h) return;` au lieu de `switch (h) { default: break; case 0: … }`. La boucle sort au
  premier tour : même sens.
- **8C0E0E2C** : diviseurs en locales ; `t.y` divisé avant `t.x` (deux instructions indépendantes). Même sens.
- **8C121E6C** : pointeur local `t = s->tables` retiré (deux relectures de `s->tables`, aucune écriture de
  `s->tables` entre elles). Même sens.
- Aucun pragma, aucun `volatile`, aucune structure locale, aucun cast ajouté, aucun `@flags`, aucun compilateur
  changé.

## Points à trancher

- **8C168D64** : la forme à drapeau mort (44) remplace une aide déjà artificielle (332). Elle est plus courte et
  plus lisible. À confirmer comme forme admise (écriture et test morts signalés).
- **8C168D64** : 42 avec `unsigned long *q = b->partners;` et `short r` dans la seconde boucle seulement. Non gardé.
- **8C1C47C4** : `while (h) return;` est une boucle qui ne boucle pas. Même sens, mais forme peu naturelle.
- **8C196CA4** : la mesure en octets pénalise un décalage de 2 octets. La forme à pile exacte (1 057 octets, 106
  instructions) est plus proche de l'image que celle du fichier (505 octets, 164 instructions). Gardée : la forme du
  fichier (règle : écart de `mw_compare.py`). Forme rangée dans `pso/scratch/p129/lot1/c2.cpp`.

## Impasses nommées

- **Créneau de `s3.x`** (8C196CA4) et lecture de `depth` (8C0DF510) : ordonnancement autour d'un rangement dans
  une locale ; aucune écriture de source ne le change.
- **Registres préservés permutés** : `n`/`hi` (8C121E6C), r0/r1 (8C168A54), `n`/`i` dans la forme à pile exacte de
  8C196CA4.
- **Ordre des blocs d'un test d'appel** (8C1C47C4) : le `bra` mort de l'image ne vient d'aucune forme ; la forme
  `while` a le bon nombre d'instructions dans un autre ordre.
- **Relecture de `mask[i]`** (8C206E48) : obtenue seulement avec un test refait.

## Dépassements de plafond

- **Variantes écrites** : sous 100 par fonction (8C1C47C4 : ~25 ; 8C168D64 : ~15 ; 8C121E6C : ~45 dont 24 par
  script ; 8C0E0E2C : ~25 ; 8C0DF510 : ~15 ; 8C196CA4 : ~20 ; 8C206E48 : 5).
- **`permute.py`** : 8C121E6C : 5 + 12 + 12 = 29 min ; 8C196CA4 : 15 + 12 = 27 min ; 8C0E0E2C : 12 + 12 = 24 min ;
  8C1C47C4 : 5 + 10 = 15 min ; 8C0DF510 : 10 + 10 = 20 min ; 8C168D64 : 12 min ; 8C206E48 : 12 min. Aucun
  dépassement. Plusieurs recherches tournaient en parallèle (`--jobs 2` ou 3).
- **Balayages de script** : 24 ordres (8C121E6C), 12 ordres (8C196CA4) : sous 300.

## Contrôles

- `tools/run_proofs.sh` sur les six fichiers touchés (`TObjCMSprCharSelBG.cpp`, `TPhotonLine.cpp`, `TFogCtrl.cpp`,
  `TWindowFukidasi.cpp`, `gap_8C206CE0.cpp`, `TObjRaderCol.cpp`) : 6 fichiers, 0 échec, 103 fonctions identiques.
  Les deux derniers ne changent que par une ligne de commentaire de phase 129.
- Auto-contrôle : les huit écarts du tableau remesurés à la fin sur les fichiers du worktree (505, 44, 5, 58, 19, 35,
  114, 18) : 8/8 conformes ; les six formes gardées relues contre leur sens (copie, dépendances, drapeau) : 6/6.
- Aucun début de fonction nouveau, `symbols/` non touché.
- Outil de mesure : `pso/scratch/p129/lot1/meas.py FICHIER ADDR SYM [--diff]` (insère l'`@addr` devant la `near`) ;
  `insdiff.py` compte les instructions différentes en alignant les deux listes.
