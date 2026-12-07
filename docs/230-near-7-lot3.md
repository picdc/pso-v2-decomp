# 230 — `near` SHC à écart moyen, lot 3 : grands entiers, X.509, DES (phase 126)

_Chantier de `specs/125-near-7/`, US1, lot 3. Sous-agent SHC ; l'agent principal intègre. 2026-12-07._

Cibles : 15 `near` SHC de 12 à 97 octets (`t3.txt`) dans 9 fichiers (`lot3.txt`) : `dricas_bn_sub.c`,
`dricas_x509_verify.c`, `dricas_x509.c`, `dricas_bn_mul.c`, `dricas_des.c`, `dricas_bn_add.c`,
`dricas_bn_shift.c`, `dricas_bn_dword.c`, `dricas_bn_div.c`.

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **2** : 8C2300D4 `ssl_bn_sub_word` (12 → MATCH, `dricas_bn_sub.c` 2/2, unité complète) ; 8C22FD9C `ssl_bn_mul` (27 → MATCH, `dricas_bn_mul.c` 1/2) |
| `near` en baisse | 1 : 8C22FE70 `ssl_bn_mul_word` 16 → 9 (pool commun avec `ssl_bn_mul`) |
| Preuves perdues | 0 (`tools/run_proofs.sh` sur les 9 fichiers, voir l'auto-contrôle) |
| Recherches `permute.py` (`--jobs 2`, deux au plus en même temps) | 11 recherches, ~110 min en tout (aucune fonction au-delà de 30 min) : `ssl_bn_sub_word` quelques secondes (12601), `ssl_verify_cert_chain` 15 (12602), `asn1_time_to_seconds` 15 (12603), `ssl_bn_mul` 10 + 5 (12604, 12607), `mp_add_word` 3 (12605), `ssl_bn_lshift` 10 (12606), `ssl_bn_mul_word` 3 + 7 (12608, 12609), `mp_add` 7 (12610), `ssl_word_mul` 11 (12611), `ssl_dw_div_word` 11 (12612) |
| Variantes écrites (main et petits scripts) | ~350 écrites ; ~500 de balayage par script (au plus ~240 par fonction : `ssl_bn_mul_word`) |
| Patterns versés | P9.1340 et P9.1341 (prouvés) |
| Début de fonction nouveau | aucun (8C2300D4 et 8C22FD9C figurent déjà dans `functions.csv` ; la note « absente de functions.csv » de `ssl_bn_sub_word` était périmée) |

## Méthode

- Mesure : chaque `near` passée en `@addr` dans une copie de brouillon, `mw_compare.py`.
- Lecture alignée : copie de brouillon de `mw_compare.py` avec `objdump -z`. Sans `-z`, objdump résume les
  mots nuls des pools relogés par `...` et la colonne de l'image se décale (trompeur pour
  `asn1_time_to_seconds` : l'écart semblait courir sur 300 octets ; il est en fait en trois endroits).
  Rappel : dans `--diff`, la colonne de gauche est la compilation, celle de droite l'image.
- Hypothèse nommée, essai ciblé, puis petits balayages (ordres d'instructions, déclarations) ; `permute.py`
  depuis une forme de départ nouvelle quand il y en a une.
- Diagnostic de P9.1320 repris (constante remplacée dans un essai jetable) pour `ssl_bn_lshift` et
  `ssl_des3_cbc_cipher`.

## Gains

### 8C2300D4 `ssl_bn_sub_word` (12 → MATCH)

- Écart lu : prologue seulement. Image : `mov #72,r0 ; mov #1,r1 ; mov.l @r14,r4 (a->d) ; mov r5,r7 (w) ;
  mov.l lit,r10 (adresse hissée de ssl_bn_fix_top) ; mov #0,r13 (i)`. Forme gardée : `1, 72, adresse, 0,
  a->d, w`. Le corps de boucle et la fin étaient justes.
- Hypothèse 1 (ordre des initialisations, clause du `for`) : 14 variantes. `i = 0` doit rester seul dans
  l'initialisation du `for` : `for (i = 0, p = a->d, c = w; ...)`, `i = 0` avant le `for`, `c = w` après
  `p = a->d` changent la forme de la boucle (74 à 76 octets). Comparaisons `72 > i`, `++i` : 12.
- Hypothèse 2 (corps : `c = 1` avant le test, `*p = y = x - c`, `p++` avant le test, `continue`) :
  6 variantes, prologue inchangé (30 à 68).
- Hypothèse 3 (forme de boucle : `do`/`while`, `for (;;)` avec `if (++i >= 72) break`, `goto`, compte à
  rebours) : 7 variantes, 15 à 61.
- Hypothèse 4 (le pointeur d'induction vient de la réduction de SHC, pas d'un curseur source ; voisine de
  P9.1300) : `x = a->d[i]; ... a->d[i] = y;` sans `p`. **MATCH**, 80 octets, 2/2 dans le fichier. SHC réduit
  l'indice (`add #4,r4`, `a->d` lu une fois) et place ce pointeur avant les invariants hissés. Un curseur
  local indexé (`p = a->d; p[i]`) donne 78 octets ; avec le paramètre `w` modifié, 78.
- Même sens : `a->d` n'est écrit nulle part dans la boucle ; l'appel est suivi du `return`.
- Pattern : P9.1340. L'unité `dricas_bn_sub.c` est complète (`@unit`).
- Essai sur les sœurs (`mp_add_word`, `ssl_bn_div_word`, `ssl_bn_lshift`) : indexation pire (88, 110 et
  150 octets) ; leur écart n'est pas un ordre de prologue.

### 8C22FD9C `ssl_bn_mul` (27 → MATCH)

- Écart lu : même taille (212). L'image copie `bn` dans une case de pile (@16), relue à la fin pour
  `ssl_bn_fix_len` ; elle hisse `ssl_dw_add` dans r8 ; compteur de la boucle interne dans r11, `w` dans r12 ;
  avant `ssl_dw_add`, elle charge `c` (@0) et `rp[1]` dans r5 et r4 puis les empile. La forme gardée (phase 119 :
  `&n;`, `register rp`, copie `wc` de `w`) hissait `ssl_word_mul` dans r8.
- Hypothèse 1 (la copie de longueur ne sert qu'à la fin) : `n = bn;` en tête, `j = bn;` dans la boucle,
  `ssl_bn_fix_len(rlen, r0, n + n0)`, sans `&n` ni `register`. 18 variantes (place de `n = bn`, `j = n` ou
  `j = bn`, ordre de la somme) : `j = bn` et `n + n0` : **18 octets**, `ssl_dw_add` dans r8 comme l'image ;
  `j = n` : 180 (n en registre). Reste : registres de la boucle et ordre des empilements.
- Hypothèse 2 (copie `wc` de `w` juste avant `ssl_word_mul`, reprise de la phase 119) : 15 octets. 80 ordres de
  la tête de boucle (19 à 60), `register` sur `rp`, `bp`, `w`, `j`, `wc`, ordres des déclarations, `for` : 15 au
  mieux.
- Hypothèse 3 (les deux arguments de pile sont lus avant les empilements : temporaires) : `x = rp[1]; cc = c;`
  avant `ssl_dw_add(&c, &lo, th, tl, x, cc)` : 13 octets avec `wc`, **MATCH sans `wc`**. Sans `cc` : 14.
  L'ordre de `x` et `cc` est indifférent ; `w` en `long` ou `unsigned long` : MATCH.
- Même sens : `x` et `cc` sont lus une fois, avant l'appel qui écrit `c` ; `n` vaut `bn` (jamais modifié).
- `permute.py` lancé depuis la forme à 15 (graine 12607, 25 min prévues) : 15 après 5 min, arrêtée au MATCH.
  Une première recherche depuis la forme gardée (graine 12604, 10 min, 3 802 tours) : 27.
- Pattern : P9.1341. `dricas_bn_mul.c` : 1/2 (`@unit-partial` mis à jour).

## Écart réduit

### 8C22FE70 `ssl_bn_mul_word` (16 → 9)

- Écart lu : le pool est commun avec `ssl_bn_mul` (P9.1240). Avec la forme nouvelle de `ssl_bn_mul`, l'ordre des
  cases du pool revient à celui de l'image : 10 octets sans toucher `ssl_bn_mul_word`.
- Balayage des 120 ordres de la tête (`len`, `rp`, `lo`, `i`, `hi`) : `len = an + 1; rp = r; lo = 0; i = an;
  hi = 0;` donne 9. Forme sans `r0` ni `rr` : 14 au mieux (120 ordres).
- Reste : `ssl_word_mul` et `ssl_dw_add` hissés dans r9 et r10, échangés (image r10 et r9), et l'ordre de deux
  instructions de tête. Les temporaires de P9.1341 (`x = *a++`, copies de `hi`/`lo`, `z = 0`, `ww = w`) : 20 à
  148. Ordre des déclarations, `0UL`, `i-- > 0`, `c = hi` en fin de tour : 9 à 93.
  `permute.py` : 3 min depuis la forme à 9 (graine 12608) puis 7 min avec `ssl_bn_mul` prouvée (graine 12609,
  3 522 tours, 7 205 essais) : 9, plateau, arrêtée.


## Impasses (par fonction)

| Adresse | Fonction | Écart | Variantes | `permute.py` | Cause lue |
|---|---|---:|---:|---|---|
| 8C231CA0 | `ssl_verify_cert_chain` | 13 | 14 | 15 min (12602) | adresses hissées échangées (r9/r12), deux arguments de `waveMail_memcpy` |
| 8C23024E | `asn1_time_to_seconds` | 14 | 27 | 15 min (12603) | cases de pile (P9.1026), registres et pool de 365/366 |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 | 19 | — | ordre `ctx->iv` / 0x80 au 2e appel ; mise en commun de clé (r8) |
| 8C22F530 | `mp_add_word` | 22 | 15 | 3 min (12605), forme invalide | `w` et compteur échangés (r14/r0) |
| 8C22FF40 | `ssl_bn_lshift` | 24 | 33 | 10 min (12606) | SHC hisse la constante de boucle ; l'image la refait |
| 8C230D30 | `x509_parse_algorithm_id` | 24 | 25 | — | ordre des cases (n en tête, P9.1026) |
| 8C22F498 | `mp_add` | 26 | 19 | 7 min (12610), plateau | registres de la seconde boucle (toiles découpées) |
| 8C2308E8 | `asn1_get_utctime` | 31 | 23 | — | `t.len` gardé dans r5 à travers le test |
| 8C22F966 | `ssl_word_mul` | 37 | 39 | 11 min (12611), plateau | allocation de `bh`/`ah`, `v` en pile |
| 8C22F9BC | `ssl_dw_div_word` | 40 | 11 | 11 min (12612), plateau | `ch`/`cl` et cases `mh`/`ml` échangés |
| 8C22F7D8 | `ssl_bn_div_word` | 50 | 12 (+40 balayées) | — | `p` en pile, `qp` en r8 (l'inverse ici) |
| 8C230052 | `ssl_bn_rshift` | 97 | 9 | — | P9.123 : `a->d`, `r->d` relus à chaque tour |

### Détail

- **`ssl_verify_cert_chain`** (13) : seules les adresses hissées d'`asn1_skip_tlv` et de
  `x509_parse_certificate` sont échangées (image r12 et r9, ici r9 et r12), plus l'ordre de deux arguments
  de `waveMail_memcpy`. `register` retiré de `len`, de `r`, des deux, ajouté sur `n` ou `p` : 21 à 176.
  Après P9.1341, temporaires pour les arguments de `waveMail_memcpy` (`d = &prev`, taille dans `sz`, sans `c`,
  `c = cert` plus tôt) : 13 à 318 ; la taille en temporaire laisse les mêmes 13 octets. `permute.py` 15 min
  (graine 12602, 13 230 essais) : 13.
- **`asn1_time_to_seconds`** (14) : deux causes, lues avec `objdump -z`. (1) Cases de pile de `mon`, `day`,
  `hour` (image @4 @8 @12, ici @8 @12 @4 ; P9.1026). (2) 365 et 366 : registres (r12/r13) et cases du pool
  échangés. Le test bissextile inversé (`if (!leap) days += 365; else days += 366;`) remet les registres mais
  pas le pool, et change le sens des sauts (14). Ternaire (131), `goto`, `else if`, `days = days + 366`
  (490), types de `days`, suffixes `U`/`L` (sans effet), variable du fuseau horaire (`mon` remplacée par
  neuf autres noms : sans effet, SHC découpe les toiles). `permute.py` 15 min (graine 12603, 9 741 essais) : 14.
- **`ssl_des3_cbc_cipher`** (16) : au 2e appel seulement, l'image calcule `ctx->iv` et l'empile avant de
  charger 0x80 dans le même r3 ; au 3e appel (0x100) les deux formes s'accordent. Sept écritures de la clé
  ou de l'IV (`&ctx->ks[1][0]`, `ctx->ks[0] + 32`, casts, `*(ctx->ks + 1)`, `&ctx->iv[0]`) : repliées, 16.
  Résultat testé dans la condition, clé ou IV dans une locale : 16 à 18. Après P9.1341, clé et IV du 2e appel
  dans des temporaires (deux ordres, seuls ou ensemble, `len` copiée) : 22 à 28. Diagnostic : la même clé passée deux
  fois est mise en commun dans r8 (registre sauvé) ; 0x180, utilisé sept fois, ne l'est jamais. Non résolu.
- **`mp_add_word`** (22) : l'image lit `w` (pile) avant `*ap` et garde la somme dans r14, le compteur dans r0.
  Forme de `mp_add` pour le premier mot (x, s, retenue 0) : 48 ; sans `register` : taille 80 ; indices : 88 ;
  copie `x = w` ou `carry = w` avant la lecture : 73. `permute.py` 3 min (graine 12605) : 11 octets en lisant
  `y` avant de l'écrire et par un cast `(unsigned short)alen` ; rejeté, et recherche arrêtée (la file ne
  gardait que des descendants de cette forme). La partie valide (copie `s = w` pour la retenue) : 22.
- **`ssl_bn_lshift`** (24) : l'image ne garde pas 0 en registre dans la boucle (`mov #0,r7` refait) ; elle
  met `z` dans r13 (le registre de `words` puis du zéro de la première boucle) et `p` dans r6. Diagnostic :
  la constante de la boucle remplacée par 5 est hissée elle aussi dans un registre sauvé (r13) ; le zéro de
  la première boucle remplacé par 5 ne change rien à ce choix. SHC 5.1r13 hisse donc toute constante de cette
  boucle ; l'image non. 33 variantes : indexation de la première boucle (150), type de `z` (char, short :
  134 ; unsigned long : 24), `c = 0` avant le test (57), `!z`, `0UL`, `register` sur `z` avec `q`, `rb`,
  `bits`, `i`, `words`, `c` (27 à 53), test `bits == 0` sans `z` (replié : 122), séparation des curseurs.
  `permute.py` 10 min (graine 12606, 5 308 tours) : 24.
- **`x509_parse_algorithm_id`** (24) : la case de 4 octets en trop est la copie de `t.len` pour
  `waveMail_memcmp`. Dans l'image, c'est la case de `n` (@8), écrite dans le créneau du `bf.s` et relue
  aussitôt : `(n = t.len) == 13 && waveMail_memcmp(..., n)`. Cette forme rend le cadre de 44 et tout le code de
  l'image, mais SHC place alors `n` en tête du cadre (n @0, rem @4, cur @8 ; image rem @0, cur @4, n @8) :
  201 octets. Six ordres de déclarations : sans effet. `&rem; &cur;` morts : repliés. `n` au seul premier test,
  `rem` passé directement : pires. Sans `&n`, `n` est découpée et va en registre (216). Aide en ligne
  `#pragma inline` pour le test d'OID : 255 à 283.
- **`mp_add`** (26) : seconde boucle, l'image garde `y` dans r13 (comme la première), la somme dans r12 (le
  registre de `sp`) et le compteur dans r7 ; registres sauvés r8 r9 r11 r12 r13 r14 (r10 sauté). Treize corps
  de la seconde boucle (`yy`, `x`, `s` pour la somme ; `ns`, `x`, `s` comme compteur) : 26 ou pire (les noms
  sont découpés en toiles ; `ns` comme compteur : 95). `permute.py` 7 min (graine 12610, 4 055 tours, 6 988 essais) :
  26, plateau, arrêtée.
- **`asn1_get_utctime`** (31) : l'image charge `t.len` une fois dans r5 pour le test et l'appel. Les retours
  anticipés avec `if ((r = ...) != 0) { out: return r; } return 0;` donnent l'ordre exact des blocs (37,
  `t.len` relu). Une locale (`n`, ou `max` réutilisé) passe en pile (78 à 82) : SHC ne garde pas une variable
  vivante jusqu'à un appel dans r1 à r7. Ternaire (58), `return` direct de l'appel (68), aide en ligne (84 à
  92) ; `if` combiné avec l'appel dans le bloc (34), ternaire sur la longueur (57) ; options de diagnostic
  `-goptimize`, `-speed` (essai jetable, `@flags` inchangés) : pires. Non résolu.
