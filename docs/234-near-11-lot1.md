# 234 — Lot 1 (phase 130) : `near` du jeu à grand écart, suite

_Chantier de `specs/129-near-11/`, US1. Sous-agent du lot 1, worktree `phase130-1`. Six fichiers, huit `near`.
2026-12-09._

## Bilan

- **Aucune fonction gagnée, aucun écart baissé.** Les huit écarts restent ceux de la phase 129 (18, 19, 35, 44, 5,
  58, 114, 505).
- **Artifices** : aucune forme ordinaire n'égale `while (h) return;` (8C1C47C4, 18) ni le drapeau mort de P8.2860
  (8C168D64, 44). Les deux restent.
- **Lectures nouvelles** (utiles pour la suite) :
  - 8C1C47C4 : `if (!(p = …) || TObjPlayer_is_hidden(p)) return;` garde `bt corps ; bra fin` sans l'inverser en
    `bf fin` (184 octets, comme le `switch`), alors que `break` ou deux `if` séparés l'inversent (180). Il manque
    toujours le second `bra fin` mort (P8.2900).
  - 8C168D64 : la jonction peut se faire **dans** le `if (p)`. Avec `long r; … receive_attack(…); r = 0; if (p) r = 0;
    if (r) { … }` dans le `if (p)`, le chemin `p == 0` saute droit à la fin du tour et le 0 est refait en r0 après
    l'appel, comme l'image. Seul reste un `tst r10,r10` mort (le test de la jonction). Deux octets en trop par boucle
    décalent tout : 332 mesurés. Forme rangée, non gardée (P8.2901).
  - 8C0E0E2C : avec les divisions simples (`t.x /= rect_width + 19.0f; t.y /= rect_height + 13.0f;`), le bloc des
    divisions est **identique** à l'image (l'écart commence après, en +0xE8). C'est la fin de la fonction qui change :
    la constante `0x8000` prend r1 (r0 dans l'image) et `t.x` prend fr1 (fr0 dans l'image). L'écart vient de
    l'allocation, pas de l'écriture des divisions.
  - 8C0DF510 : l'image calcule `this + 92` (adresse de `depth`) dans r0 avant le rangement de `p[2].y` et lit
    `depth` après. Les formes qui lisent `depth` après le rangement (pointeur, référence, copie, locales de bloc)
    sont toutes ramenées à la forme naturelle (143).
- **Méthode** : P8.2801 (permute.py depuis une autre forme) relancé trois fois depuis des formes nouvelles
  (divisions simples, drapeau dans le `if (p)`, `hi2` partagé) : aucune baisse sous l'écart du fichier.
- **Patterns** : P8.2900, P8.2901 (plage P8.2900 à P8.2919), observés, non prouvés.
- **Preuves** : `tools/run_proofs.sh` sur les six fichiers touchés : voir « Contrôles ».

## Tableau

