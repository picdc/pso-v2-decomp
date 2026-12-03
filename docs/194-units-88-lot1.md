# Phase 91, lot 1 : SHC, fonctions jamais tentées de `hitachi_libc`

Spec : `specs/090-target-1/`. Worktree `phase91-1`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single`. Choix de l'utilisateur : seulement des fonctions jamais tentées, pas de reprise
d'impasse.

## 0. Résumé

| Îlot | Avant | Après | Fichiers |
|---|---|---|---|
| `hitachi_libc` | 59/116 | **61/116** | `hitachi_libc_npw.c` (1), `hitachi_libc_power.c` (1), `hitachi_libc_xcvt3.c` (3 near), `hitachi_libc_inf.c` (2 near) |

- **2 fonctions nouvelles** à l'octet, relocations vérifiées (`@sym`) : `__calcnpw` 8C12C820,
  `_power` 8C12F66C.
- **5 near** documentés : `_rnd` (20 octets, taille juste), `_its` (4 octets de moins),
  `_calcfpow`, `_in_asins`, `_in_logs`.
- docs/45 : **P9.380 à P9.383** et 4 lignes d'index (après la ligne P9.367).
- `symbols/proofs.csv` non touché. Aucune valeur de dump utilisée. Aucun script Ghidra.

## 1. Objets et faits établis

Guide : membres ELF de `Gnu/libsh4nlfzn.a` (Katana SDK R10.1, hors dépôt), identiques à l'image
hors relocations (docs/193). Un objet par fonction, un `#pragma section` chacun. Chaque fonction
prouvée est seule dans son fichier (P9.365).

- `__calcnpw(short eb, unsigned char *a, int n, unsigned char *out)` : `a * 10^n` en mantisse de
  8 octets ; `_power(|n|)`, puis `_div64` (n > 0) ou `_mult64` ; bit collant
  `_setsbit(buf, 9, 66 - s)` avec `s = 63 - pe` ; décalage de `s / 8` octets puis `_rsfts` du
  reste ; `_rnd(buf, 64)` ; 8 octets copiés.
- `_power(int n, short *oe, unsigned char *om)` : `10^n` = produit des `10^(27 * 2^i)` pour les
  bits de `n / 27`, tables 8C291650 (mantisses `[2][8][8]`) et 8C2916D0 (exposants `[2][8]`,
  positives puis négatives), reste `10^(n % 27)` par `_pow10`. Pour `n < 0` avec un reste :
  départ à `10^-27`, reste `27 - r`. Retenue d'arrondi : `e++` et bit 0x80.
- `_rnd(p, bit)` : arrondi au plus près pair au bit `bit` (bits suivants `m >> 1`, `m >> 2`, bit
  `bit - 1`), retenue propagée vers la gauche, rend 1 si elle sort du tampon.
- `_its(m, s, n)` : entier de 8 octets vers `n` chiffres, par soustractions de 8, 4, 2, 1 fois
  `10^i` (table de 17 entrées `8 * 10^i` en 8C2914E8, `_umemcmp` puis `_sub`) ; reste nul : les
  chiffres restants valent `'0'`.
- `_calcfpow(m, e, f)` : normalisation, `10^e` par `_power`, `_div64`/`_mult64`, bit collant,
  arrondi à 24 bits, `errno` selon `f` (1220/1260/1280/1100 en sous-dépassement,
  1210/1250/1270/1100 en dépassement), `_packf`.
- `_in_asins` : classe de x ; |x| > 1 : NaN ; |x| = 1 : ±pi/2 ; zéro : x ; sinon
  `2 atan(x / (1 + sqrt(1 - x²)))` si |x| < 1/2, `2 atan((1 - sqrt(1 - x²)) / x)` sinon
  (`_in_ldexps(r, 1)`).
- `_in_logs` : NaN, zéro (−inf), négatif (NaN), +inf, 1 (0) traités d'abord ; mantisse z dans
  [1, 2), `s = (z - sqrt2) / (z + sqrt2)`, `(e + 1/2) ln 2 + s P(s²)`, 8 coefficients en
  8C2914C8 (2 constantes ±sqrt2 en 8C2914C0/8C2914C4).

## 2. Ce qui a fait correspondre

- `__calcnpw` : diviseur 8 dans une variable courte, `short w = 8; q = s / w;` (P9.380) : l'image
  range 8 en pile et appelle `__divws`. Correspond au premier essai avec cette forme.
- `_power` : tableau `t[12]` jamais lu, déclaré après le tampon (P9.382) ; branche `n >= 0`
  d'abord, `neg = 1;` avant `n = -n;` (P9.383) ; pas de pointeur `p = buf` (l'image range elle-même
  l'adresse du tampon en `@(4,r15)`).
