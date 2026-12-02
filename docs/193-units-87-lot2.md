# Phase 90, lot 2 : SHC, aides de conversion de `hitachi_libc`, `strtol`, `dricas_auth`

Spec : `specs/089-mix-7/` (US2). Worktree `phase90-2`. SHC 5.1r13, `-cpu=sh4 -endian=little`,
`-fpu=single` sauf `_unpack` (sans `-fpu`, P9.21).

## 0. Résumé

| Îlot | Avant | Après | Fichiers |
|---|---|---|---|
| `hitachi_libc` | 48/116 | **59/116** | `hitachi_libc_xcvt.c` (8 + 5 near), `hitachi_libc_xcvt2.c` (2), `hitachi_libc_unpack.c` (1), `hitachi_libc_strtol.c` (1 near) |
| `dricas_auth` | 91/298 | 91/298 | aucun (essais sur `ssl_castore_scan_expiry`, §3.2) |

- **11 fonctions nouvelles** à l'octet, relocations vérifiées (`@sym`) : `_add`, `_lsft`,
  `_lsfts`, `_rsft`, `_rsfts`, `_packf`, `_mult64`, `_pow10`, `_div64`, `_stx`, `_unpack`.
- **6 near** documentés : `strtol` (6 octets), `_calcint` (30), `_sub`, `_setsbit`, `_mult`,
  `_in_modfs` (tailles fausses, §3.1).
- docs/45 : **P9.360 à P9.367** et 8 lignes d'index (après la ligne P9.324).
- `symbols/proofs.csv` non touché. Aucune valeur de dump utilisée.

## 1. Objets et fichiers (`tests/mwshc/shc/`)

Guide de structure : membres ELF de `Gnu/libsh4nlfzn.a` (Katana SDK R10.1, hors dépôt). Leur
`.text` est celui de l'image aux relocations près (2 à 20 demi-mots, tous dans les pools) pour
les 31 membres comparés, dont `strtol`, `_div64`, `_xti`, `_xtostr`, les `_in_*`. Un objet par
fonction, un `#pragma section` chacun.

| Fichier | Fonctions prouvées | near |
|---|---|---|
| `hitachi_libc_xcvt.c` | `_add` 8C12C510, `_lsft` 8C12F338, `_lsfts` 8C12F380, `_mult64` 8C12F498, `_packf` 8C12F544, `_pow10` 8C12F5B0, `_rsft` 8C12F8AC, `_rsfts` 8C12F8F8 | `_calcint`, `_in_modfs`, `_mult`, `_setsbit`, `_sub` |
| `hitachi_libc_xcvt2.c` | `_div64` 8C12C920, `_stx` 8C12F9D4 | — |
| `hitachi_libc_unpack.c` (sans `-fpu`) | `_unpack` 8C12FB34 | — |
| `hitachi_libc_strtol.c` | — | `strtol` 8C12B630 |

Faits établis (du code) :

- Les aides travaillent sur des entiers d'octets grand-boutistes : `_lsft(p, n)` /
  `_rsft(p, n)` décalent d'un bit et rendent la retenue ; `_lsfts(p, n, s)` / `_rsfts` de `s` bits
  (`short s`) ; `_add(a, b, n)` fait `a += b` ; `_sub(f, a, b, n)` fait `a -= b` et rend -1, 0 ou 1.
- `_mult(a, b, r)` : produit 8 × 8 octets en 16, par `_mvsto2b` et `_add`. `_mult64(e, a, d, b)` :
  `*e += d`, produit, normalisation, bit collant (`_setsbit(buf, 16, 66)`), 9 octets copiés.
- `_div64(e, a, eb, b)` : 66 tours de soustraction et décalage, bit collant 0x20 en `q[12]`,
  `*e = eb - *e`, normalisation.
- `_pow10(n, e, m)` : `*e = n + 63`, mantisse de `_pow5`, cadrage par `_lsfts`.
- `_packf(e, m)` : signe effacé, exposant `e / 2` et `e % 2` rangés, `_mvito4b` vers un float.
- `_unpack(sg, e, m, x)` : signe -1/1, exposant `(hi & 0x7FF0) >> 4`, mantisse de 7 octets.
- `_stx(sg, s, e, f)` : chiffres ASCII de `s` (zéros de queue retirés) accumulés par `_calcint`,
  puis `_calcfpow(buf, e, f) * sg`. L'image appelle `_calcfpow` 8C12C578 ; le membre du SDK appelle
  `__calcxpow` (variante double) : l'image a la variante simple précision.
- `_add` divise `s / 256` par `__divls` (division dans une boucle, P9.366).

## 2. Ce qui a fait correspondre

- Boucle descendante `for (i = n - 1; i >= 0; i--)` sur `p[i]` : deux pointeurs et `cmp/hs`
  (P9.360). Fin sans `return` dans `_lsfts`/`_rsfts` (P9.361).
- Ordre inverse de deux incréments ou affectations indépendants (P9.362) : `p++; k++;`,
  `mask >>= 1; s++;` (`_pow10`), `i--; e++;` (`_stx`).
- `*e = *e + d` (`_mult64`) et `(*e)++` / `(*e)--` (`_unpack`) (P9.363).
- `for (i = 66; i > 0; i--)` dans `_div64` (P9.364).
- `_div64` et `_stx` dans un fichier où leurs appelés sont `extern` (P9.365).
- `_stx` : résultat dans une locale, `r *= sg; return r;` (l'expression directe perd le
  `fmov fr0,fr4`).
