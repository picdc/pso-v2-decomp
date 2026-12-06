# 223 — SHC, lot 2 : les `near` de l'objet SSL (phase 119)

_Chantier de `specs/118-shc-8/`. Un sous-agent sur les 15 fichiers `dricas_*` du lot 2 ;
l'agent principal intègre. 2026-12-06._

## Bilan

Le lot porte 32 lignes `// near` (30 adresses : `ssl_dw_add` et `ssl_dw_sub` sont dans deux
fichiers).

| État | Lignes `near` | Adresses |
|---|---:|---:|
| Passées à `@addr` | 8 | 6 |
| Écart réduit, toujours `near` | 12 | 12 |
| Écart inchangé | 12 | 12 |

- Passées : 8C22F92A `ssl_dw_add` et 8C22F94A `ssl_dw_sub` (dans `dricas_bn_dword.c` et
  `dricas_bn.c`), 8C22FFC4 `ssl_bn_shl_words`, 8C233550 `ssl_md5_init`, 8C233A36 `ssl_md5_update`,
  8C233ED0 `rc4_crypt`.
- `dricas_md5.c` passe de 1 à 3 fonctions prouvées sur 4 (`@unit-partial` mis à jour) ; l'objet
  RC4 de `dricas_rc4.c` (8C233E38-8C233F34) est entièrement prouvé.
- Écart total des 24 `near` restantes : voir le tableau ; les plus gros reculs d'écart sont
  `ssl_md5_transform` (1066 → 130), `ssl_bn_mul` (177 → 27), `des_pc1` (185 → 106),
  `mp_add_word` (76 → 22).
- Aucune `@addr` existante ne tombe : `tools/run_proofs.sh` sur les 13 fichiers modifiés, tous
  « as expected » (§4).
- Aucun `@flags` changé. Aucun pragma, aucun `volatile`, aucune structure locale.
- Une seule écriture admise sous commentaire : l'expression morte `&n;` de `ssl_bn_mul`
  (P9.913, P9.1025), dans une `near`.
- Patterns versés dans docs/45 : P9.1020 à P9.1029, avec leurs lignes d'index.

Quatre leviers ont servi :

1. **Remettre une fonction à la bonne taille libère ses voisines.** Les objets SHC partagent un
   pool et des `bsr`. `ssl_md5_transform` à 1228 octets fait passer `init` et `update`.
   `ssl_dw_add` à la bonne taille remet les `bsr` de `ssl_dw_div_word`.
2. **Lire le flux de données de l'image** plutôt que réordonner les déclarations
   (`ssl_bn_mul` : 177 → 52 octets).