- Fichiers séparés : `_power` ajouté au fichier de `__calcnpw` change `__calcnpw` (registres et
  cadre), bien que défini après lui.

## 3. Impasses (formes essayées)

- **`_rnd`** (20 octets) : registres r1/r3 de la relecture de `*a` et r2/r3 dans la boucle de
  retenue. Le diviseur en variable `int w = 8` règle les deux `__divls` ; `if (!mk)` règle le test.
  Essayé : opérandes commutés, `*q = *q & ~mk`, `c = *a` (char ou int), `(m1 | m2)`, `m`/`m1` en
  `int`, ordres de déclarations, `if` imbriqués, versions 5.0r26 à 5.1r11.
- **`_its`** (300 octets contre 304) : l'image garde `y` en r12 et recalcule `y + off` à chaque
  appel ; SHC 5.1r13 met `y + off` en r13. Essayé : `&y[off]`, `off + y`, pointeur `py = y`,
  ordre de `x`/`y`, `-size`, `-speed`, versions 5.0r26 à 5.1r11, blocs de fin dans l'ordre de
  l'image.
- **`_calcfpow`** (492 contre 508) : l'image garde `e` en r8 et `8 - k` en pile (place de `m`).
  Avec une variable `n`, `n` prend r8 et `e` passe en pile ; sans `n`, l'adresse de `memset` prend
  r8 et le cadre passe à 48. Essayé : pointeur `p = m` (retenu), 15 ordres de déclarations,
  `-size`, `-speed`, 5.0r32, 5.1r08, `e = -e`, ternaire.
- **`_in_asins`** (240 contre 244) : la constante 8 de `k = 8` reste en r6 (reprise par `k & 8`) ;
  l'image recharge `mov #8` et garde `&_IFNANS` en r5. Corps flottant identique. Essayé : formes
  de `k`, types de `k`, retour anticipé ou unique, union non volatile, `long t[1]`, `long t`.
- **`_in_logs`** (292 contre 300) : `y` et `t` échangés en pile ; l'image teste `k` par r0 et
  partage une fin de retour. Boucle du polynôme juste (`s2 * p + *c++`, fmac) et produit final
  `s *= p` sans fmac. Essayé : ordres de déclarations et de rangements, `y` volatile ou en union,
  types de `k`, `else if`.
- **Non tentés** (usage) : `_xti` (724), `_xtostr` (1 756) et `xtostr_round_digits`, objet
  `_log10` (trois fonctions double), `_in_exps`, `_in_pows`, `__in_coss`, `_in_atans`,
  `_in_fmods`. Ils portent la même macro de classe que `_in_asins`/`_in_logs` (P9.381) ou sont
  gros.

## 4. Points à vérifier par l'agent principal

- `symbols/proofs.csv` : 2 preuves nouvelles (8C12C820, 8C12F66C).
- `functions.csv` nomme 8C12C820 `r11.libsh4nlfzn.a.__calcnpw` ; le `@addr` dit `_calcnpw`
  (comme `_stx`). `check_proofs_symbols.py` ne le signale pas.
- Noms locaux aux preuves : `_power_mant` (8C291650, absent de `globals.csv`), `_power_exp`
  (8C2916D0, `_power_data_8C2916D0`), `_its_tab` (8C2914E8), `in_log_sqrt2`/`in_log_nsqrt2`/
  `in_log_coef` (8C2914C0..8C2914E7). Candidats pour `globals.csv`.
- P9.380 ouvre une piste pour `_setsbit` (near de docs/193 : `bit / 8` par `__divls` hors
  boucle) : `int w = 8` n'est pas listé parmi ses essais sous cette forme exacte. Non repris
  (consigne).
- P9.381 est observé sur deux near seulement.
- `t[12]` dans `_power` : rôle d'origine inconnu (P9.382).

## 5. Contrôles et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1328 as expected: 1328 failed: 0
  errors: 0` ; `recompiled 13970` ; 30 contre-épreuves ; relocations 63 898 / 65 348.
- `python3 tools/check_proofs_symbols.py -v` : 13 929 fonctions prouvées, **0 contradiction**.
- Auto-contrôle : 20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi 24 (2 `@addr`,
  5 near, 4 patterns, 13 `@sym`), relus contre `functions.csv`, `globals.csv` et les pools de
  l'image : **20/20** conformes. Les deux `@sym` absents de `globals.csv` (8C2914E8, 8C2914C8)
  sont lus dans les pools de `_its` (+0x11C) et `_in_logs` (+0x128). Écartés par le tirage :
  `_calcfpow`, `_in_asins`, `_in_logs`, 8C291650.

## 6. Usage

Environ 0,6 M jetons (estimation), ~105 appels d'outils. Coût dominé par les essais de forme sur
`_its`, `_calcfpow` et les deux `_in_*`.
