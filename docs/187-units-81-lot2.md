# Phase 84, lot 2 : îlot SHC `dricas_auth`, algorithmes standard

Spec : `specs/083-mix-1/` (US3). Worktree `phase84-2`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single` (P9.1). Suite de [186](186-units-80-lot4.md).

## 0. Résumé

- **22 fonctions prouvées** de plus dans l'îlot (48 → 70 sur 298), dans 5 fichiers nouveaux. Trois
  objets complets : SHA-1 (10/10), RSA (6/6), et RC4 à 2/3.
- 23 fonctions écrites restent en `// near` avec leur écart (MD5 4, aléatoire 5, RC4 1, DES 13) ;
  4 fonctions absentes de `functions.csv` sont écrites sans `@addr` (§2, §6).
- docs/45 : P9.120 à P9.125 (6 patterns) et 6 lignes d'index après la ligne P9.88.
- Contrôles : §7. `symbols/proofs.csv` n'est pas touché.

## 1. Objets traités

| Plage | Objet | Source de référence |
|---|---|---|
| 8C2343CC-8C2348A8 | SHA-1 | SHS de Peter Gutmann (shs.c) : A..E globaux, sous-tours en fonctions `(i, W)` |
| 8C233E38-8C233F34 | RC4 | algorithme public ; clé répétée dans un tampon local de 300 octets |
| 8C233F34-8C2343CC | RSA | RSAREF `rsa.c` modifié (bourrage `generate % 255 + 1`, codes 100/200/0x12C) |
| 8C233BBC-8C233E38 | aléatoire | état de 40 octets ; mélange SHA-1 puis RC4 ; graine time/localtime/compteur |
| 8C233550-8C233BBC | MD5 | RSAREF pour init/update/final ; transform en quatre boucles, table T de 1 à 64 |
| 8C232828-8C23337C | DES, 3DES CBC | PERM_OP/HPERM_OP de SSLeay, f par table SP, PC2 par table d'indices |

Frontières : chaque objet appelle les autres par `jsr` (aléatoire → SHA-1 et RC4, RSA → aléatoire et
grands entiers) et ses propres fonctions par `bsr`. Le DES (avec le CBC) est un seul objet.

## 2. Fichiers créés

| Fichier | Objet | Prouvées | `// near` | Non répertoriées |
|---|---|---:|---:|---|
| `dricas_sha1.c` | SHA-1 | 10 | 0 | |
| `dricas_rsa.c` | RSA | 6 | 0 | |
| `dricas_rc4.c` | RC4 | 2 | 1 | |
| `dricas_random.c` | aléatoire | 1 | 5 | 8C233D52 |
| `dricas_des.c` | DES | 3 | 13 | 8C233080, 8C233094, 8C233230 |
| `dricas_md5.c` | MD5 | 0 | 4 | |
| **Total** | | **22** | **23** | 4 |

`ssl_random_bytes_needed` (prouvée en [186](186-units-80-lot4.md)) est recopiée sans `@addr` dans
`dricas_random.c` pour la place de l'objet. Les fonctions absentes de `functions.csv` portent un nom
local (`ssl_random_clear`, `ssl_des_cbc_restart`, `ssl_des3_cbc_init`, `ssl_des3_cbc_restart`) sans
`@addr`. Noms des fonctions et `@sym` : ceux de `symbols/functions.csv` et `globals.csv`.

## 3. Ce qui a fait correspondre

- **SHA-1** : forme de Gutmann presque telle quelle. Deux réglages : `S(1, expr)` avec l'expression
  dupliquée dans `sha1_expand_word` (P9.121), et le test de boutisme par le demi-mot bas d'un `long`
  global (P9.122).
- **RSA** : `else if` pour le second test de longueur (P9.120) ; deux `if` au lieu de `||` avec `i++`
  dans les déchiffrements (P9.125) ; `while ((b = blk[i++]) == 0xff) ; if (b != 0)` ; ordre de
  déclaration des BN (`m, c, e, n`, P9.60).
- **RC4** : tampon de clé de 300 octets (cadre 0x134), `j = (j + S[i] + K[i]) % 256` avant
  `t = S[i]` ; appel à `_modls` vérifié par `@sym`.
- **Aléatoire** : `SHS_INFO` déclaré avant `RC4_CTX` (P9.60) ; `ssl_random_init` prouvée.
- **DES** : `des_reverse_bits`, `des_f` (ordre naturel des huit tables SP) et `des_final_permutation`
  prouvées du premier coup.

## 4. Impasses (formes essayées)

- **`ssl_md5_transform`** (1 188 octets) : l'image ne réduit pas `x[i+k]` et `T[i+k]` en pointeurs et
  lit `block[j+3]` par `(j+3)+block` (P9.123). Essayé : int/unsigned/short/char pour les indices,
  décodage par `j < 64`, `i < 16`, pointeur, `x[j >> 2]`, copies `aa..dd`, pointeur local sur `state`,
  `-size`, `-speed`, `-loop`, versions 5.0r26 à 5.1r08. `ssl_md5_init`, `ssl_md5_update` et
  `ssl_md5_final` ne diffèrent que par le pool et les `bsr` décalés par le transform.
