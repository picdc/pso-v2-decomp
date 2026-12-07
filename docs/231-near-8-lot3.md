# 231 — `near` SHC à petit écart, lot 3 (phase 127)

_Chantier de `specs/126-near-8/`, lot 3. Sous-agent SHC ; l'agent principal intègre. 2026-12-07._

Cibles : 18 `near` SHC de 1 à 16 octets (`t3.txt`), dans 13 fichiers (`lot3.txt`). Puis, en fin de liste,
deux des cibles plus larges des mêmes fichiers (`x509_parse_algorithm_id`, `ask_dic_parse_words`).

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **0** |
| `near` en baisse | 2 : 8C22FE70 `ssl_bn_mul_word` 9 → 6 ; 8C230D30 `x509_parse_algorithm_id` 24 → 21 (cible large) |
| Preuves perdues | 0 (`tools/run_proofs.sh` : 13/13 fichiers, 177 fonctions identiques avant et après) |
| Recherches `permute.py` (`--jobs 2`, deux au plus en même temps) | 3, 37 min : `ssl_bn_mul_word` 12 min (graine 12701, 13 154 essais) + 10 min (12703, 12 225 essais) : 6 ; `x509_parse_algorithm_id` 15 min (12702, 12 290 essais) : 21 |
| Variantes écrites (main et petits scripts) | ~390 ; balayages par script : ~430 (au plus 261 par fonction : `ssl_bn_mul_word`) ; options et versions : ~120 |
| Patterns versés | P9.1380 et P9.1381 (observés) |
| Début de fonction nouveau | aucun |

Écart relu au début (copie, `near` passée en `@addr`, `mw_compare.py --diff` aligné). `wave_strstr_nocase_substring`
mesure 12 octets dans `dricas_wave_keyword.c` (et non 7 : le 7 de la liste vient de la copie de
`dricas_miniwave.c`).

## Méthode

- Mesure : `near` passée en `@addr` dans une copie de brouillon, `tools/mw_compare.py` (le `--diff` aligné par
  adresse de la phase 126 suffit ; plus besoin du `dd.py`).
- Petit script de brouillon (`sub.py`) : remplacements textuels sur le fichier entier, toutes les `near`
  passées en `@addr`, compilation en parallèle (2 à 4 tâches), écart et taille de chaque cible, total du
  fichier. Une variante coûte ~0,1 s : les balayages restent sous 300 par fonction.
- Angles de la consigne essayés partout où ils ont un sens : indexation au lieu d'un curseur (P9.1340), copies de
  paramètres et de longueur (P9.1341), borne posée dans le `for` (P9.1362), ordre du prologue (P9.1361) ;
  prototypes des appelés (types des paramètres et du retour, K&R) ; types des locales, des globales et des champs.
- Balayage de contrôle : 8 jeux d'options (`-size`, `-speed`, `-macsave=0/1`) sur les 13 fichiers, 10 versions de
  SHC (5.0r10 à 5.1r11) sur `dricas_bn_mul.c` et `dricas_x509_verify.c`. Aucun gain (comme en phases 96 et 123).

## Fonctions en baisse

### 8C22FE70 `ssl_bn_mul_word` (9 → 6)

- Écart lu : seules les deux adresses hissées sont échangées (image : `ssl_word_mul` dans r10, `ssl_dw_add` dans
  r9 ; ici r9 et r10), plus l'ordre `mov #0,r14` / `add #1,r3` de la tête et deux rangements de tête.
- Hypothèse 1 (prototypes des appelés) : 12 variantes (K&R, retour `int`/`void`/`unsigned long`, paramètres
  `long`, `void *`, ordre des `extern`) : 9, sans effet ; `long` pour `ssl_dw_add` casse `ssl_bn_mul`.
