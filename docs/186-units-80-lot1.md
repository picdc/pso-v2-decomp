# Phase 83, lot 1 : SHC, petits îlots (hitachi_libc, scif, shc_misc_*)

Spec : `specs/082-shc-2/`. Worktree `phase83-1`. SHC 5.1r13, `-cpu=sh4 -endian=little`, avec
`-fpu=single` sauf un fichier (P9.21).

## 0. Résumé

| Îlot | Avant | Après | Fichiers |
|---|---|---|---|
| `hitachi_libc` (8C12B388-8C1307C4) | 17/116 | **42/116** | `hitachi_libc_2.c` (24), `hitachi_libc_dbl.c` (1) |
| `scif` (8C2063AC-8C2066CC) | 1/6 | 1/6 | aucun (impasse, §3) |
| `shc_misc_8C23C698` (8C23C08C-8C23CA08) | 15/26 | **24/26** (+4 hors `functions.csv`) | `cm_context.c` (1), `db_debug.c` (2), `sh4scif.c` (10) |
| `shc_misc_8C23E330` (8C23E330-8C23FC86) | 0/63 | 0/63 | non tenté (§4) |

- **38 fonctions** de plus à l'octet, toutes relocations vérifiées (`@sym`), 0 contre-épreuve
  nouvelle.
- `shc_misc_8C23C698` : les 4 fonctions `scif_close` 8C23C16E, `scif_get` 8C23C226, `scif_isget`
  8C23C292, `scif_isbreak` 8C23C2FA manquent à `symbols/functions.csv` (noms tirés de dmcast) ; elles
  portent un `@addr` pour que les pools soient comparés. Reste `isr_frxi` (near).
- docs/45 : **P9.20 à P9.29** et 10 lignes d'index (après la ligne P9.7/P9.8).
- Suite : 1 241 fichiers, 0 échec ; `check_proofs_symbols.py -v` : 0 contradiction.

## 1. hitachi_libc

Guide de structure : membres ELF de `Gnu/libsh4nlfzn.a` (Katana SDK, hors dépôt). Pour les
fonctions prouvées, leur code est celui de l'image.

Prouvées (`hitachi_libc_2.c`, un `#pragma section` par objet) : `sscanf`, `sprintf`, `strchr`,
`strpbrk`, `strtok`, `vsprintf`, `floorf`, `frexpf`, `log10f`, `logf`, `modff`, `powf`, `_allzero`,
`_app_coss`, `_in_acoss`, `_in_atan2s`, `_in_log10s`, `_mvito4b`, `_mvsto2b`, `_pow5`, `_strchek`,
`acosf`, `atan2f`, `ceilf`. `hitachi_libc_dbl.c` (sans `-fpu`) : `_duchek` (`__duchek`).

Formes utiles :

- **`strchr`** (impasse de la phase 82 levée) : `while (*p != (char)c) { if (*p == 0) return 0;
  p++; } return (char *)p;`. Le cast dans la condition, pas dans une locale.
- Enveloppes flottantes (`floorf`, `logf`, `log10f`, `powf`, `acosf`, `atan2f`, `ceilf`, `modff`) :
  même gabarit que `sqrtf` (errno 1101 si mantisse non nulle, 1100 sinon).
- `strpbrk`, `strtok` : index `size_t` (P9.20). `strtok` : `_s1ptr` relu à chaque accès (non
  volatile).
- `sprintf`, `sscanf`, `vsprintf` : `_fmtout(1, 0, s, fmt, ap)` / `_fmtin(...)`, `va_start` de SHC
  (P9.22). Prototype supposé de `_fmtout` : `(int, int, char *, const char *, va_list)`.
- `frexpf` : `p = (long *)&y; *(float *)p = x;` puis travail par `*p`, retour `*(float *)p` ; les
  retours précoces rendent `x`.
- `_mvito4b`, `_mvsto2b` : boucle indexée `d[i] = *s >> (24 - i * 8)` (la forme par pointeurs
  teste avant la boucle).
- `_strchek` : deux `if` imbriqués (P9.4) ; `&&` diffère.
- `_duchek` : `p = (long *)&x + 1;` puis `p--` séparé ; sans `-fpu` (P9.21).
- Tables (`_app_coss`, `_in_log10s`, `_pow5`) déclarées `extern` à leur adresse (P9.29).

Impasses et near :

- `_app_atans` 8C12C4A8, `_app_sins` 8C12C4EC : 4 octets (`fmov fr5,fr6` avant le `fmul` final).
  Essayé : `return x * r`, `r * x`, `x2 = r; return x * x2`, variable `y` en plus, `x *= r`,
  ordres de déclaration, `for` et `do/while`.
- `_in_ceils` 8C12E6DC (et `_in_floors`, même gabarit) : 108 octets contre 78. L'image garde `x`
  dans fr4 pour le `ftrc` et lit `y` directement en pile ; essayé : pointeur `long *`, union,
  copies `y = x`, deux `if` ou `&&`.
- Non tentés : `_fmtin`/`_fmtout` et leurs statiques (gros objets), `_log10` (objet de trois
  fonctions en double, avec `bsr` internes), les autres `_in_*` longues, `_xti`/`_xtostr`,
  `_div64`, `_calcfpow`… Aides en assembleur (non prouvables en C) : `_bfxbu` (registres non
  standard), `__bfs*`, `_divls`/`_divlu`/`_modls`/`_modlu`, `_quick_*`, `_slow_*`, `memcpy`,
  `setjmp`/`longjmp` probables.

## 2. shc_misc_8C23C698