- **`ssl_word_mul`** (37) : l'image garde `bh` et `ah` dans r13 et r12 et range `v` en pile. La forme
  naturelle (quatre extractions puis quatre produits) est réordonnée de même par SHC (53) ; les 24 ordres des
  quatre extractions donnent 48 à 76 : l'ordre de première apparition change l'allocation, sans atteindre 37.
  `permute.py` 11 min (graine 12611, 15 124 essais) : 37 du début à la fin, arrêtée.
- **`ssl_dw_div_word`** (40) : `ch` et `cl` échangés (image r11 et r10), cases de `mh` et `ml` échangées
  (image `mh` @0). Ordres des déclarations et des affectations, `mh += ...`, `x = ml < p` à part : 40 ou pire.
  `permute.py` 11 min (graine 12612, 15 069 essais) : 40 du début à la fin, arrêtée.
- **`ssl_bn_div_word`** (50) : l'image calcule `p = a->d + i` avant `qp`, range `p` en pile et garde `qp` dans
  r8 ; elle évalue `*p--` avant d'empiler `w`. `x = *p--` à part, ordre `p`/`qp`, indices, `*--p`, forme sans
  les copies `aa` et `top` : 50 à 112 ; 40 ordres de déclarations : 50 partout. Temporaires de P9.1341
  (`x = *p--`, `ww = w`, `h = hi`) : 101 à 113.
