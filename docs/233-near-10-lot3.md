# 233 — `near` SHC des îlots SSLeay (`dricas_*`), suffixe `L` et copies converties, lot 3 (phase 129)

_Chantier de `specs/128-near-10/`, US2, lot 3. Sous-agent SHC (5.1r13) ; l'agent principal intègre. 2026-12-09._

Cibles : les 28 `// near` des 19 fichiers `dricas_*.c` de la mission (`waveMail_convert_to_internal` exclue en
cours de lot : prouvée par NETSDK104 au lot 5). Mesure : copie du fichier où la `near` devient `@addr`,
`tools/mw_compare.py` (pool compris). Essais dans le brouillon `scratch-3/`, jamais dans `tests/`. Scripts et
meilleures formes gardés dans `../scratch/p129/lot3/` (hors dépôt).

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **2** : `x509_parse_algorithm_id` 21 → **0**, `x509_parse_attribute` 4 → **0** |
| `near` en baisse | 3 : `ssl_send_client_hello` 22 → **20** (artifice `&chlen;` retiré), `mp_add` 26 → **22**, `ssl_bn_div_word` 50 → **31** |
| Artifices retirés | 3 : deux écritures mortes `n = rem` et `&n;` (x509_parse_algorithm_id), `&n;` (x509_parse_attribute), `&chlen;` |
| Preuves perdues | 0 (`run_proofs.sh` : dricas_x509.c 25/25, dricas_ssl3_client.c 10/10, dricas_bn_add.c et dricas_bn_div.c sans échec) |
| Contradictions | 0 (`check_proofs_symbols.py --check`) ; les deux débuts sont dans `functions.csv` |
| Suffixe `L` (P9.1440) | balayage de chaque constante du corps, une à la fois, sur 21 `near` (~800 compilations) : **aucun effet** |
| Types des locales | balayage une locale à la fois (9 types entiers, avec et sans les `&x;`), 20 `near` (~1 400 compilations) : un seul effet utile (`&chlen;`) |
| `permute.py --types` | 10 recherches (6 à 20 min) : aucun gain recevable |
| Patterns versés | P9.1460 (prouvé), P9.1461 (observé) |

## Tableau