| Adresse | Fonction | Avant | Après | Cause de l'écart restant | Points de départ essayés |
|---|---|---:|---:|---|---|
| 8C1C47C4 | `run_task__12TObjRaderCol` | 18 | 18 | ordre des blocs ; second `bra fin` mort de l'image | forme `while` ; `\|\|` avec `return` (114) ; `if/else` à corps dans le `else` (118) |
| 8C0DF510 | `draw_tail` | 19 | 19 | lecture de `depth` remontée avant le rangement de `p[2].y` | référence, pointeur, `pc.p`, locales de bloc (24 formes) |
| 8C0E0E2C | `try_place_opposite_side` | 35 | 35 | bloc des divisions ; avec les divisions de l'image, allocation de la fin | divisions simples (87, bloc exact) ; `0x8000` sous 5 formes |
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | 44 | 44 | drapeau en r6 dans le délai du `bt.s` | drapeau dans le `if (p)` (332, structure de l'image) |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 | 5 | r0/r1 permutés (`n`, `movt`) | `d.count = n`, ordres (4) |
| 8C121E6C | `fog_entry_animate` | 58 | 58 | `n` et `hi` permutés (r13/r9), boucle sinus | `hi2`, `from2`, `n` de la fonction ; `len` remonté |
| 8C206E48 | `word_filter_apply` | 114 | 114 | `pos + i` hors de r0, rangement de `buf` avant le test ; `mask[i]` relu | pointeurs sur `buf` ; ordres des quatre sommes (15) |
| 8C196CA4 | `TObjCMSprCharSelBG_draw_polygon_8C196CA4` | 505 | 505 | créneau de `s3.x` (forme à pile exacte) | rangements de `s3` sur la forme c2 (6) |

## Par fonction

### 8C1C47C4 `run_task__12TObjRaderCol` (18, inchangé)

- **Écart lu** : l'image a `tst p ; bt fin ; jsr is_hidden ; tst r0,r0 ; bt corps ; bra fin ; nop ; bra fin ; nop`.
  Le premier `bra` sert (caché : sortie), le second est mort.
- **Hypothèse** : le second `bra` est le saut par-dessus un `else` (vers la fin du `case`, donc `fin`), que mwshc ne
  retire pas.
- **Essais** (35 formes) :
  - `if (h) { return; } else { corps }`, `if (!h) { corps } else return;`, `else goto`, `return; return;`,
    `goto` vers un `break`, `do/while (0)`, `if (h) do return; while (1);`, `goto` vers une étiquette de fin : 118
    (180 octets, `bf fin`).
  - `switch (h)` avec le corps dans `case 0` ou après, `default` en tête ou en fin : 114 (184 octets).
  - `||` : `if (!(p = …) || is_hidden(p)) return;` : **114, 184 octets, `bt corps ; bra fin` gardé** ; avec `break` :
    118 ; avec `{ return; break; }`, `return; return;`, `else { corps }`, `else { corps return; }`, `else {}` : 114 ;
    `while (… || …) return;` : 138 ; `&&` avec le corps dans le `if` : 118.
  - `while (h != 0) return;`, `while (h) { return; }` puis corps en bloc : 18.
- **Conclusion** : aucune forme ordinaire n'atteint 18. `while (h) return;` reste.

### 8C0DF510 `draw_tail` (19, inchangé)

- **Écart lu** : l'image fait `fmul ; fmul ; fadd ; mov r12,r0 ; fmov fr2,@r2 ; add #92,r0 ; fmov @r0,fr4`.
  L'adresse de `depth` est commencée dans r0 avant le rangement et la lecture vient après. Le rangement passe par r2
  (adresse `r15 + 40` faite tôt), parce que r0 est occupé.
- **Essais** (24) : `float *zp = &depth` à trois places, référence `float &z = depth` (deux places), `z` lu après le
  rangement, `yy` puis rangement puis lecture : 143 (mwshc ramène tout à la forme naturelle) ; rangement par
  `pc.p[2].y` avec `z` lu avant : 29 ; par un pointeur `q = p` : 19 ; corps dans un bloc ou dans `if (…) { }` : 19
  ou 143 ; une seule locale (`world`, `pc`, `p`, `col`, `own`) descendue dans un bloc : 19 à 407.
- Pas de `permute.py` (phases 107 à 129 : 16 à 88 depuis ces formes).

### 8C0E0E2C `try_place_opposite_side` (35, inchangé)

- **Écart lu** : l'image fait `t.x /= rect_width + 19.0f` en entier, puis `t.y /= rect_height + 13.0f`, l'adresse de
  `atan2f` chargée dans r1 au milieu. La forme du fichier calcule `w` et `h` d'abord.
- **Constat** : la forme simple (divisions sans locale), et aussi `w` puis sa division puis `h` puis sa division,
  donnent **exactement** le bloc de l'image. L'écart (87) commence après : `0x8000` chargé tôt dans r1 (image : r0
  après `sts fpul`), `t.x` lu dans fr1 avant le produit (image : fr0 après). L'image réutilise r0 et fr0 ; la forme
  simple prend des registres neufs et l'ordonnanceur remonte les lectures.
- **Essais** (24) : `float w, h` en tête puis séquence : 87 ; `t.x /= (w = …)` : 844 ; `w = rect_width; t.x /= w +
  19.0f` : 43 ; copies `x = t.x` : 37 ; `h` puis `w` déclarés, division y puis x : 35 ; `t.y = t.y / h` : 35 ; avec
  les divisions simples : `a += 0x8000`, `0x8000 + a`, appel direct, `long b` : 87 ; `0x8000` dans l'affectation de
  `a` : 236.
- `permute.py` 12 min depuis les divisions simples (6 005 essais) : 87.

### 8C168D64 `TPhotonLine_apply_blast_to_targets` (44, inchangé)

- **Écart lu** : l'image a `mov r0,r10 ; tst r10,r10 ; bt fin_du_tour` puis l'appel, puis `mov #0,r0 ; tst r0,r0 ; bt
  fin_du_tour`. Le chemin `p == 0` ne passe pas par le second test : le test du drapeau est **dans** le `if (p)`.
- **Hypothèse** : mwshc ne replie pas un test après une jonction de deux définitions (P8.2860). Il faut une jonction
  après l'appel, dans le `if (p)`.
- **Essais** (29) :
  - Drapeau seul dans le `if (p)` (`r` de la fonction, du `for`, de la boucle `j`, remis à 0 avant ou après l'appel,
    `goto`, étiquette, `switch` à `default`, `do/while (0)`, `for (r = 0;;)` avec `break`, `if (!p) continue;`,
    `else continue;`) : test replié (848, 1 108 octets).
  - Jonction `r = 0; if (p) r = 0;` après l'appel : **structure de l'image** (saut de `p == 0` vers la fin, 0 refait
    en r0), avec un `tst r10,r10` mort en plus : 332 (1 264 octets, taille juste ; le décalage de 2 octets dans chaque
    boucle compte). `if (e) r = 0;` : 358. `r` initialisé avant l'appel : `r` en r9, confondu avec l'argument 0 (392).
  - `if (p) r = 0; else r = 0;`, `r = p ? 0 : 0;`, `while (r) r = 0;` : 552 ; drapeau remis à 0 en fin de tour (r
    conservé) : 1 233 à 1 239 ; boucles `for (r = 0; r; r = 0)`, `while (r) { …; r = 0; }` : 631.
- `permute.py` 12 min depuis la forme `if (p) r = 0;` (5 359 essais) : 332, aucune baisse.
- **Conclusion** : la forme P8.2860 (44) reste.

### 8C168A54 `TPhotonLine_spawn_photon_blast` (5, inchangé)

- `d.count = n` : 37 ; `more` avant `first` : 34 ; `n = b->count - 1` : 5 ; `!idx` et `n - 1 != idx` : 6.

### 8C121E6C `fog_entry_animate` (58, inchangé)

- **Écart lu** : `n` en r13 et `hi` en r9 dans toute la branche `mode & 4` (l'inverse dans l'image), dès `neg r1,r9`.
  Puis l'ordonnancement de la boucle sinus (`d > 0`).
- **Essais** (9) : la branche `mode & 4` sur `hi2` de la fonction : 76 ; sur `from2` : 96 ; les deux : 96 ; `hi` en
  tête de fonction (avant ou après `hi2`) : 76 ; `n` en tête de fonction : 58 ; `len` remonté (fonction, bloc
  `mode & 4`, en tête ou en fin) : 76.
- `permute.py` 12 min depuis la forme `hi2` (5 591 essais) : 76 → 69 (`len` remonté en tête) ; reporté sur la forme du
  fichier : 76.

### 8C206E48 `word_filter_apply` (114, inchangé)

- **Écart lu** : boucle du masque. L'image calcule `pos + i` dans r0 (`cmp/pl r0`) pendant que l'adresse `buf + i`
  est encore vivante, puis range `buf[i + pos]` dans le délai du `bf.s`. Ici, `buf` est rangé d'abord et `pos + i`
  prend r13. `mask[i]` est relu dans l'image.
- **Essais** (21) : pointeur `q = buf + pos` ou `&buf[pos]` dans le bloc : 172 ; `q = buf + pos` dans le `if` : 175 ;
  `q = buf + i ; q[pos]` : 114 ; les 15 autres ordres de `i + pos` / `pos + i` dans les quatre sommes : 114 à 340.

### 8C196CA4 `TObjCMSprCharSelBG_draw_polygon_8C196CA4` (505, inchangé)

- Forme à pile exacte (c2 de la phase 129, 1 057 octets, 106 instructions) : `s3.y = s3.x`, `s3.x` puis `s3.y`,
  `s3.y` puis `s3.x`, `s3` rempli avant `pos2.x = e + a` (6) : 1 057 ou 1 058. Le rangement de `s3.x` en +0 reste
  `mov #0,r2 ; add r15,r2 ; fmov fr5,@r2` (image : `mov #0,r0 ; fmov fr5,@(r0,r15)`).

## Formes acceptées et leur sens

- Aucune forme nouvelle. Les fichiers ne changent que par une ligne de commentaire de phase 130 sous chaque `near`.

## Formes rangées (non gardées)

Dans `pso/scratch/p130/lot1/` :

- `pl_r0_ifp.cpp` : 8C168D64, drapeau dans le `if (p)` (332, structure de l'image, un `tst` mort de trop).
- `tp_plain_xy.cpp` : 8C0E0E2C, divisions simples (87, bloc des divisions exact).
- `rc_or_return.cpp` : 8C1C47C4, `||` avec `return` (114, `bt ; bra` gardé).
- `fog_use_hi2.cpp` : 8C121E6C, branche `mode & 4` sur `hi2` (76).
- Scripts : `tryv.py FICHIER ADDR SYM VARIANTES.py` (mesure une liste de remplacements), `show.py` (écrit une
  variante et son `--diff`), `meas.py`, `insdiff.py`.

## Points à trancher

- **8C168D64** : la forme P8.2860 (44) garde un drapeau mort ; la forme `if (p) r = 0;` (332) a la structure de
  l'image mais un `tst` mort de plus. Les deux sont des artifices. Garder 44.
- **8C1C47C4** : `while (h) return;` reste la seule forme à 18. Aucune forme ordinaire ne fait mieux que 114.

## Impasses nommées

- **Allocation de la fin de 8C0E0E2C** : avec le bloc des divisions de l'image, la fin prend des registres neufs
  (r1, fr1) au lieu de réutiliser r0 et fr0. Aucune écriture de `0x8000` ni des divisions ne le change.
- **Test de jonction sans code** (8C168D64) : toute jonction dans le `if (p)` coûte un test ; sans jonction, le test
  est replié.
- **Second `bra fin` mort** (8C1C47C4) : aucune forme ne le garde.
- **Lecture de `depth` après le rangement** (8C0DF510) : toute forme est ramenée à la forme naturelle (143).
- **Registres préservés permutés** : `n`/`hi` (8C121E6C), r0/r1 (8C168A54).

## Dépassements de plafond

- **Variantes écrites** (toutes sous 100) : 8C1C47C4 : 35 ; 8C168D64 : 29 ; 8C0DF510 : 24 ; 8C0E0E2C : 24 ;
  8C206E48 : 21 ; 8C121E6C : 9 ; 8C196CA4 : 6 ; 8C168A54 : 4.
- **`permute.py`** : 8C0E0E2C : 12 min ; 8C121E6C : 12 min ; 8C168D64 : 12 min. Aucun dépassement.
- **Balayages de script** : 15 ordres (8C206E48) : sous 300.

## Contrôles

- `tools/run_proofs.sh` sur les six fichiers touchés (`TObjRaderCol.cpp`, `TWindowFukidasi.cpp`, `TPhotonLine.cpp`,
  `TFogCtrl.cpp`, `gap_8C206CE0.cpp`, `TObjCMSprCharSelBG.cpp`) : 6 fichiers, 0 échec, 103 fonctions identiques. Les
  fichiers ne changent que par une ligne de commentaire de phase 130 sous chaque `near`.
- Aucun début de fonction nouveau ; `symbols/` non touché.
- Auto-contrôle : les huit écarts remesurés à la fin sur le worktree (18, 19, 35, 44, 5, 58, 114, 505) : 8/8
  conformes au tableau. Les quatre formes rangées remesurées par `tryv.py` pendant le lot (332, 87, 114, 76).
- Outils : `pso/scratch/p130/lot1/tryv.py` (liste de remplacements mesurés), `show.py`, `meas.py`, `insdiff.py`.