- **`ssl_random_digest`** : 2 octets de moins ; l'image calcule `&sha` dans r4 puis `mov r4,r5` avant
  `rc4_set_key`. Essayé : clé en variable, `&sha`, `&sha.digest[0]`, sans transtypage, prototype
  ancien, structure commune, versions, `-size`, `-speed`, `tools/permute.py` (3 000 essais, rien).
  Les cinq autres fonctions de l'objet en héritent (bsr, pool). En plus, `ssl_random_update` et
  `ssl_random_generate` finissent leur boucle par `cmp/hi` sur `&state[-1]` (SHC : `cmp/hs` sur
  `&state[0]`) : pointeurs, `do/while`, `while (i--)`, `i > -1`, `i` de 16 à 1, types essayés.
- **`rc4_crypt`** : taille juste ; l'image copie la base de r0 dans r13 et lit `S[y]` indexé par r0.
  Essayé : 16 couples de types `x/y/t`, pointeurs `p/q`, ordre des écritures, permute.py (3 000 essais).
- **DES** : `des_initial_permutation` (sorties rangées en pile dans l'ordre inverse : six formes, K&R) ;
  `des_set_key`, `des_pc2`, `des_encrypt_rounds` (P9.123 ; neuf formes de boucles, 48 ordres de
  déclarations, quatre formes de `pc2`, types, options, versions 5.0r10 à 5.1r11) ; `des_pc1` (l'image
  met chaque étape dans un nouveau registre) ; `des_cbc_decrypt` (boucle interne mixte). Huit autres
  fonctions ne diffèrent que par des `bsr` décalés (§2 du fichier).
- **`ssl_bn_cmp_words`** (reprise de 186) : la forme à pointeurs et `while (i-- >= 0)` ramène l'écart de
  66 à 26 octets (l'image met le compteur dans r7, SHC dans r14). Non versée : `dricas_bn.c` n'est pas
  modifié.
- **Non tentés** : grands entiers hors feuilles (~25 fonctions, plusieurs objets liés par `jsr`),
  ASN.1/X.509, magasin racine (`ssl_castore_*`), protocole SSL (~200 fonctions), miniwave hors
  feuilles, module temps.

## 5. Version et options

- 5.1r13 avec `-fpu=single` partout ; aucun objet ne demande `-size` (SHA-1, RSA, RC4, DES essayés
  avec et sans : mêmes octets ou moins bons).
- `-macsave=0` : neutre sur les objets traités, qui ne multiplient pas. La vérification demandée sur un
  objet qui multiplie (grands entiers, `ssl_word_mul`) reste à faire.
- P9.123 laisse ouverte l'hypothèse d'un autre réglage du compilateur pour MD5 et DES ; aucune option
  ni version disponible ne le reproduit.

## 6. Points à vérifier par l'agent principal

- **Fonctions absentes de `functions.csv`** : 8C233D52 (memset de l'état aléatoire, 8 octets),
  8C233080 (IV initial DES), 8C233094 (init 3DES : deux `des_set_key` sur la même clé, copie de la
  première table), 8C233230 (IV initial 3DES).
- **Global 8C2ED318** : `sha1_byte_reverse_data_8C2ED318` est lu comme le demi-mot bas d'un `long`
  (0x00005040) ; un nom de test de boutisme irait mieux.
- **3DES** : `ssl_des3_cbc_init` fait E(K) D(K) E(K) avec la même clé (équivaut à un DES simple) :
  à confirmer par l'appelant.
- **`sha1_final`** inverse `data` (20 octets) et non `digest` à la fin : bogue de la source d'origine
  ou usage voulu par l'appelant.
- `symbols/proofs.csv` non mis à jour (consigne).

## 7. Contrôles

- `tools/run_proofs.sh tests/mwshc/shc/dricas_*.c` : 17 fichiers, 0 échec, 70 fonctions (48 + 22),
  54 relocations sur 55 vérifiées.
- `tools/run_proofs.sh` complet depuis le worktree : `files: 1279 as expected: 1279 failed: 0
  errors: 0` ; `recompiled 13535` ; 30 contre-épreuves ; relocations 60 723 / 62 104.
- `python3 tools/check_proofs_symbols.py -v` : 13 500 fonctions prouvées, **0 contradiction**, 0
  exception périmée ; aucune ligne « à relire » dans l'îlot.

## 8. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 22 prouvées (`random.seed(2026)`, `random.sample`), relues contre
`symbols/functions.csv` (adresse, nom) et recomparées (`mw_compare.py`) : **20/20** conformes.
Tirage : `sha1_round_f3`, `rc4_expand_key`, `ssl_rsa_public_op`, `des_reverse_bits`,
`des_final_permutation`, `sha1_byte_reverse`, `ssl_rsa_private_decrypt`, `ssl_rsa_public_encrypt`,
`sha1_final`, `sha1_update`, `rc4_set_key`, `ssl_random_init`, `ssl_rsa_public_decrypt`, `des_f`,
`ssl_rsa_private_op`, `sha1_expand_word`, `sha1_round_f4`, `sha1_transform`, `sha1_init`,
`sha1_round_f1`.

## 9. Usage

Environ 0,9 M jetons (estimation), ~150 appels d'outils. Coût dominé par MD5 transform, l'objet
aléatoire et le DES.