- Hypothèse 2 (formes de la sœur `ssl_bn_mul`, P9.1341 ; indexation, P9.1340) : temporaire de l'argument
  `x = *a++` (20), copies de `hi`/`lo` ou de `c` (70 à 83), copie de `w` (146), indexation `a[k]`, `rp[k]` (146 à
  153), `rp[0] = lo; rp++;` (22), compteur `an--` (62). Pool commun remesuré à chaque fois : `ssl_bn_mul` reste
  MATCH tant que la taille de la voisine ne change pas.
- Hypothèse 3 (l'ordre de première mention des symboles fixe les registres des adresses hissées) : diagnostic
  par une lecture morte `ssl_dw_add;` en tête : les deux registres passent comme l'image (8). Essai minimal hors
  fichier : confirmé (`f` puis `g` dans la boucle : r14, r13 ; avec `g;` en tête : inversés). Pattern P9.1380.
- Puis balayage des 120 ordres de la tête avec la lecture morte : **6** (`lo = 0; rp = r; len = an + 1; i = an;
  hi = 0;`). Place de la lecture morte (6 places, et dans la boucle avant `ssl_word_mul`) : 6 ; ordre des
  déclarations (120) : 6 ; `hi = lo = 0` : 16 ; formes de `len` (`1 + an`, `i + 1`, `len++`, `len + 1` à la fin) :
  6 à 117 ; temporaires de P9.1341 avec la lecture morte : 19 à 24 ; extern de bloc (au lieu de la lecture
  morte) : 10.
- `permute.py` 12 min (graine 12701, 13 154 essais, sans portée) depuis la forme à 6, puis 10 min (graine
  12703, avec portée) depuis la lecture morte dans la boucle : 6.
- Reste : `mov #0,r14` placé après `add #1,r3` (image : avant) et les rangements de `len` et `lo` échangés.
- Forme gardée : lecture morte signalée par un commentaire (règle : « écriture ou lecture morte » admise avec
  commentaire). Voir les points à trancher.

### 8C230D30 `x509_parse_algorithm_id` (24 → 21, cible large)

- Écart lu (forme gardée) : une case de pile en trop (cadre 48 contre 44) pour la longueur des tests d'OID ;
  tout le reste est juste. Avec `(n = t.len) == 13 && memcmp(…, n)` (phase 126), le cadre est juste mais `n`
  passe en @0 (201 octets).
- Hypothèse 1 (ordre des cases = ordre de première prise d'adresse) : `&n;` après le premier `asn1_next`, à la
  fin, en tête ; ordre `rem`/`cur` : sans effet (201 à 209). Rejetée.
- Hypothèse 2 (rang par nombre d'usages, P9.873) : retirer de `n` ce que l'image ne montre pas. `rem` passé
  directement aux deux `asn1_get_tlv` (les copies `n = rem` restent : l'image les range en @8) : **21**, taille
  et cadre justes, `rem` en @0. Diagnostic : supprimer un seul `n = t.len` des tests met les trois cases comme
  l'image (32 : code changé). Il manque donc un usage à `cur` ou un de trop à `n`. Pattern P9.1381.
- Sans effet sur les cases (21 ou pire) : `*&n = rem`, `(&n)[0] = rem`, 6 ordres de déclarations, ordres de la
  tête, `&rem; &cur;` morts, types de `n`, `rem`, `cur`, `memcmp(…, t.len)` au lieu de `n`, tests imbriqués en
  `else { if … }` ; `return` par test (76), valeur `k` puis `*alg = k` (250), sans `&n` (216).
- `permute.py` 15 min (graine 12702, sans portée) depuis la forme à 21 : 21.
- Forme gardée : les deux `n = rem` sont des écritures mortes, signalées par un commentaire. Même sens : les
  arguments valent `rem` dans les deux formes ; `n` reçoit `t.len` avant chaque `memcmp`.

## Impasses

« Var. » : variantes écrites (main et petits scripts) ; « Bal. » : balayage par script ; « Perm. » : minutes de
`permute.py`. Cause : registres, ordre, cases, délai, constante.

| Adresse | Nom | Écart | Var. | Bal. | Perm. | Cause de l'impasse |
|---|---|---:|---:|---:|---:|---|
| 8C236EFA | `ssl3_mac_md5` | 1 → 1 | 9 | 0 | 0 | registres : `&seq.lo` tiré de r12 (base de `seq`) au lieu de la copie `q` (r6) |
| 8C237098 | `ssl3_mac_sha` | 1 → 1 | 0 | 0 | 0 | même octet (r13 au lieu de r6), mesuré avec les variantes de md5 |
| 8C1F3CF8 | `ask_phrase_candidates` | 2 → 2 | 6 | 0 | 0 | registres : r2 au lieu de r3 pour relire `first` |
| 8C230E36 | `x509_parse_attribute` | 4 → 4 | 9 | 0 | 0 | ordre : copie `t.len` (r2 → r5) avant l'écriture morte de `n` |
| 8C1F80A2 | `ask_sysdic_lookup_exact` | 5 → 5 | 22 | 0 | 0 | registres : `len` et l'octet `p[2]` étendu échangés (r8/r9) |
| 8C1F79E4 | `ask_codes_to_sjis` | 6 → 6 | 14 | 0 | 0 | ordre du prologue : `mov r4,r12` après les rangements |
| 8C1F9DD4 | `ask_seg_find_phrases` | 6 → 6 | 0 | 0 | 0 | ordre du prologue : `mov #0,r11` et `mov r5,r10` échangés (relu) |
| 8C1F5E2C | `caseD_14` | 7 → 7 | 8 | 0 | 0 | registres : r1 au lieu de r2 |
| 8C1F7A96 | `ask_sjis_to_jis` | 7 → 7 | 0 | 0 | 0 | registres (relu ; options seulement) |
| 8C1F9674 | `ask_analyze` | 7 → 7 | 0 | 0 | 0 | délai du `bf` et r11/r12 (relu ; options seulement) |
| 8C239A76 | `wave_strstr_nocase_substring` | 12 → 12 | 39 | 64 | 0 | registres : `s`, `pat`, `n` en rotation (r12, r11, r10 dans l'image) |
| 8C1F9034 | `comkan_kouho_kind` | 8 → 8 | 14 | 0 | 0 | registres et délai : adresse de la globale en r0, `add #6,r7` avant le test |
| 8C232CEE | `des_pc2` | 9 → 9 | 7 | 0 | 0 | registres : l'image laisse r13 et r10 libres |
| 8C22FE70 | `ssl_bn_mul_word` | 9 → **6** | 62 | 261 | 22 | voir plus haut |
| 8C236882 | `ssl3_send_change_cipher_spec` | 11 → 11 | 25 | 17 | 0 | ordre : chargement de l'adresse de `ssl3_write_record`, `buf[5]` par r14 |
| 8C231CA0 | `ssl_verify_cert_chain` | 13 → 13 | 17 | 85 | 0 | registres : adresses d'`asn1_skip_tlv` et `x509_parse_certificate` (r12/r9) échangées |
| 8C23024E | `asn1_time_to_seconds` | 14 → 14 | 15 | 0 | 0 | cases de `mon`, `day`, `hour` ; 365 et 366 (r12/r13, pool) |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 → 16 | 7 | 0 | 0 | ordre et registre au 2e appel (0x180 dans r2) |
| 8C230D30 | `x509_parse_algorithm_id` | 24 → **21** | 68 | 0 | 15 | voir plus haut |
| 8C2308E8 | `asn1_get_utctime` | 31 → 31 | 3 | 0 | 0 | `t.len` non gardé à travers le saut |
| 8C1F7ECC | `ask_dic_parse_words` | 32 → 32 | 1 | 0 | 0 | forme à 37 remesurée (liste r8, `l` r9, fin r13 ; image r9, r13, r8) |

### Détail des hypothèses

- **`ssl3_mac_md5`**, **`ssl3_mac_sha`** (1, relu avec le `--diff` aligné : +0x9C `mov r6,r5` contre
  `mov r12,r5` ; sha +0xA4 `mov r6,r5` contre `mov r13,r5`). L'image calcule `q2` depuis la copie `q` (r6) ; SHC
  depuis la base de `seq`. Hypothèse : un calcul que SHC ne replie pas sur la base. `q2 = (unsigned long
  *)((char *)q + 4)`, `((unsigned long)q + 4)`, `+ sizeof` : 46 (comme `q2 = q + 1` : `q` et `q2` tirés de r12,
  `rec` et `pad1` échangés r10/r11) ; `&q[1]` : 46 ; `q = (unsigned long *)&seq` : 382 ; `&(&seq)->lo` : 382 ;
  `q2` avant `q` : 1. Rien de neuf.
- **`ask_phrase_candidates`** (2) : prototypes (`ask_free_list_10` en `int`), `t` en `char *`, ordre de `first` et
  `last` : 2 ; retour d'`ask_new_candidate` changé : refusé (conflit avec la définition du fichier).
- **`x509_parse_attribute`** (4) : copie `m = t.len; n = m;` puis `m` passé à l'appel (36 : SHC charge alors
  directement r5 et le range, une instruction de moins), `register m`, `int m` (356), `d = t.data` (38), `n` passé
  à l'appel (153). L'image charge `t.len` dans r2 puis copie dans r5 : la valeur doit servir deux fois avant
  l'écriture, forme non trouvée.
- **`ask_sysdic_lookup_exact`** (5) : 9 prototypes de `strncmp` (K&R, `int`, `unsigned`, `short`, `long`) : 5 au
  mieux, `unsigned`/`short` cassent d'autres fonctions ; prototype d'`ask_dic_short_word_deleted` (K&R, `int`) :
  16 ; copie `k = p[2]` (`int`, `unsigned short` : 5 ; `unsigned char` : 132) ; copie locale de `len` : 166 ;
  `len == n` : 6.
- **`ask_codes_to_sjis`** (6) : définition ANSI : 6 ; `register s` : 25 ; `src` sans `s` (avec ou sans
  `register`) : 20 ; borne `m = n` dans le `for` (P9.1362) : 165 ; `s = src` dans l'initialisation du `for` (trois
  places) : 8 à 14 ; `i = 0` en tête : 21 ; `s` avant ou entre les `&` : 6 ; `s` en `unsigned char *` : 14.
- **`caseD_14`** (7) : types des globales `ask_candidate_cursor` (`int` : 7 ; `unsigned long` : 140) et
  `ask_candidate_page_index`, de `cmd`, `n`, `a`, `b`, du paramètre : 7.
- **`wave_strstr_nocase_substring`** (12) : `register` sur `end`, `p`, `q`, `n`, `c`, `k` (64 combinaisons, 32
  valides) : 12 au mieux (forme gardée) ; borne `end` posée dans le `for` (P9.1362, trois ordres) : 22 à 25 ;
  `n` avant `end` : 64 ; `&s[slen]` : 25.
- **`comkan_kouho_kind`** (8) : définition ANSI, globale `int` (8), `unsigned long` (casse deux voisines),
  copies locales de la globale (8 ou 78), `< 3` (15), `2 >=` (8), types de `d`, `dir`, `n`, `ret` : 8 à 78.
- **`des_pc2`** (9) et **`ssl_des3_cbc_cipher`** (16) : prototypes de `des_cbc_encrypt` et `des_cbc_decrypt`
  (`ks` et `iv` en `void *`, `unsigned char *`, `long *`, `char *` ; `len` en `int`) : 9 et 16, `int len` : 23.
- **`ssl3_send_change_cipher_spec`** (11) : 5 prototypes de `ssl3_write_record` × 4 corps (avec `q`, forme saine,
  `buf[5]` avant, `p[2]`) : 11, 23, 24 ; lecture morte `ssl3_write_record;` (P9.1380) à chacune des 9 et 8
  places : 11 et 23 (la mention ne déplace pas le chargement).
- **`ssl_verify_cert_chain`** (13) : même lecture des registres que `ssl_bn_mul_word` (adresses échangées), mais
  les lectures mortes (85 combinaisons de 1 à 3 symboles parmi cinq, en tête) sont sans effet : les adresses
  ne sont pas hissées d'une boucle, elles servent dès le prologue. Versions 5.1r03 à 5.1r11 : 13.
- **`asn1_time_to_seconds`** (14) : test d'année inversé (De Morgan, `!`, `%` sans `== 0`) : 14 (registres justes,
  pool et sauts changés), un ordre : 124 ; `d = 365; if (…) d = 366;` : 118 ; `days += 365; if (…) days++;` :
  332 ; tests éclatés : 327 à 336. Constante mentionnée d'abord (`365;` à trois places) : sans effet.
  Lecture : 365 a la première case de pool et r12 dans l'image ; ici 366, quel que soit l'ordre du texte.
- **`asn1_get_utctime`** (31) : paramètre `len` d'`asn1_time_to_seconds` en `unsigned int` (définition et
  prototype) ou cast `(int)t.len` : 31. Le type de l'argument n'empêche pas la mise en commun.
- **`ask_dic_parse_words`** (32) : forme à 37 de la phase 126 remesurée depuis le brouillon de la phase 126 :
  37 ; rotation liste/`l`/fin lue, rien d'autre essayé.
- **`ask_seg_find_phrases`**, **`ask_sjis_to_jis`**, **`ask_analyze`** : écart relu (tableau) et balayage d'options
  seulement ; les hypothèses de la consigne (indexation, copies, borne, prologue, prototypes) n'y trouvent pas
  de prise : pas de boucle à curseur, pas d'appelé à prototype libre.

## Points à trancher

1. `ssl_bn_mul_word` : la lecture morte `ssl_dw_add;` est un artifice admis par la règle (lecture morte
   signalée). Elle ne lève pas la `near` (6) ; elle montre le mécanisme de P9.1380. La garder pour le gain de 3
   octets, ou revenir à la forme à 9.
2. `x509_parse_algorithm_id` : deux écritures mortes `n = rem;` (gardées par `&n;`, déjà présent) ; `n` sert
   ensuite dans les tests. Même sens. À garder ou non selon le goût de la relecture.
3. P9.1381 contredit en partie P9.1026 (« impasse ») : le rang des cases de pile suit bien les usages, à un usage
   près. Une forme qui retire un usage à `n` sans changer le code reste à trouver.

## Écarts aux consignes

- Balayage des 120 ordres de tête et des 120 ordres de déclarations de `ssl_bn_mul_word` : 261 variantes de
  script, sous le plafond de 300.
- `wave_strstr_nocase_substring` : 32 des 64 combinaisons `register` ne compilaient pas (erreur de saisie dans
  le script : `r` non déclarée) ; comptées, sans effet sur le résultat.
- Variantes de diagnostic (lectures mortes sur `ssl_verify_cert_chain` et `ssl3_send_change_cipher_spec`,
  constante `365;`, test retiré dans `x509_parse_algorithm_id`) : comptées, jamais proposées comme preuve.
- `asn1_get_utctime` : la définition d'`asn1_time_to_seconds` a été changée dans une copie de brouillon (essai
  jetable, mesuré sur les deux fonctions) ; rien de gardé.

## Auto-contrôle

- `tools/run_proofs.sh` sur les 13 fichiers du lot : 13/13 comme attendu, 177 fonctions identiques, 0 échec (177 aussi avant les changements).
- `python3 tools/check_proofs_symbols.py --check` : 0 contradiction.
- Relecture du sens : `ssl_bn_mul_word`, une expression sans effet ajoutée ; `x509_parse_algorithm_id`, les
  arguments `rem` et `n` valent la même chose au moment de l'appel (`n = rem` juste avant), et `memcmp` reçoit
  `n = t.len` comme avant `t.len`.
