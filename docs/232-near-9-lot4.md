# 232 — `near` SHC à grand écart, lot 4 : causes de structure (phase 128)

_Chantier de `specs/127-near-9/`, US2, lot 4. Sous-agent SHC (5.1r13) ; l'agent principal intègre. 2026-12-07._

Cibles : 28 `near` SHC dans 17 fichiers de `tests/mwshc/shc/`. Méthode : `mw_compare.py --diff` (aligné par
adresse), lecture du graphe et de l'ordre des blocs, cause nommée, puis réécriture. Mesure : copie du fichier où
la `near` devient `@addr` (`mw_compare.py`, pool compris). Essais dans le brouillon `scratch-4/`, jamais dans
`tests/`.

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **2** : `des_set_key` 192 → **0**, `asn1_get_utctime` 31 → **0** |
| `near` en baisse | 1 : `ask_number_format` 88 → **60** |
| En-têtes vérifiés | 28/28 : chaque écart noté est bien un écart, pas la taille (mesure de départ identique à l'en-tête) |
| Preuves perdues | 0 (`run_proofs.sh` sur les 3 fichiers touchés : 3/3, 68 fonctions identiques) |
| Contradictions | 0 (`check_proofs_symbols.py --check`) ; les deux débuts existent dans `functions.csv` |
| Patterns versés | P9.1440 (prouvé), P9.1441 (prouvé), P9.1442 (observé) |
| `permute.py` | 2 recherches sur `ask_number_format` depuis la forme à 60 (graine 12841 : 3 001 essais en 3 min ; graine 12842 : 6 232 essais en 15 min) : 60, sans gain |

## Tableau

Écart avant = mesure de départ (identique à l'en-tête). « Var. » : variantes écrites à la main ; « Script » :
balayages par script.

| Adresse | Fonction | Avant | Après | Var. | Script | Cause lue |
|---|---|---:|---:|---:|---:|---|
| 8C232ACC | `des_set_key` | 192 | **0** | 12 | 16 | lecture `eshift[i]` relue dans la ligne de `d` : constante `28L` (P9.1440) ; `dshift[15 - i]` direct |
| 8C2308E8 | `asn1_get_utctime` | 31 | **0** | 20 | 0 | retours directs ; longueur dans `int n` après le test d'étiquette, `n < 13U` (P9.1441) |
| 8C1F8D4C | `ask_number_format` | 88 | **60** | 9 | 155 | `n` calculé dans la seule branche `kind >= 2` (P9.1442) ; restent r10/r11 et cases de pile |
| 8C232CEE | `des_pc2` | 9 | 9 | 0 | 256 | r13 et r10 sautés dans l'image (variable éliminée) ; suffixes `L` sans effet |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 | 16 | 0 | 64 | ordre du chargement de 0x80 asymétrique (appels 2 du chiffrement et 3 du déchiffrement) |
| 8C22F7D8 | `ssl_bn_div_word` | 50 | 50 | 2 | 46 | `p` en pile, `qp` en registre dans l'image ; forme saine : 55 au mieux |
| 8C22F966 | `ssl_word_mul` | 37 | 37 | 2 | 128 | choix de la variable vidée en pile (`v` dans l'image, `h` ici) ; `&v;` : 63 à 68 ; suffixes `L` sans effet |
| 8C1F332C | `ask_connection_score` | 234 | 234 | 5 | 0 | `nx->word` gardé dans r6 sur la chaîne de tests ; une locale passe en pile (316 à 328) |
| 8C230D30 | `x509_parse_algorithm_id` | 21 | 21 | 6 | 15 | rang des cases de pile (P9.1381) ; place de `&n;`, `n` passé aux appels : sans gain |
| 8C230E36 | `x509_parse_attribute` | 4 | 4 | 4 | 0 | case `@4` écrite et jamais relue ; `max = t.len`, `n` passé : 153 à 551 |
| 8C1F80A2 | `ask_sysdic_lookup_exact` | 5 | 5 | 0 | 0 | lecture : registres r8/r9 (longueur et octet étendu) seulement |
| 8C239A76 | `wave_strstr_nocase_substring` | 12 | 12 | 0 | 64 | rotation s/pat/n (r12/r11/r10) ; 64 jeux de `register` : 12 au mieux (forme gardée) |
| 8C234BAC | `ssl_send_client_hello` | 22 | 22 | 6 | 0 | adresse du défi passée par r0 (relecture de `rb` par `mov.b @(4,r15),r0`) ; sans `o` : 88 |
| 8C236882 | `ssl3_send_change_cipher_spec` | 11 | 11 | 5 | 0 | `buf[5]` écrit par r14 ; formes `s2n` et `p += 2` : 23 à 77 |
| 8C23356A | `ssl_md5_transform` | 93 | 93 | 4 | 0 | pas 1 : x + T avant F dans l'image ; type de la table (`long`, `int`) : 227 |
| 8C1F46FC | `ask_reading_to_form` | 92 | 92 | 0 | 0 | lecture : registres seulement (même suite de blocs) |
| 8C22FF40 | `ssl_bn_lshift` | 24 | 24 | 0 | 0 | lecture : le 0 de remplissage partage r13 avec `words` et `z` ; `p` en r6 |
| 8C22F498 | `mp_add` | 26 | 26 | 0 | 0 | lecture : registre fantôme r10 ; somme de la 2e boucle dans r12 (case de `sp`) |
| 8C12FF50 | `_xtostr` | 347 | 347 | 0 | 0 | lecture : `va_arg` de l'image range `ap + 4` en pile (`@12`) ; macro de Hitachi identique |
| 8C231CA0 | `ssl_verify_cert_chain` | 13 | 13 | 0 | 0 | non reprise (registres sauvés permutés, phases 100 à 123) |
| 8C23859C | `UA_Query` | 137 | 137 | 0 | 0 | non reprise : fins fusionnées seulement avec `-size` (P9.1401) ; 4 octets patchés |
| 8C1F560C | `ask_can_connect` | 64 | 64 | 0 | 0 | non reprise ; forme juste à 122 décrite dans le fichier (P9.1400) |
| 8C1F7D88 | `ask_sysdic_lookup` | 33 | 33 | 0 | 0 | non reprise (cases de pile, P9.1381) |
| 8C1F7ECC | `ask_dic_parse_words` | 32 | 32 | 0 | 0 | lecture : prologue et cadre (copie `k`) ; forme juste à 50 (phase 126) |
| 8C22F530 | `mp_add_word` | 20 | 20 | 0 | 0 | non reprise |
| 8C22F9BC | `ssl_dw_div_word` | 40 | 40 | 0 | 0 | non reprise |
| 8C230052 | `ssl_bn_rshift` | 97 | 97 | 7 | 0 | aide en ligne (`#pragma inline`) pour la lecture : `a->d` et `r->d` relus à chaque tour comme l'image, mais copies des paramètres en pile (119 à 134) ; P9.1402 |
| 8C23024E | `asn1_time_to_seconds` | 14 | 14 | 0 | 0 | non reprise |

## Gains

### 8C232ACC `des_set_key` (192 → 0)

- Lecture : la boucle de chiffrement de l'image lit `eshift[i]` trois fois par tour : une fois pour `c`, deux fois
  pour `d` (`@r12` pour `d << s`, `@r12+` pour `28 - s`). La forme gardée en lisait deux (SHC fusionnait les deux
  lectures de la ligne de `d`) : 2 octets de moins, toute l'allocation décalée. La branche de déchiffrement de
  l'image n'a pas d'`extu.b` : la copie `unsigned char j` est fausse.
- Diagnostic : un cast de lecture `*(unsigned *)&eshift[i]` sépare les deux lectures (97). La forme ordinaire qui
  fait de même : `28L - eshift[i]` (suffixe `L` de SSLeay ; la lecture convertie en `long` n'est pas fusionnée).
  Balayage des 16 places de `28L` : il faut les deux lignes du chiffrement (52) ; le déchiffrement est indifférent.
- Dernier pas : `dshift[15 - i]` lu dans l'expression, sans `j` : MATCH, 17/17 dans `dricas_des.c`.
- Sens : `28L - x` vaut `28 - x` (x entre 0 et 2) ; le décalage est le même. Forme versée (P9.1440).

### 8C2308E8 `asn1_get_utctime` (31 → 0)

- Lecture : ordre des blocs de l'image = erreur de `asn1_get_tlv`, test de l'étiquette, test de la longueur, retour
  `0x105` en ligne, appel, puis bloc `return 0` en dernier (`bt.s`). La longueur est lue une fois dans r5, comparée
  par `cmp/hs`, et passée telle quelle à `asn1_time_to_seconds`.
- Les retours directs donnent l'ordre exact des blocs (76 : la longueur est relue pour l'appel). Une locale de la
  longueur, du type du paramètre de l'appelé (`int n`), lue après le test de l'étiquette, la garde dans r5 (1
  octet : `cmp/ge`) ; `n < 13U` rend la comparaison non signée : MATCH, 23/23 dans `dricas_x509.c`.
- Sens : `n` reçoit `t.len` (valeur passée de toute façon au paramètre `int`) ; `(unsigned)n < 13` est le test
  d'origine `t.len >= 13` inversé. Forme versée (P9.1441). `unsigned n` : 80 ; `n` lue avant le test : 10.

### 8C1F8D4C `ask_number_format` (88 → 60)

- Lecture : l'image copie `n` (compteur réduit en r11) dans r13 dans le créneau du `bf.s` de la branche
  `kind >= 2`. La forme gardée calculait `n` avant le `if` ; la copie montait avant le test et décalait r10/r11.
- Forme versée : `n = len - i - 1;` en tête de la branche `else` (même sens : `n` n'est lu que là). P9.1442.
- Restent r10/r11 échangés (`s + i` et `n`) et les cases de pile : l'image range `t` en `@20` et `&tables[t]` en
  `@16` sans relire `t` ; la forme gardée passe par la copie `k`. Essais : sans `k` (166), ternaire pour `t` ou `k`
  (174 à 316), `k` seule (166), formes de `n` (60 ou pire), types de `i`, `n`, `m`, `t`, `um` (60), `d` ou `k` en
  `long` (181, 135), 100 ordres de déclarations (60 partout), 55 jeux de `register` (un ou deux : 255 au mieux).

## Formes acceptées et leur sens

- `28L - eshift[i]` : constante de type `long`, même valeur ; style SSLeay. Aucune astuce de registre.
- `int n = t.len; if (n < 13U)` : copie dans le type du paramètre de l'appelé ; comparaison non signée identique à
  l'original.
- `n = len - i - 1;` déplacé dans la seule branche qui le lit.
- Aucune écriture morte, aucun `volatile`, aucun pragma, aucune structure locale, aucun `@flags` changé.

## Impasses (lectures nouvelles)

- **`ssl_des3_cbc_cipher`** : les quatre appels avec clé indexée ont deux ordres différents dans l'image (0x80
  chargé après l'empilement de l'IV pour le 2e appel du chiffrement et le 3e du déchiffrement, avant pour les
  deux autres). Les contextes source sont identiques ; 64 combinaisons `r = f(); if` / `if ((r = f()) != 1)` : 16.
- **`ssl_word_mul`** : l'image vide `v = u << 16` en pile et le relit après `*lo = l` ; ici c'est `h`. `&v;`
  reproduit la relecture mais vide aussi `h` (cadre de 8 : 63 à 68). 128 combinaisons de suffixes `L` : 53 (forme
  saine), sans effet.
- **`ssl_bn_div_word`** : forme saine (sans `aa`, `top`, `w = w << 1`) : 55 au mieux sur 16 ordres de tête ; `p`
  reste en registre quel que soit l'ordre. Une locale `n = a->top - 1` : 94 à 95.
- **`ask_connection_score`** : l'image lit `nx->word` une fois dans r6 pour les trois tests de `nc` et relit plus
  loin. Une locale `nw` (affectée dans le test, ternaire, `register`) passe en pile : 264 à 328.
- **`x509_parse_attribute`** : la case `@4` reçoit `t.len` et n'est jamais relue ; `max = t.len` (paramètre
  réutilisé), `&max;`, `n` passé à l'appel : 153 à 551.
- **`des_pc2`** : l'image saute r13 et r10 (registres d'une variable éliminée) ; 256 combinaisons de suffixes `L`
  sur les huit constantes : 9 partout.
- **`ssl_md5_transform`** : au pas 1, l'image additionne `x[j] + T` avant `F` ; ici `T + F` puis `x`. Table en
  `long` ou `int` : 227 ; `unsigned int` : 93.
- **`ssl_bn_rshift`** : seule piste qui retient `a->d` et `r->d` dans la boucle : la lecture (ou l'écriture) par une
  aide `#pragma inline`. SHC ne sort plus les chargements, mais range les paramètres de l'aide en pile et change
  la taille (134 à 150 octets, 119 à 134 faux). Aide sur `BN *`, sur `unsigned long *` avec `i + words` ou
  `a->d + i`, paramètres `register` : même résultat. Piste à reprendre (forme de l'aide, macro).
- **`ssl_send_client_hello`**, **`ssl3_send_change_cipher_spec`**, **`wave_strstr_nocase_substring`** : registres
  ou ordonnancement seulement (détail dans le tableau).

## Dépassements

- Variantes écrites : au plus 20 par fonction (`asn1_get_utctime`). Balayages de script : au plus 256 par fonction
  (`des_pc2`), sous le plafond de 300. Total des balayages : ~750.
- `permute.py` : 3 + 15 min sur `ask_number_format` (plafond 30 min).
- Aucun dépassement.

## Points à trancher

1. `asn1_get_utctime` : `n < 13U` (ou `(unsigned)n < 13`) sur une locale `int`. Même sens ; à accepter.
2. `des_set_key` : `28L` plutôt que `28`. Même valeur ; style SSLeay ; à accepter.
3. P9.1440 suggère un essai général : dans les îlots SSLeay (`dricas_auth`), là où l'image relit un élément que SHC
   lit une fois, essayer un suffixe `L` sur la constante voisine.

## Auto-contrôle

- `tools/run_proofs.sh` sur `dricas_des.c`, `ask_sysdic.c`, `dricas_x509.c` : 3/3, 68 fonctions identiques,
  0 échec ; aucune `@addr` existante perdue.
- `python3 tools/check_proofs_symbols.py --check` : 0 contradiction.
- Tirage de 20 étiquettes `@addr` au hasard (graine 2026) parmi les 68 des trois fichiers touchés, chacune lue
  dans la sortie de `mw_compare.py` : **20/20 MATCH**.
- Relecture du sens des trois formes versées (voir « Formes acceptées »).
