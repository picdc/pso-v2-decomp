# Phase 88, lot 2 : SHC, `hitachi_libc` (`_fmtout`, `_fmtin`) et `dricas_auth`

Spec : `specs/087-mix-5/` (US2). Worktree `phase88-2`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single` (macsave par défaut : la libc sauve MACL, cf. `fmtin_scan_int`).

## 0. Résumé

| Îlot | Avant | Après | Fichiers |
|---|---|---|---|
| `hitachi_libc` | 42/116 | **48/116** | `hitachi_libc_fmtout.c` (3 + 2 near), `hitachi_libc_fmtin.c` (3 + 3 near) |
| `dricas_auth` | 80/298 | 80/298 | aucun (analyse seulement, §4) |

- **6 fonctions** de plus à l'octet, relocations vérifiées (`@sym`) : `fmtout_write`,
  `fmtout_terminate_string`, `FUN_8c12e376`, `fmtin_scan_set`, `fmtin_getc`, `fmtin_ungetc`.
- **5 near** documentées, dont 3 de taille exacte (`_fmtout` 1856, `_fmtin` 1172,
  `fmtin_scan_int` 1084).
- docs/45 : **P9.280 à P9.287** et 8 lignes d'index (après la ligne P9.247).
- `symbols/proofs.csv` non touché. Aucune valeur de dump utilisée.

## 1. Objets

Guide : membres `_fmtout.obj` et `_fmtin.obj` de `Gnu/libsh4nlfzn.a` (Katana SDK R10.1, hors
dépôt). Leur `.text` est identique à l'image hors relocations (59 et 86 octets relogés). Ce sont
des objets entiers : les statiques suivent la fonction publique et partagent ses pools.

- `_fmtout.obj` 8C12D9C4-8C12E38F : `_fmtout`, `fmtout_format_int`, `fmtout_write`,
  `fmtout_terminate_string`, `FUN_8c12e376` (= `ferror` du FILE : `_ioflag1 & 64`). Pool final
  (memcpy) en 8C12E38C. `_fmtout` fait 1856 octets (et non 1756 comme dans `functions.csv`).
- `_fmtin.obj` 8C12CB44-8C12D9C3 : `_fmtin`, `fmtin_scan_int`, `fmtin_scan_float`,
  `fmtin_scan_set`, `fmtin_getc`, `fmtin_ungetc`.
- Structures (locales lues par pointeur) :
  - sortie `{int mode; void *p; int count; int (*put)(int, FILE *)}` (mode 1 : chaîne) ;
  - format `{char flags, pad; short; int width, prec, size; char *p1, *p2; int f24, z1, z2, z3,
    padcnt}` ;
  - entrée `{char c, size, conv, flags; void *p; int count, remain; int (*get)(FILE *)}`, drapeaux
    1 sans largeur, 2 débordement, 4 FILE, 8 erreur, 16 fin de `%s`.
- errno : 1106, 1300, 1302, 1304 (format), 1100 (débordement entier), 1202/1204/1206 (flottant).
- `fmtin_scan_int` accepte les suffixes `u`, `l`, `ul`, `lu` après les chiffres.

## 2. Ce qui a fait correspondre

- `va_arg` : macro de `stdarg.h` de SHC (`% 4u`), reproduite telle quelle.
- `fpscr.PR` remis à 0 après `_xtostr` par les intrinsèques (P9.280).
- `fmtout_write` : `return` au lieu de `break` (P9.282). `fmtin_scan_set` : `neg == 0`,
  `in->c == *q` (P9.283). `fmtin_getc` : `if ((in->c = *p++) == 0)` (P9.144).
- Pointeurs locaux sur les structures (registres r10/r14), `&buf[0]` (P9.281), copie locale du
  format dans `_fmtin` (P9.286), `unsigned char d` en `if/else` (P9.284), `0xFFFFU`, `default`
  final sans `break` (P9.285).
- Le pool de `FUN_8c12e376` ne correspond que si la somme des tailles précédentes a le bon
  alignement (atteint avec `fmtout_format_int` à 518 octets).

## 3. Impasses (formes essayées)

- **`_fmtout`** (96 octets) : `zero` et `str` échangés en pile (P9.287 : ordres de déclarations,
  types, `register`, tableau `zero[1]`, initialisation en déclaration, déclaration en bloc) ;
  registres r9/r10 de `op`/`buf` réglés par une variable `b = buf` mais `bufp` est alors écrit
  avant ; temporaires r4/r5 permutés dans chaque `va_arg` (trois formes de macro) ; un pool vidé
  un bloc plus tard.
- **`fmtout_format_int`** (518 contre 522) : l'image déverse `nd` en pile et donne r13 à `*start`.
  Essais : variable `c`, `*start` direct (retenu), `i = nd`, `volatile`, `nd` réutilisé, quatre
  formes de la boucle de recopie.
- **`_fmtin`** : code juste ; seuls les `bsr` vers les statiques diffèrent (tailles de
  `fmtin_scan_float`).
- **`fmtin_scan_int`** : `sts macl,r2` au lieu de r3 (trois fois) ; `v *= base; v += d`,
  temporaire, casts, ordre des opérandes essayés.
- **`fmtin_scan_float`** (1124 contre 1148) : forme seulement. Cadre de 76 contre 72, lectures de
  `in->c` fusionnées par SHC, boucle de mise à zéro entrée par `bra`. Le `finf.c[7] |= 0x80` de
  l'image écrit dans `ovf` (union de 4 octets traitée comme un double) : comportement de la source.
- Versions : 5.0r26 à 5.1r01 donnent un autre `_fmtin` ; 5.1r03 à 5.1r13 sont équivalentes ici.
- **Non tentés** (usage) : `_in_*` longues, `_log10` (fonctions double, sans `-fpu`), `strtol`,
  `_div64`, `_calcfpow`, `_xti`, `_xtostr`, `_power`, `_rnd`… Aides en assembleur (non prouvables
  en C) : `_bfxbu`, `__bfs*`, `_divls`/`_divlu`/`_divws`/`_modls`/`_modlu`, `_quick_*`, `_slow_*`,
  `memcpy`/`memmove`, `setjmp`/`longjmp`.

## 4. dricas_auth : analyse, aucun fichier

- **Magasin racine** : un objet 8C231F14-8C2326E3 confirmé. `ssl_castore_read_header` appelle
  `ssl_memfile_read` par `bsr` (8C232046), le pool des fichiers mémoire (8C232024-8C23202F :
  0x0100, `ssl_memfiles`, `waveMail_memcpy`) est au milieu de l'objet. Les `bsr` croisés imposent
  d'écrire les 20 fonctions d'un coup ; `ssl_memfile_seek` : les trois écritures du `switch`
  utilisent r2/r1/r3 dans l'image, d'où l'absence de fusion (la forme de dricas_memfile.c les
  fusionne).
- **`ssl_bn_divmod`** (8C22F5A4) : quatre BN locaux (`ssl_bn_init` en 72/64/56/48), deux
  `waveMail_memset` de 0x120, normalisation par `ssl_bn_norm_bits` et `ssl_bn_lshift`, boucle
  d'estimation par `ssl_dw_div_word`, `ssl_bn_mul_word`, `ssl_bn_lshift_words`,
  `ssl_bn_sub_words`, `ssl_bn_cmp_words`, arguments passés en pile.
- **`mp_add`** (8C22F498) : `(r, &rn, a, an, b, bn)`, an et bn comparés non signés, retenue par
  `cmp/hs ; movt` ; deuxième boucle qui s'arrête dès que la retenue tombe puis recopie.
- ASN.1/X.509 et protocole SSL : non tentés.

## 5. Points à vérifier par l'agent principal

- `functions.csv` : `_fmtout` 8C12D9C4 fait 1856 octets (1756 listés).
- `symbols/proofs.csv` : ajouter les 6 preuves (`hitachi_libc_fmtout.c`, `hitachi_libc_fmtin.c`).
- docs/45 : P9.280-P9.287 insérées après P9.247, index après la ligne P9.247 (le lot 1 écrit
  P9.260-P9.279 au même endroit : trier à la fusion).

## 6. Contrôles et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1307 as expected: 1307 failed: 0
  errors: 0` ; `recompiled 13832` ; 30 contre-épreuves.
- `python3 tools/check_proofs_symbols.py -v` : 13 791 fonctions prouvées, **0 contradiction**,
  aucune ligne « à relire » pour ces fichiers.
- Auto-contrôle : 20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi les 22 (6 `@addr`,
  5 near, 8 patterns, 3 faits) ; relus contre `functions.csv` (6 noms identiques), recomparés
  (`MATCH` pour les `@addr`, écart pour les near) et contre le désassemblage (patterns, faits) :
  **20/20** conformes. Écartés par le tirage : `FUN_8c12e376`, P9.283.

## 7. Usage

Environ 1,2 M jetons (estimation), ~270 appels d'outils. Coût dominé par les essais de registres
et d'emplacements de pile sur `_fmtout`.