Écart avant = mesure de départ (identique à l'en-tête). « Var. » : variantes écrites à la main ; « Script » :
balayages par script (suffixe `L`, types, combinaisons) ; « Perm. » : minutes de `permute.py`.

| Adresse | Fonction | Avant | Après | Var. | Script | Perm. | Cause lue |
|---|---|---:|---:|---:|---:|---:|---|
| 8C230D30 | `x509_parse_algorithm_id` | 21 | **0** | 20 | 129 + 24 | 7 | copie `n` de `rem` : `int n` (copie convertie, non propagée), passée aux deux appels, sans `&n` (P9.1460) |
| 8C230E36 | `x509_parse_attribute` | 4 | **0** | 9 | 12 + 36 | 9 | même cause : `int n = t.len` passée à `asn1_get_tlv`, sans `&n` |
| 8C234BAC | `ssl_send_client_hello` | 22 | **20** | 8 | 144 + 54 | 20 | `&chlen;` superflu (P9.1461) ; restent `o` (r4, image r3) et l'ordre de l'écriture du défi |
| 8C236EFA | `ssl3_mac_md5` | 1 | 1 | 11 | 16 + 31 | 0 | `&seq.lo` tiré de r12 au lieu de la copie r6 de `q` ; `L` et casts de pointeur : sans effet |
| 8C237098 | `ssl3_mac_sha` | 1 | 1 | 0 | 165 | 0 | même octet ; suffixe `L` seulement |
| 8C2356B8 | `ssl2_get_server_hello` | 4 | 4 | 40 | 240 + 105 | 20 | `add #72,r4` hors du créneau du `jsr` ; types de `e`, `cid` : 4 ou pire ; `&v;` sans effet |
| 8C22FE70 | `ssl_bn_mul_word` | 6 | 6 | 8 | 40 + 4 | 20 | ordonnancement de tête ; `0L`, `1L`, `long` : sans effet |
| 8C239A76 | `wave_strstr_nocase_substring` | 7 | 7 | 0 | 48 + 4 | 0 | `n`/`end` échangés ; types et `&r;` : 7 |
| 8C232CEE | `des_pc2` | 9 | 9 | 5 | 40 | 20 | r13 et r10 sautés ; variables éliminées ajoutées (copies de `k0`, `c`, `t`, table) : 9 à 118 |
| 8C236882 | `ssl3_send_change_cipher_spec` | 11 | 11 | 0 | 8 + 14 | 6 | `p` dans r5, `buf[5]` par r14 ; `L` : 11 |
| 8C231CA0 | `ssl_verify_cert_chain` | 13 | 13 | 0 | 16 + 24 | 20 | adresses hissées r9/r12 échangées |
| 8C23024E | `asn1_time_to_seconds` | 14 | 14 | 42 | 96 + 105 | 9 | cases des toiles vidées (mon, day, hour) ; 365/366 hissés r12/r13 échangés |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 | 16 | 0 | 8 + 19 | 7 | ordre du chargement de 0x80 aux appels avec `ks[1]` |
| 8C22FF40 | `ssl_bn_lshift` | 24 | 24 | 8 | 48 + 9 | 0 | `p` dans r6 (non sauvé) dans l'image, r13 ici ; `register` : 32 à 47 |
| 8C22F498 | `mp_add` | 26 | **22** | 12 | 64 + 1 + 7 | 20 | `permute.py` réduit : `lp = b; sp = a;` dans le `else` et copie `c0 = carry` pour la somme ; restent `sp` (r10, image r12) et la toile de la 2e boucle |
| 8C22F530 | `mp_add_word` | 20 | 20 | 21 | 32 + 1 | 0 | `w` dans r14, `carry` dans r4 dans l'image (inverse ici) ; `register` requis (86 octets) |
| 8C22F7D8 | `ssl_bn_div_word` | 50 | **31** | 6 | 48 + 11 + 19 | 20 | `permute.py` réduit : copie `k = i` commune, `p` avant `qp`, `unsigned int top` reçu par une copie `int t2`, `s = s + 1` ; reste l'ordre de tête et la boucle |
| 8C22F966 | `ssl_word_mul` | 37 | 37 | 8 | 104 | 0 | l'image vide `v` en pile, ici `h` ; `register` sur h, l, t : 37 à 72 |
| 8C22F9BC | `ssl_dw_div_word` | 40 | 40 | 0 | 104 + 13 | 0 | balayages seulement |
| 8C237968 | `ssl_read_data` | 7 | 7 | 5 | 48 + 36 | 20 | `s->rbuf` de fin dans r11 (image r10) ; copies dans `rec`, `p`, `buf` : 93 à 96 ; permute : 5 avec deux temporaires (non versée, voir Points à trancher) |
| 8C237B76 | `ssl2_write_record` | 30 | 30 | 15 | 128 + 30 | 20 | l'image vide `keylen` (case @8 après `len` et `p`) et garde `cipher` en r8 ; sans `&keylen` : 111 |
| 8C236114 | `ssl3_generate_key_block` | 36 | 36 | 0 | 80 + 38 | 20 | balayages et permute 20 min : 36 |
| 8C230052 | `ssl_bn_rshift` | 97 | 97 | 21 | 64 + 8 | 0 | `a->d`, `r->d` relus à chaque tour (P9.1402) ; `L`, `long`, formes de boucle : 94 à 129 (94 : `i` non signé, boucle sans fin) |
| 8C23356A | `ssl_md5_transform` | 93 | 93 | 9 | 92 | 0 | pas 1 : x + T avant F ; forme R0 de SSLeay (`a += x + T + F`) canonisée par SHC |
| 8C235944 | `ssl2_send_client_master_key` | 236 | 236 | 0 | 0 | 0 | non reprise (grand écart, historique complet) |
| 8C23859C | `UA_Query` | 137 | 137 | 0 | 0 | 0 | non reprise (4 octets patchés, P9.1401) |

## Gains

### 8C230D30 `x509_parse_algorithm_id` (21 → 0)

- Lecture : la tête de l'image lit `t.len` dans r3, le copie dans r2 puis r5, range r3 dans la case de `rem` (@0) et
  r2 dans une autre case (@8), puis appelle `asn1_get_tlv` avec r5 sans relire. Au second appel : `rem` relu,
  copié dans r5 et rangé en @8. Dans les tests d'OID, `t.len` est rangée en @8 dans le créneau du `bf.s` et relue
  pour `memcmp`.
- Diagnostic : @8 est la case de vidage d'une variable de registre `n`, pas une locale à adresse prise. Sans `&n`,
  la case de vidage vient après les locales à adresse prise (`rem`, `cur`) : les trois cases de l'image. Mais avec
  `unsigned int n`, SHC propage la copie `n = rem` (n disparaît de la tête, 216 octets). Avec `int n`, la copie est
  convertie : SHC ne la propage pas, `n` reste une variable, vidée en pile et rangée à chaque définition.
- Forme versée : `int n;` ; `n = rem; if ((r = asn1_get_tlv(cur, n, &t2)) != 0)` deux fois ; tests inchangés
  (`(n = t.len) == 13 && waveMail_memcmp(oid, t.data, n) == 0`). Les artifices des phases 100 à 127 (`&n;`,
  écritures mortes signalées, `rem` passé à la place de `n`) sont retirés. MATCH, 25/25 dans `dricas_x509.c`.
- Sens : `n` reçoit une longueur ASN.1 (positive, inférieure à 2^31) ; passée au paramètre `unsigned int` de
  `asn1_get_tlv` ou `int` de `memcmp`, elle garde sa valeur.
- Chemin : `n` passé à l'appel donnait le code juste de la tête mais les cases fausses (`&n` le met en tête, P9.1381) ;
  la mesure sans `&n` (cases justes, rangements absents), puis le balayage des types de `n` (`int`, `long` : 0 ;
  `unsigned long` : 216).

### 8C230E36 `x509_parse_attribute` (4 → 0)

- Même lecture : l'image copie `t.len` (r2 → r5), range la copie en @4 (après `type`, seule locale scalaire à
  adresse prise) et la passe à l'appel. Forme versée : `int n;` ; `n = t.len; if ((r = asn1_get_tlv(t.data, n,
  &t2)) != 0)`, sans `&n`. MATCH. `unsigned int n` sans `&n` : 272 ; `int n` avec `&n` : 153.

### 8C234BAC `ssl_send_client_hello` (22 → 20)

- Le balayage des types, sans les `&x;`, montre que `&chlen;` (phase 109) ne sert plus : `chlen` reste en pile sans
  lui, et les cases de `msg + 2` et de `need` prennent l'ordre de l'image. 22 → 20, un artifice de moins.
- Restent `o` dans r4 (image r3) et l'écriture du défi (l'image range `*p` avant de calculer `s->challenge + t`).
  `permute.py` 20 min depuis la forme versée : 15 octets avec `unsigned char t` (type court, `extu` de trop, refusé
  comme en phase 127).

### 8C22F498 `mp_add` (26 → 22)

- `permute.py --types` 20 min (graine 12915, ~2 200 essais) : 22 octets. Réduit à la main (7 combinaisons) à deux
  changements : dans la branche `else`, `lp = b;` avant `sp = a;` (ordre de deux affectations indépendantes) ; dans
  la première boucle, `c0 = carry; s = c0 + x;` (copie lue avant toute écriture de `carry`). L'ordre des
  déclarations trouvé aussi par `permute.py` est sans effet ; chacun des deux changements seul : 30.
- `ns` passe dans r11 comme l'image. Restent `sp` dans r10 (image r12, l'image laisse r10 libre) et la 2e boucle
  (compteur r7, somme r12 dans l'image). Copies `c0`, `yy` ou `x` dans la 2e boucle : 22 ou 136.

### 8C22F7D8 `ssl_bn_div_word` (50 → 31)

- `permute.py --types` 20 min (graine 12932, 24 756 essais) : 31 octets, dont un prototype `ssl_bn_fix_top(BN *,
  unsigned char)` (refusé : inutile, et le type du paramètre d'un appelé n'a pas à changer). Réduit à la main
  (19 combinaisons) à quatre changements, tous nécessaires : `k = i;` puis `p = a->d + k; qp = q->d + k;` (le
  pointeur de lecture calculé d'abord, comme l'image) ; `unsigned int top` reçu par une copie `int t2 = a->top`
  (copie convertie, P9.1460) ; `s = s + 1` au lieu de `s++`. Sans la copie `t2` : 35 ; sans `s = s + 1` : 49.
- Sens : `top` est un nombre de mots positif ; `i = top - 1` vaut la même chose (y compris `-1` pour `top == 0`) ;
  `k` est lue avant toute écriture de `i`.
- Reste : `p` vidé en pile et `qp` dans r8 comme l'image ; mais l'ordre des deux arguments de
  `ssl_bn_lshift_self` (r5 avant r4 dans l'image), `i` calculé dans r4 puis copié dans r10 (ici r10 direct), et
  l'ordre de la relecture de `p` autour de l'empilement du 5e argument dans la boucle.

## Formes acceptées et leur sens

- `int n` copie d'une longueur `unsigned int` (ASN.1, positive) passée aux appels : même valeur ; moins d'artifices
  qu'avant (deux `&n;` et deux écritures mortes retirés).
- `&chlen;` retiré : forme plus simple.
- `mp_add` : ordre de deux affectations indépendantes ; copie `c0 = carry` lue avant l'écriture de `carry` (même valeur).
- `ssl_bn_div_word` : copies `k = i` et `t2 = a->top` (convertie en `unsigned int top`), `s = s + 1`, ordre de `p` et `qp`.
- Aucun pragma, aucun `volatile`, aucune structure locale, aucun `@flags` changé, aucune écriture morte ajoutée.

## Suffixe `L` et macros SSLeay (mission P9.1440)

- Balayage `lsweep.py` : chaque constante entière du corps reçoit `L`, une à la fois, sur 21 `near` (les listes
  d'initialisation de `ssl3_mac_sha` comprises au premier passage) : aucun écart ne change. P9.1440 n'agit que sur
  une lecture de mémoire convertie (élément de tableau dans une soustraction) ; aucune autre `near` n'a cette forme.
- Recensement : les `near` où l'image lit plus ou moins de fois que SHC sont `x509_parse_algorithm_id`,
  `x509_parse_attribute` (SHC relit : levées par P9.1460, même famille que P9.1440 : une valeur convertie n'est pas
  confondue avec l'original), `ssl_bn_rshift` (P9.1402) et `ssl2_send_client_master_key`.
- Les îlots `dricas_bn_*` ne sont pas le code de SSLeay (pas de `BN_ULONG`, `mul_add`, `LBITS`) : ce sont des
  routines à demi-mots propres. `ssl_md5_transform` est une boucle sur une table `T[1..64]` (style RFC 1321) ; la
  forme `a += x + T + F` des macros de SSLeay ne change rien (SHC canonise la somme). `ssl3_send_change_cipher_spec` :
  formes `s2n` déjà essayées en phase 128 ; `L` sur chaque constante : 11.

## Impasses (lectures nouvelles)

- **`ssl3_mac_md5`** : `q2 = q + 1L`, `(long)q + 4L`, champs de `SEQ` en `long` avec casts, masques `& 0xffL` et
  décalages `24L` (formes `l2n`) : 1 ou 46.
- **`ssl2_get_server_hello`** : 7 types de `e` × 5 places de `cid` : 4 au mieux ; sans `cid` : 485 et plus.
- **`asn1_time_to_seconds`** : les cases de `mon`, `day`, `hour` sont celles de toiles vidées ; 27 jeux de types,
  noms neufs pour le bloc du fuseau, condition d'année bissextile inversée ou `366L` : 14 partout.
- **`ssl_bn_rshift`** : `L` et `long` sur l'indice, `words`, `i`, masques `0xffffffffL`, `continue`, ternaire, ordre
  de la tête : 96 à 129. `i` non signé : 94, mais la boucle `i >= 0` ne finit plus (refusé).
- **`mp_add_word`** : `carry` en `int`, `unsigned`, `long`, `register` sur `w` et `x` (16 jeux), somme dans une
  locale `s` comme `mp_add` : 20 au mieux.
- **`ssl_bn_div_word`** : `p` calculé avant `qp` (ordre de l'image) : 53, l'allocation ne suit pas.
- **`ssl2_write_record`** : sans `&keylen`, `keylen` prend r8 et `cipher` est vidé (111) ; l'image fait l'inverse.
- **`des_pc2`** : cinq variables éliminables ajoutées (copies des sorties, de `c` et `d`, du décalage, de la
  table, du retour) : 9 à 118.

## Dépassements

- Variantes écrites à la main : au plus 42 par fonction (`asn1_time_to_seconds`).
- Balayages de script : `x509_parse_algorithm_id` 153 (combinaisons de tête, de tests et de types, puis 24
  `lsweep`), `ssl2_get_server_hello` 345 (240 types + 105 `L`) : **dépassement de 45** au-delà de 300 pour
  cette fonction (balayages automatiques des types et des constantes, sans gain).
- `permute.py` : au plus 20 min par fonction (plafond 30). Les recherches de 3 000 essais (premier passage) se sont
  arrêtées entre 6 et 9 min.

## Points à trancher

1. `x509_parse_algorithm_id` et `x509_parse_attribute` : `int n` (copie convertie d'une longueur non signée) au lieu
   de `unsigned int n` avec `&n;` et écritures mortes. Même sens ; moins d'artifices. À accepter.
2. `ssl_send_client_hello` : `&chlen;` retiré (22 → 20).
3. P9.1460 suggère un essai général : partout où une `near` garde une copie par `&x;` ou une écriture morte,
   essayer la copie dans un type converti (`int` ← `unsigned`) et sans `&x`.
4. `ssl2_get_server_hello` : `&v;` est sans effet (4 avec ou sans) ; laissé tel quel.
5. `mp_add` (copie `c0 = carry`) et `ssl_bn_div_word` (copies `k`, `t2`, `s = s + 1`) : formes réduites de permute, même sens. À relire.
6. `ssl_read_data` 7 → 5 possible (forme permute à deux temporaires, voir plus bas) : non versée.
7. 8C238FEA `waveMail_convert_to_internal` : non touchée (prouvée par le lot 5).

## Derniers permute (fin de lot)

- `ssl_bn_lshift` 24, `ssl_word_mul` 37, `mp_add_word` 20, `ssl_dw_div_word` 40 : 20 min chacun, sans gain.
- `mp_add` : 20 + 10 min (30, au plafond), reste 22. `ssl_bn_div_word` : 20 + 10 min, reste 31.
- `ssl_bn_mul_word` 6, `ssl3_generate_key_block` 36 : 20 min, sans gain.
- `ssl_read_data` : 20 min, 5 octets avec `int` temporaire pour `s->nread` au premier test et copie `unsigned`
  de `len` avant `s->nread = n - len`. Même famille que la forme à deux temporaires des phases 119 à 123,
  jamais versée. Lue sous P9.1460 (copies converties), elle pourrait être acceptable. Non versée ici : à trancher.

## Auto-contrôle

- `tools/run_proofs.sh` sur `dricas_x509.c` (25 fonctions identiques) et `dricas_ssl3_client.c` (10) : 0 échec ;
  aucune `@addr` existante perdue.
- `python3 tools/check_proofs_symbols.py --check` : 0 contradiction.
- Tirage de 20 étiquettes `@addr` au hasard (graine 2026) parmi les 35 des deux fichiers touchés, chacune lue dans
  la sortie de `mw_compare.py` : **20/20 MATCH**.
- Relecture du sens des deux formes versées (`int n` : longueur positive, même valeur aux paramètres) et de la
  suppression de `&chlen;` (aucune instruction de plus ; `chlen` reste en pile).
- Les en-têtes des `near` non levées ne changent pas (écarts remesurés au départ : identiques aux en-têtes).