- **`ssl_bn_rshift`** (97) : l'image relit `a->d` et `r->d` à chaque tour et ne réduit que `4 * i` et
  `4 * words` ; SHC 5.1r13 sort `a->d` et `r->d` de la boucle (P9.123). Arithmétique de pointeur, `words + i`,
  `while`, `register`, type stocké ou lu (`long`, `char **`, `int`) : 97 ou pire.

## Patterns

- **P9.1340** (prouvé) : indexation `a->d[i]` au lieu d'un curseur : ordre du prologue de boucle
  (`ssl_bn_sub_word`).
- **P9.1341** (prouvé) : arguments de pile lus dans des temporaires et copie de longueur : adresse hissée et
  registres de boucle (`ssl_bn_mul`). Essayé sans succès sur `ssl_bn_mul_word`, `ssl_verify_cert_chain`,
  `ssl_des3_cbc_cipher`, `ssl_bn_div_word`.

## Points à trancher

1. `symbols/proofs.csv` : ajouter la ligne de 8C2300D4 `ssl_bn_sub_word` (`dricas_bn_sub.c`) ; je n'ai pas
   touché `symbols/`.
2. `dricas_bn_sub.c` passe de `@unit-partial` à `@unit` (2/2).
3. `symbols/proofs.csv` : ajouter aussi la ligne de 8C22FD9C `ssl_bn_mul` (`dricas_bn_mul.c`).
4. `dricas_bn_mul.c` : `@unit-partial` passe de 0/2 à 1/2.
5. `ssl_bn_mul_word` (9) dépend de `ssl_bn_mul` par le pool commun : ne pas changer la forme de
   `ssl_bn_mul` sans remesurer sa sœur.