- `_unpack` : `*sg = cond ? -1 : 1;` (P9.367), double lu par `(unsigned short *)&x + 3`.
- `strtol` : branche sans débordement d'abord (`if (ovf == 0)`), ce qui met le pool après le `bra`
  comme dans l'image.

## 3. Impasses (formes essayées)

### 3.1 hitachi_libc

- **`strtol`** (6 octets) : ordre des chargements de `_strchek`, `_ctype` et de la copie
  `p = nptr` en tête ; tout le reste (708 octets, pool au milieu) est juste. Essayé : 12 ordres des
  quatre initialisations, initialisations dans les déclarations, `s = p = nptr`, `nptr` passé à
  `_strchek`, ordre des `extern`.
- **`_calcint`** (30 octets) : registres r11/r12 des pointeurs `buf + 8 - n` et `t + 8 - n`, donc
  r12/r14 des constantes de la boucle. La boucle est juste avec `unsigned short i` testé `>= 0` (sic)
  et `c = 1; d = 0;`. Essayé : pointeurs locaux en quatre ordres, `&buf[8 - n]`, `buf - n + 8`,
  copie de `t` avant la division.
- **`_sub`** (138 contre 120) : l'image garde la différence en pile, relue après le test mais pas
  avant `cmp/pz`. Essayé : `volatile`, `int d[1]`, `struct`, `*(unsigned char *)&d`, `0x100 + d`,
  `-size`, `-speed`, `-optimize=0`.
- **`_setsbit`** (128 contre 124) : l'image calcule `bit / 8` par `__divls` hors boucle et
  `bit % 8` en ligne ; SHC 5.1r13 décale en ligne. Essayé : `-size`, `-speed`, diviseur en
  variable, pointeurs ou indices, `do/while (0)`, versions 5.0r10 à 5.1r11 (les anciennes
  appellent aussi `__modls`). Structure juste à la division près.
- **`_mult`** (208 contre 204) : cadre 28 contre 24 ; l'image garde 7 dans r8 et `b` dans r9.
  Essayé : 24 ordres de déclarations, cinq formes du produit, compteur `n = 7`, indice
  `k = i + j`, versions 5.0r32 à 5.1r08.
- **`_in_modfs`** (152 contre 156) : l'image range la classe de `x` (8 signe, 4 zéro, 2 infini,
  1 NaN, macro de la libc) en `@r15` et `y` en `@(4,r15)` avec une copie dans fr5 ; ici les
  emplacements sont permutés. Essayé : union `float`/`long`, pointeur `long *`, `volatile int t`
  dans trois portées. La structure de la fin est juste avec `(t = k) & 8`.
- **Non tentés** (usage) : `_xti` (724), `_xtostr` (1 756), `_log10` (objet de 744 octets, trois
  fonctions double avec bascule de `fpscr.PR`), `_calcfpow`, `__calcnpw`, `_power`, `_rnd`,
  `__its`, `_in_exps`, `_in_logs`, `_in_pows`, `__in_coss`, `_in_asins`, `_in_atans`,
  `_in_fmods`. Leurs membres du SDK sont identiques à l'image hors relocations.

### 3.2 dricas_auth

- **`ssl_castore_scan_expiry`** (2 octets, r2/r3 pour `not_after`) : essayé en plus de la
  phase 89 `min > cert.not_after` (4 octets), `if (min != 0 && not_after >= min) ; else`
  (2 octets), `else if` séparé (82), tampon déclaré après `str` (155). Sans issue.
- Les quatre autres near du magasin, `mp_add`/`mp_add_word`/`ssl_bn_divmod`, ASN.1/X.509 et le
  protocole SSL : non repris (usage consommé par la libc, plus rentable).

## 4. Points à vérifier par l'agent principal

- `symbols/proofs.csv` : 11 preuves nouvelles (adresses du §1).
- `functions.csv` : `_stx`, `_pow10`… portent le nom `r11.libsh4nlfzn.a.__xxx` ; les `@addr`
  utilisent le nom C (`_stx`), comme `_duchek`. `check_proofs_symbols.py` ne les signale pas.
- `strtol` : la variable de débordement et le résultat partagent l'emplacement `@r15` (durées de
  vie disjointes) ; le C les sépare.
- P9.365 : cause supposée (registres connus d'un appelé déjà compilé), non vérifiée sur le
  listing.
- docs/45 : P9.360-P9.367 après P9.324, index après la ligne P9.324 (le lot 1 écrit P9.340-P9.359
  au même endroit : trier à la fusion).

## 5. Contrôles et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1319 as expected: 1319 failed: 0
  errors: 0` ; `recompiled 13945` ; 30 contre-épreuves ; relocations 63 740 / 65 190.
- `python3 tools/check_proofs_symbols.py -v` : 13 904 fonctions prouvées, **0 contradiction** ;
  aucune ligne « à relire » pour ces fichiers.
- Auto-contrôle : 20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi 25 (11 `@addr`,
  6 near, 8 patterns), relus contre `functions.csv` (nom à l'adresse) et, pour les patterns,
  contre les adresses de preuve citées : **19/20** conformes au premier passage ; P9.365 ne citait
  aucune adresse (corrigé : 8C12C920, 8C12F9D4). Écartés par le tirage : `_lsfts`, `_mult`,
  `_mult64`, `_setsbit`, P9.366.

## 6. Usage

Environ 0,9 M jetons (estimation), ~150 appels d'outils. Coût dominé par les essais de forme sur
les near (`_sub`, `_setsbit`, `_mult`, `_calcint`, `strtol`).
