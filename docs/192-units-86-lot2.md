# Phase 89, lot 2 : SHC, magasin racine de `dricas_auth` (objet entier), grands entiers et libc

Spec : `specs/088-mix-6/` (US2). Worktree `phase89-2`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single -macsave=0` pour l'objet du magasin.

## 0. Résumé

| Îlot | Avant | Après | Fichier |
|---|---|---|---|
| `dricas_auth` | 80/298 | **91/298** | `dricas_memfile.c` (réécrit : objet entier, 13 + 5 near) |
| `hitachi_libc` | 48/116 | 48/116 | aucun (essais, §4) |

- **11 fonctions nouvelles** à l'octet, relocations vérifiées (`@sym`) : `ssl_memfile_init`,
  `ssl_memfile_open`, `ssl_memfile_read`, `ssl_memfile_seek`, `ssl_memfile_close`,
  `ssl_castore_encode_header`, `ssl_castore_write_header`, `ssl_castore_verify`,
  `ssl_castore_find_name`, `ssl_castore_close`, `ssl_castore_create`. `ssl_memfile_write` et
  `ssl_memfile_eof` restent prouvées (même fichier).
- **5 near** de taille exacte, registres seulement : `ssl_castore_read_header`, `ssl_castore_open`,
  `ssl_castore_find_cert`, `ssl_castore_add_entry`, `ssl_castore_scan_expiry`.
- docs/45 : **P9.320 à P9.324** et 5 lignes d'index (après la ligne P9.287).
- `symbols/proofs.csv` non touché. Aucune valeur de dump utilisée.

## 1. Objet 8C231F14-8C2326E3

- **18 fonctions**, pas 20 (docs/191 §4 : erreur de compte) : 7 `ssl_memfile_*` puis 11
  `ssl_castore_*`, dans l'ordre de `functions.csv`. Pools : 8C232024 (fin de `close`), 8C23210C
  (fin de `write_header`), 8C232232 (milieu de `verify`), 8C232356 (milieu de `find_name`, avec les
  constantes de `open` et la fin de `verify`), 8C232424, 8C2324F0, 8C232600 (milieu de `create`),
  8C2326D0. Tous reproduits dès que les tailles sont justes.
- Types (déduits du code, aucun en-tête du SDK) :
  - `MEMFILE {used, base, size, pos}`, 16 entrées en 8C5178A0 ;
  - `ASN1_HDR {int tag; unsigned long len}` ;
  - `CASTORE {mode (0x280 'rb', 0x281 'rb+'), ASN1_HDR hdr, fd, hdroff}`, 20 octets (cadre de
    `create`) ;
  - clé RSA `{bits, modulus[128], exponent[128]}`, contexte MD5 de 88 octets ;
  - certificat décodé de 876 octets, `notAfter` en +0x14C.
- Signatures : `ssl_memfile_open(name, mode)` (deux paramètres ignorés, comme `fopen`) ;
  `ssl_memfile_read` rend un `unsigned int` (`k > 0` lu `cmp/hi`) ; `ssl_castore_create(name)` ;
  `ssl_castore_verify(name)` ; `find_cert(name, s, max, out, outlen)` (5e argument en pile).
- Codes : 0x201 erreur d'entrée-sortie, 0x203 nom absent (fin de fichier), 0x207 trop long,
  0x208 nom déjà présent, 2 signature fausse ; `scan_expiry` rend -1 ou le plus petit `notAfter`.

## 2. Ce qui a fait correspondre

- Indexation directe `ssl_memfiles[fd]` à chaque accès dans `seek` et `read` (P9.320) : levée de
  l'impasse de la phase 83 (`seek` 70 contre 84, `read` r13/r14).
- `pos = 0; pos += off;` pour le `mov #0,r2 ; add r5,r2` de SEEK_SET.
- Résultat d'appel rangé puis testé (`n = read(); if (n != 4)`, `while (k = read(), k > 0)`),
  `n != read(…)` pour l'ordre de `cmp/eq` (P9.321).
- Boucles `goto next; do { … next: ; } while (read_header(…) == 0);` (P9.322).
- `if (…) { err: return 0x201; }`, `{ out: return r; }` (P9.323) ; `goto err` dans l'ouverture.
- Tampon `unsigned char b[12]` pour la longueur de 4 octets (P9.324).
- Ordre des locales inverse des déclarations (P9.60) ; `switch` à deux cas pour 0x10/0x11 et
  `for (i = 4; i >= 2; i--)` dans `encode_header`.