## Écarts aux consignes

- Aucun écart de fond. Pas de pragma `opt_*`, pas de `volatile`, pas de `-lang=cpp`, `@flags` inchangés (les
  essais `-goptimize`/`-speed` d'`asn1_get_utctime` sont restés dans le brouillon).
- Recherches `permute.py` arrêtées avant leur terme quand elles plafonnaient (`ssl_bn_mul_word`, `mp_add`) ou
  quand une forme à la main les dépassait (`ssl_bn_mul`) ; `mp_add_word` arrêtée à 3 min (file envahie par une
  forme au sens changé).
- La forme de `ssl_bn_mul` change le pool commun : `ssl_bn_mul_word` remesurée (16 → 9).

## Auto-contrôle

Vingt points relus (ordre tiré avec la graine 2026 dans la liste des contrôles de la consigne) :

1. `tools/run_proofs.sh` sur les 9 fichiers : 9 attendus, 0 échec, 59 fonctions recompilées (57 avant + 2).
2. `@addr` par fichier : `dricas_bn_sub` 1 → 2, `dricas_bn_mul` 0 → 1 ; les 7 autres inchangés.
3. `python3 tools/check_proofs_symbols.py -v` : 0 contradiction.
4. Écarts des `near` remesurés tous ensemble à la fin (copie de brouillon, `near` → `@addr`) : ceux du tableau.
5. `near` hors lot des mêmes fichiers inchangées : `x509_parse_attribute` 4, `des_set_key` 192, `des_pc2` 9.
6. Chaque `near` travaillée a sa ligne « Phase 126 » (14 lignes ; les deux gains l'ont sous leur `@addr`).
7. L'écart est en tête de chaque commentaire `near` (`ssl_bn_mul_word` : 9).
8. Aucun `#pragma` ajouté dans le code (les deux mentions sont dans des commentaires).
9. Aucun `volatile`, aucun `-lang=cpp`, `@flags` inchangés partout.
10. Sens de `ssl_bn_sub_word` : `a->d[i]` lu puis écrit au même indice, même sortie anticipée.
11. Sens de `ssl_bn_mul` : `x = rp[1]` et `cc = c` lus une fois avant l'appel ; `n` vaut `bn` partout.
12. Aucune structure locale ajoutée, aucune écriture morte, aucune aide en ligne dans les formes gardées.
13. `symbols/` non modifié (`git diff -- symbols` vide).
14. Rien écrit dans `tools/external`, `build/baserom.bin`, `build/cw_plugin_host` (liens intacts).
15. Fichiers modifiés : les 9 de `lot3.txt`, `docs/45` et ce document seulement.
16. docs/45 : P9.1340 et P9.1341 ajoutés en fin de plage, lignes d'index avec ancres vérifiées.
17. Aucun nom ni type tiré des dumps ou de l'autre décompilation ; aucun désassemblage du kit copié.
18. Recherches `permute.py` : `--jobs 2`, deux au plus en même temps, 30 min au plus par fonction ; chaque
    meilleur résultat relu (une forme au sens changé rejetée : `mp_add_word`).
19. Plafonds : 100 variantes écrites et 300 balayages au plus par fonction (maximum : ~45 et ~240,
    `ssl_bn_mul` et `ssl_bn_mul_word`).
20. Aucun processus laissé : `ps` ne montre plus aucune recherche ni boucle d'attente du brouillon `scratch-3`.