Guide : membres `cmcontex.obj`, `dbdebug.obj`, `sh4scif_.obj` de `Gnu/libdmcast.a` (version
plus ancienne). Prototype et `CM_CONTEXT` de `Access/cmcontex.h`.

- `cm_context.c` : `cmInitContext` (memset 80, marque `"$CTX"`, r15/pr/sr = 0x600000F0).
- `db_debug.c` : `dbInit`, `dbPrint` (va_start P9.22, masque 15, `'\r'` avant `'\n'`).
- `sh4scif.c` : objet 8C23C08C-8C23C696, 10/11. `scif_init` (chaîne, P9.24 ; `get_vbr`, P9.29),
  `scif_open`, `scif_close`, `scif_putq` (envoi direct, P9.25), `scif_get` (retour `int` d'un
  `char` : `exts.b`), `scif_isget`, `scif_isbreak`, `isr_ftxi` (P9.28), `db_serial_isr_error`
  (P9.26), `db_serial_isr_break` (P9.27).
- Compteurs : quatre mots séparés en 8C51D910..91C (une table donne `@(4,r0)`). Noms locaux aux
  preuves : `scif_overrun_count`, `scif_framing_count`, `scif_parity_count`, `scif_brk_count`,
  `scif_break` (8C51D944).
- **near** `isr_frxi` 8C23C334 : 9 octets, r2/r3 échangés dans l'écriture du tampon
  (8C23C39C..8C23C3AE). Essayé : `char`/`Uint8` pour la locale, ordres de déclaration, ternaire
  pour `n`, `w++` séparé, `%=` développé, `if/else` (P9.28 : pire), `short lsr` (retenu).

## 3. scif (8C2063AC-8C2066CC) : impasse

- Cinq fonctions du pilote SCIF du modem (`scif_set_baud_rate`, gestionnaires rxi/txi/eri/bri).
  Pools : `set_baud_rate` + `rxi` partagent 8C206490 ; `txi` + `eri` partagent 8C2065D8, rangé au
  milieu de `eri` (suite en 8C20661C, sans ligne dans `functions.csv`) ; `bri` a le sien. Aucun
  membre du SDK n'a ce code (recherche dans tous les `Gnu/*.a`).
- Formes essayées (brouillon) : `set_imask(15)` sans sauvegarde, registres `short` (P9.25),
  `1562500.0f / baud - 0.5f` (constantes en pool flottant par `mova`), boucle d'attente sur
  compteur volatile, locale `room` passée par adresse à `mdm_scif_set_rx_buffer`. Résultat :
  `scif_set_baud_rate` à 4 octets (l'image écrit l'ombre avant `mov #0`), les autres à 100+
  octets (cadre de pile 16 contre 12 pour rxi, ordre du pool de `bri` : l'ombre
  `scif_brr_shadow` y vient en premier, ce qui ne suit pas l'ordre de la source).
- À reprendre : ordre du pool (déclarations ?) et place de `n` (registre contre pile).

## 4. shc_misc_8C23E330 : non tenté

- Faute d'usage. Structure relevée : deux objets au moins, 8C23E330-8C23E77A (netinfus :
  `netinfus_wait_done` … `ntinf_get_dns_info`, pool commun en 8C23E45C, `bsr` internes) puis
  8C23E77C-… (nt_inf : `wait_done`, `load_net_info`, `check_valid`, `init_fm`, `ntInf*`), proche
  de `nt_inf.obj` de `Gnu/libnt_utl.a` (version 4.03, plus courte : pas de `save_net_info` dans
  l'image). Prototypes dans `Nt_utl.h`.
- Les pools partagés et les `bsr` sans relocation imposent d'écrire chaque objet entier.

## 5. Points à vérifier par l'agent principal

- `functions.csv` : ajouter `scif_close` 8C23C16E, `scif_get` 8C23C226, `scif_isget` 8C23C292,
  `scif_isbreak` 8C23C2FA (et vérifier que les outils de couverture acceptent un `@addr` hors de
  `functions.csv`).
- `globals.csv` : 8C51D910 est `scif_error_counts u32[4]` ; ce sont quatre compteurs (dmcast :
  overrun, framing, parity, break) ; 8C51D944 (`scif_init_data_8C51D944`) est le drapeau de
  rupture lu et remis à zéro par `scif_isbreak`. `app_atan_scale` 8C291308 et `app_sin_scale`
  8C291340 sont des tables de coefficients (6 et 7 flottants), pas des échelles.
- `scif_brr_shadow` 8C51544C (îlot `scif`) sert de puits de lecture (`dummy` de dmcast).
- `symbols/proofs.csv` non touché.
- `tools/mw_compare.py` : un `.DATA.L` à plusieurs valeurs (table initialisée) fait
  `OverflowError` dans `parse_shc_listing` (P9.29) ; contourné par des tables `extern`.

## 6. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 38 (`random.seed(2026)`, `random.sample`), relues contre
`symbols/functions.csv` et recomparées : **20/20** `MATCH`. 17 ont le même nom (ou le suffixe
`._nom` du nom de bibliothèque : `__duchek`) ; 3 sont absentes de `functions.csv` (`scif_close`,
`scif_get`, `scif_isbreak`, voir §5).

## 7. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1241 as expected: 1241 failed: 0
  errors: 0` ; `recompiled 13313` ; 30 contre-épreuves ; relocations 60 527 / 61 905.
- `python3 tools/check_proofs_symbols.py -v` : 13 278 fonctions prouvées, **0 contradiction**, 0
  exception périmée. Les 4 fonctions hors `functions.csv` sortent en « À RELIRE » (nom appliqué
  vide), non bloquant.

## 8. Usage

Environ 0,4 M jetons (estimation), ~1 h 30.