## 3. Impasses (formes essayées)

- **`ssl_castore_read_header`** (8 octets) : r2/r3 permutés (adresse d'`asn1_get_length`,
  écritures finales). Essayé : trois ordres de locales, `long`/`int`, `&b[1]`, `*b`, quatre
  prototypes (K&R, `long`, `void *`), forme `&&` imbriquée.
- **`ssl_castore_open`** (4 octets) : r1/r2 dans le test 0x281. Essayé : `else if`, `else {if}`,
  `else if (!=) goto`, constante à gauche, copie locale de la longueur.
- **`ssl_castore_find_cert`** (11 octets) : r11/r12 (outlen et longueur). Essayé : ordre des
  locales, deux variables, `register` sur le paramètre ou la locale, `unsigned int`, pointeur
  local (ne compile pas tel quel).
- **`ssl_castore_add_entry`** (10 octets) : r11/r12 (len et `waveMail_strlen`), r2/r3 pour 0x203.
  Essayé : types de `len`, de `strlen`, de `write` ; versions 5.0r26, 5.1r01, 5.1r03, 5.1r08
  (rien de mieux).
- **`ssl_castore_scan_expiry`** (2 octets) : r2/r3 pour `notAfter`. Essayé : quatre formes du
  minimum, variable `v`, type du retour d'`x509_parse_certificate`.
- **`mp_add` / `mp_add_word`** (objet 8C22F498, non versé) : structure juste (plus long et plus
  court échangés, retenue en deux comparaisons, recopie après la chute de la retenue), mais
  l'image sauve r8..r14 sans r10 et garde le compteur dans r8 ; SHC prend r1/r2. 150 contre 152
  octets avec `register`. `ssl_bn_divmod` (450 octets, quatre BN locaux, arguments en pile) non
  écrit : sans `mp_add` juste, l'objet ne peut pas être prouvé.
- **libc** : `_in_ldexps` (8C12E890) écrit trois fois ; l'image lit `*p` deux fois (exposant puis
  mot) et teste par `tst` sans calculer les masques ; SHC fusionne les lectures ou calcule
  `w & 0x80000000` d'avance (149 à 188 octets d'écart). `fabsf`/`fabs` : assembleur
  (`fmov fr4,@-r15 ; mov.l @r15+,r4`), non prouvable en C. `strtol` (708 octets, `_strchek`
  après chaque `++`, `tolower` par `_ctype`) : lu, non écrit (usage). Non tentés : `_log10`,
  `_div64`, `_xti`, `_xtostr`, autres `_in_*`.

## 4. Points à vérifier par l'agent principal

- `symbols/proofs.csv` : 11 preuves nouvelles dans `tests/mwshc/shc/dricas_memfile.c` (adresses
  du §0) ; les deux lignes existantes (`write`, `eof`) restent valides.
- `functions.csv` : `ssl_castore_create` finit en 8C232627 (pool au milieu, 84 octets avec
  pool ; 72 listés) ; `ssl_castore_close` 34.
- `r11.libwave.a._waveMail_strcmp` (8C2397D0) est nommée `waveMail_strcmp` dans le `@sym`.
- Taille réelle du tampon de P9.324 (12 octets ou plus).
- docs/45 : P9.320-P9.324 après P9.287, index après la ligne P9.287 (le lot 1 écrit P9.300-P9.319
  au même endroit : trier à la fusion).
- docs/186 §1 (objet 8C231F14-8C232030) et docs/191 §4 (20 fonctions) sont dépassés par le §1.

## 5. Contrôles et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1311 as expected: 1311 failed: 0
  errors: 0` ; `recompiled 13903` ; 30 contre-épreuves.
- `python3 tools/check_proofs_symbols.py -v` : 13 862 fonctions prouvées, **0 contradiction** ;
  aucune ligne « à relire » pour ce fichier.
- Auto-contrôle : 20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi 23 (13 `@addr`,
  5 near, 5 patterns). Relus contre `functions.csv` (18 noms identiques à leur adresse), recomparés
  (`MATCH` pour les `@addr`, écart annoncé pour les near) et contre le désassemblage (patterns) :
  **20/20** conformes. Écartés par le tirage : `ssl_castore_close`, `ssl_memfile_close`,
  `ssl_memfile_seek`.

## 6. Usage

Environ 1,0 M jetons (estimation), ~115 appels d'outils. Coût dominé par les essais de forme sur
le magasin et les essais sans issue sur `mp_add` et `_in_ldexps`.