3. **Balayage `register`, une locale à la fois** (P9.1028) : six fonctions améliorées en une passe.
4. **`permute.py`, relu à la main** : `rc4_crypt` prouvé, cinq gains (copies, ordre
   d'instructions indépendantes, P9.1029). Mais 13 « meilleurs » sur 26 changeaient le sens
   (§2, point 2).

## 1. Tableau

Écart en octets, mesuré par `tools/mw_compare.py` (la `near` passée en `@addr` dans une copie).
« Var. » : variantes écrites à la main (compilations du brouillon, arrondies). « Perm. » : minutes
de `tools/permute.py` (`--jobs 4 --iters 1000000 --max-minutes 10`).

| Adresse | Nom | Avant → après | Var. | Perm. | Forme qui a marché, ou cause de l'impasse |
|---|---|---|---:|---:|---|
| 8C22F92A | `ssl_dw_add` | 2 octets de taille → 0 | ~60 | 0 | retenue `int`, somme affectée dans le `return` (P9.1020) |
| 8C22F94A | `ssl_dw_sub` | 4 octets de taille → 0 | ~15 | 0 | même forme en soustraction (P9.1020) |
| 8C22FFC4 | `ssl_bn_shl_words` | 5 → 0 | ~16 | 0 | `r->top = n; r->top += words;` (P9.1021) |
| 8C233550 | `ssl_md5_init` | 4 → 0 | 0 | 0 | effet de la taille juste de `ssl_md5_transform` (pool du milieu) |
| 8C233A36 | `ssl_md5_update` | 2 → 0 | 0 | 0 | effet de la taille juste de `ssl_md5_transform` (`bsr`) |
| 8C23356A | `ssl_md5_transform` | 1066 → 130 | ~32 | 10 | `for (j = 0; j < 16; j = j + 4)` rend la taille (P9.1022) ; restent les emplacements de `aa`/`cc`, l'ordre des pas 1 et 4, r8/r10 de la dernière boucle ; le meilleur de permute (109) passe `(short)d` à `F`, rejeté (131 sans le cast) |
| 8C22FD9C | `ssl_bn_mul` | 177 → 27 | ~47 | 10 | flux de l'image ; `n = bn; &n;` (P9.1025) ; `register unsigned long *rp` (P9.1028) ; puis permute : `long w` copié dans `wc` pour `ssl_word_mul` (P9.1029), `bp`, `rp`, `j` affectés avant `c = *rp` ; reste l'adresse sortie de la boucle (P9.1023) |
| 8C22F530 | `mp_add_word` | 76 → 22 | ~21 | 10 | `register` sur x, carry, n (P9.1024) ; reste n en r14 contre la somme ; le meilleur de permute (8) lit `y` et `x` avant de les écrire, rejeté (22 une fois l'ordre remis) |
| 8C22F966 | `ssl_word_mul` | 71 → 50 | ~46 | 10 | `int c; *lo = l; c = l < v;` rend la taille 86 ; `register unsigned long u` (P9.1028) ; restent b >> 16 et a >> 16 ; le meilleur de permute (31) lit `v` avant de l'écrire, rejeté (72 octets une fois l'ordre remis) |
| 8C22FF40 | `ssl_bn_lshift` | 45 → 24 | ~23 | 10 | `i = words; while (i--) *p++ = 0; c = 0;` ; puis permute : `len` calculé après `p` et `q`, `rb` après `i = a->top` (ordre des instructions indépendantes) ; restent les registres |
| 8C22F9BC | `ssl_dw_div_word` | 77 → 51 | ~48 | 10,7 | `bsr` justes par la taille de `ssl_dw_add` ; `register unsigned long qh` (P9.1028) ; puis permute : copie `register cr = c` utilisée pour `ch`, `cl` et les deux `ssl_dw_sub` (P9.1029) ; restent mh/ml et q/rem en pile |
| 8C22F7D8 | `ssl_bn_div_word` | 63 → 61 | ~23 | 10 | `qp` calculé avant `p` ; l'image garde le pointeur de a en pile, celui de q en r8 ; le meilleur de permute (38) change le type de `qw` et l'ordre de la boucle, rejeté |
| 8C22F498 | `mp_add` | 45 → 43 | ~24 | 10 | `x += (y = *lp++)` ; l'image saute r10 et lit `*sp` avant `*lp` ; le meilleur de permute (23) écrit `*r++ = s` avant de calculer s, rejeté (134 octets une fois l'ordre remis) |
| 8C22FE70 | `ssl_bn_mul_word` | 39 → 20 | ~25 | 10 | copies `register hc = hi; c = hc;` et `c1 = c; c2 = c1;` avant `ssl_dw_add` (trouvées par permute, renommées, P9.1029) ; son pool suit celui de `ssl_bn_mul` (P9.1023) |
| 8C2327D0 | `ssl_bn_to_bytes` | 4 → 4 | ~25 | 10 | r13 contre r12 ; le meilleur de permute (1 octet) ne garde pas le sens (`d` jamais avancé), rejeté |
| 8C233D5A | `ssl_random_seed` | 2 → 2 | ~7 | 10 | ordre des adresses hissées (r11/r12) ; ordre des `extern`, virgule, séparation sans effet |
| 8C233DCE | `ssl_random_stir` | 10 → 10 | ~6 | 10 | ordre du pool commun avec `ssl_random_seed` |
| 8C230E36 | `x509_parse_attribute` | 4 → 4 | 0 | 10 | t.len relu dans r2 puis copié en r5 ; permute sans gain |
| 8C23024E | `asn1_time_to_seconds` | 14 → 14 | 3 | 10 | registres de la fin ; le meilleur de permute (11) lit une variable non initialisée, rejeté |
| 8C232CEE | `des_pc2` | 9 → 9 | 6 | 10 | permute sans gain ; l'image saute r13 et r10 (deux locales éliminées), ici r12 et r10 ; variables de décalage, ordres, types : pires ou égaux |
| 8C2300D4 | `ssl_bn_sub_word` | 12 → 12 | 0 | 10 | ordonnancement du prologue ; le meilleur de permute (10) lit une variable non initialisée, rejeté |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 → 16 | ~10 | 10 | r3 réutilisé pour 0x80 au deuxième appel ; formes de `ks[1]` et `iv` canonisées par SHC ; permute sans gain |
| 8C231CA0 | `ssl_verify_cert_chain` | 17 → 14 | 3 | 10 | copie `register unsigned char *e; e = next; n = e - q;` (trouvée par permute, renommée) ; reste la permutation r9/r12/r13 |
| 8C230D30 | `x509_parse_algorithm_id` | 24 → 24 | ~14 | 10 | emplacements de pile triés par usages (P9.1026) ; le meilleur de permute (15) retire les accolades d'un `if` (fonction de 22 octets), rejeté ; ordre des déclarations et `register r` seuls : 24 |
| 8C2308E8 | `asn1_get_utctime` | 34 → 34 | ~21 | 10 | les formes à retours anticipés font 76 octets et cassent les voisines du pool ; le meilleur de permute (14) insère une affectation sous un `if` sans accolades, rejeté |
| 8C233ED0 | `rc4_crypt` | 34 → 0 | ~13 | 0,6 | `register int y` au lieu d'`unsigned int y`, trouvé par permute (P9.1027) |
| 8C22FAD4 | `ssl_bn_mod_exp` | 139 → 139 | ~16 | 10 | compteur de bits en r13, acc.top en pile ; `register k` : 276 octets ; le meilleur de permute (102) n'avance plus `p` (copie décrémentée à sa place), rejeté (183 une fois corrigé) |
| 8C230052 | `ssl_bn_rshift` | 100 → 97 | ~45 | 10 | `register unsigned int bits` (P9.1028) ; l'image relit `a->d` et `r->d` à chaque tour mais réduit `4 * i` ; une boucle en `goto` relit les bases mais ne réduit plus (93 octets, non retenu) ; le meilleur de permute (70) écrit `r->top` et `len` avant de les calculer, rejeté |
| 8C232C28 | `des_pc1` | 185 → 106 | ~15 | 10 | `register unsigned long c` (P9.1028) ; puis permute : copies `lc = l`, `rc = r` (int), `tq = t` pour les `PERM_OP`, `HPERM_OP(d)` avant `HPERM_OP(c)` (indépendants : chacun réécrit t d'abord) ; l'image n'utilise aucun registre sauvé |
| 8C232ACC | `des_set_key` | 192 → 192 | ~42 | 10 | décalage en r3 contre r4 et `j` en `unsigned char` (phase 108) ; balayage `register` : 181 octets mais 4 octets de trop ; le meilleur de permute (92) passe `c` et `d` tronqués à un octet à `des_pc2`, rejeté |

## 2. Points à trancher

1. **8C22FFC4 `ssl_bn_shl_words` n'est pas dans `symbols/functions.csv`** ni dans les fichiers de
   noms. La fonction est la cible du `bra` de `ssl_bn_lshift`. `check_proofs_symbols.py` ne signale
   rien (0 contradiction), mais l'adresse prouvée n'a pas d'entrée. À ajouter par l'agent principal
   (`function-bounds.csv` puis `sdk-analysis-names.csv`), comme 8C2300D4 en phase 112. Je n'ai rien
   écrit dans `symbols/`.
2. **`permute.py` peut changer le sens.** 13 « meilleurs » sur 26 recherches sont faux ; tous
   rejetés après relecture. `log.csv` et `summary.txt` les affichent comme des gains ; seule la
   revérification d'un MATCH protège.
   - Variable lue avant d'être écrite : `ssl_bn_to_bytes` (1 octet, pointeur jamais avancé),
     `asn1_time_to_seconds` (11), `ssl_bn_sub_word` (10), `ssl_word_mul` (31), `mp_add_word` (8),
     `ssl_bn_rshift` (70).
   - Instruction insérée sous un `if` sans accolades : `x509_parse_algorithm_id` (15),
     `asn1_get_utctime` (14). La mutation « copie dans une temporaire » devrait ajouter des
     accolades.
   - Écriture déplacée avant le calcul de sa valeur : `mp_add` (23), `ssl_bn_div_word` (38, avec
     `qw` en `short`).
   - `*t--` sur une copie au lieu de `*p--` : `ssl_bn_mod_exp` (102).
   - Arguments tronqués par un cast : `des_set_key` (92), `ssl_md5_transform` (109).
   À trancher : corriger ces mutations dans `tools/permute.py` (chantier US1, docs/223-shc-8-tools).
3. **`ssl_bn_mul_word` dépend du pool de `ssl_bn_mul`** : il est passé de 39 à 43 octets avec la
   nouvelle forme de `ssl_bn_mul`, puis à 20 avec des copies (P9.1029). À régler ensemble si l'adresse
   hissée de `ssl_bn_mul` est trouvée (P9.1023).
4. **`ssl_bn_rshift` en `goto`** : 93 octets contre 97, mais la boucle n'est plus la forme
   naturelle. Non retenu ; à décider si l'on préfère l'écart le plus petit.
5. **Commentaire `near` de `ssl_random_stir`** : il disait 2 octets ; la mesure donne 10 (fichier
   non modifié avant la phase). Corrigé en 10.

## 3. Écarts aux consignes

- Aucun écart aux règles de preuve.
- Plafonds : au plus 2 recherches `permute.py` du lot en parallèle (deux files en série, puis une
  troisième pour `ssl_md5_transform`), 10 minutes par `near` (une recherche a duré 10,7 min, fin
  d'un lot de candidats). Variantes manuelles : ~60 au plus (`ssl_dw_add`), sous 100 partout.
- Le balayage `register` (P9.1028) est un script de brouillon : 5 à 42 variantes par fonction,
  comptées dans « Var. ».
- Les deux files ont relu le fichier courant au départ de chaque fonction ; une recherche lancée
  avant une modification a donc travaillé sur l'ancienne base (`ssl_bn_mul_word`, `mp_add`).

## 4. Vérification

- `tools/run_proofs.sh` sur les 13 fichiers modifiés : 13 « as expected », 0 échec, 76 fonctions
  identiques à l'octet (dont les 8 `@addr` nouvelles).
- `tools/check_proofs_symbols.py` : 0 contradiction (8C22FFC4 n'a pas de ligne, point 1 du §2).
- Chaque commentaire `// near` porte l'écart mesuré à la fin du lot (contrôle par script).
- Aucun processus laissé : les trois files `permute.py` sont finies.

## 5. Auto-contrôle

20 lignes du tableau tirées au hasard (graine 2026, `random.Random(2026).sample`). Pour chacune,
l'écart « après » est remesuré sur le fichier du worktree (`mw_compare.py` pour une `@addr`, la
`near` passée en `@addr` dans une copie sinon).

Résultat : **20/20 conformes** (8C233550, 8C22F9BC, 8C233DCE, 8C230052, 8C2300D4, 8C232ACC,
8C22F530, 8C232CEE, 8C231CA0, 8C230E36, 8C22FE70, 8C23024E, 8C233ED0, 8C233D5A, 8C2327D0,
8C2308E8, 8C22F92A, 8C22FF40, 8C22F94A, 8C22F7D8).
