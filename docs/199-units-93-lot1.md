# Phase 96, lot 1 : options par objet sur les îlots `dricas_*`

Spec : `specs/095-unblock-2` (US1). Compilateur : SHC 5.1r13, `-cpu=sh4 -endian=little`.
Plage de patterns : P9.580 à P9.599 (docs/45 ; utilisés : P9.580 à P9.585).

## Résultats

Cinq fonctions prouvées de plus (522 octets selon `functions.csv`) ; 105 `near` avant, 100 après.
`x509_parse_attribute` prend sa taille juste (622 contre 650).

| Fichier | Preuves avant → après | `near` avant → après | Options gardées | Gain |
|---|---|---|---|---|
| `dricas_des.c` | 3 → 4 | 13 → 12 | inchangées (`-fpu=single`) | `ssl_des_cbc_cipher` : near périmée (P9.581) |
| `dricas_fstream.c` | 3 → 4 | 3 → 2 | `-size` ajouté | `fstream_is_connected` (P9.580) |
| `dricas_memfile.c` | 13 → 15 | 5 → 3 | `-size` ajouté | `ssl_castore_read_header` (P9.580), `ssl_castore_add_entry` (`else if`, P9.582) |
| `dricas_miniwave.c` | 32 → 33 | 3 → 2 | `-size` ajouté | `waveMail_memcpy` (pool) ; `waveMail_isxdigit` gardée par `\|\|` (P9.582) ; `waveMail_strlen` 19 → 5 octets (P9.585) |
| `dricas_x509.c` | 14 → 14 | 6 → 6 | inchangées (`-size`) | `x509_parse_attribute` 650 → 622 (taille juste, P9.584) ; `x509_parse_rdn` 4 → 1 octet |
| `dricas_ua.c` | 15 → 15 | 3 → 3 | inchangées | `-size` gagne `ua_header_value` mais perd `ua_tcp_connect` (P9.583) |
| 22 autres fichiers | inchangé | inchangé | inchangées | aucun |

Les 22 autres fichiers : `alloc`, `bn`, `bn_bytes`, `bn_div`, `bn_dword`, `bn_modexp`, `bn_mul`,
`bn_shift`, `bn_sub`, `heap`, `kanji_code`, `md2`, `md5`, `random`, `rc4`, `ssl2`, `ssl2_rec`,
`ssl3_cipher`, `ssl3_client`, `ssl_setup`, `wave_keyword`, `wavemail`.

## Méthode

- Script de balayage hors dépôt (brouillon) : copie de chaque fichier où les `near ADDR nom`
  deviennent des `@addr`, ligne `@flags` remplacée, `tools/mw_compare.py` sur la copie.
  Une combinaison n'est retenue que si toutes les preuves existantes restent justes.
- Premier passage (15 jeux par fichier) : `-fpu=single` combiné à rien / `-size` / `-speed`,
  avec ou sans `-macsave=0` ; puis les options du fichier plus une de `-noinline`, `-loop`,
  `-rtnext`, `-case=table`, `-case=ifthen`, `-align16`, `-nospeed`, `-division=cpu`, `-inline`.
- Second passage (32 jeux) : `-size`, `-size -macsave=0` et `-speed -macsave=0`, chacun avec
  `-noinline`, `-loop`, `-rtnext`, `-case=table`, `-inline=200`, `-nestinline=4`,
  `-division=peripheral`, `-division=nomask` ; plus `-debug` et `-goptimize` sur les options du
  fichier. `-norinline` n'existe pas (erreur 3305).
- Environ 1 300 compilations en tout, 45 s de calcul.
- Les near `(absente de functions.csv)` de `dricas_bn_sub.c` et `dricas_bn_shift.c` n'ont pas
  de nom C : elles restent hors du balayage.

## Détail des retouches

### `ssl_des_cbc_cipher` (DES)

La source n'a pas changé. Les fonctions placées entre elle et ses cibles (`des_cbc_encrypt`,
`des_cbc_decrypt`) ont déjà leur taille juste : les deux `bsr` tombent juste. Le commentaire
« seuls les deux bsr diffèrent » datait de la phase 84.

### `dricas_memfile.c`

- `-size` rend r11/r12 à `ssl_castore_read_header` (8 octets avant) et à `ssl_castore_add_entry`.
- `ssl_castore_add_entry` gardait r3 au lieu de r2 pour 0x203. `else if (r != 0x203)` après le
  `return 0x208` corrige. `r = f(); if…`, `0x203 != r`, `switch` et un test inversé sont pires.

### `dricas_miniwave.c`

- `-size` met le pool FEFEFEFF/80808080 de `waveMail_strlen` dans l'ordre de l'image :
  `waveMail_memcpy`, dont seul ce pool différait, est prouvée.
- `waveMail_isxdigit` casse sous `-size` (r3 pour 97). Un seul `if` avec `||` (ou un `else if`)
  la rend. Six autres formes (constantes, `!`, `>=` inversé, `return` d'expression) échouent.
- `waveMail_strlen` : `do { x = *w++; } while (…)` passe de 13 à 5 octets (r5/r6 permutés).

### `x509_parse_attribute` (X.509)

- `if ((r = f()) != 0) if (r != trunc) return r;` (if imbriqués) fait croiser les fins de cas
  comme l'image : 650 → 622 octets.
- Second `switch` : `k = t2.tag & 31; switch (k)` (P9.546) ; `goto common;` à la fin des cas
  19 et 22, étiquette `common:` dans le cas 20 devant `rem -= q - buf; buf = q;`, puis `break`.
- `t` déclarée avant `t2` (P9.545) ; `&n;` garde la copie n de t.len en pile comme l'image.
- Reste 153 octets : tous des déplacements `@(n,r15)`. L'image range type en @0 et n en @4 ;
  SHC fait l'inverse.
- `x509_parse_rdn` a désormais ses `bsr` justes ; seul son littéral 0x105 diffère : il est rangé
  un demi-mot plus loin dans le pool de `x509_parse_name` (near).

## Impasses

- `dricas_ua.c` : `-size` prouve `ua_header_value` mais `ua_tcp_connect` prend r2 au lieu de r1
  pour la constante 1. Onze formes essayées (P9.583). L'objet reste sans `-size`.
- `x509_parse_attribute` : rang de type et n en pile. Essais : six ordres de déclaration, `&n;`
  en tête, avant ou après l'affectation, `&type;` en fin, `volatile`, bloc interne, `n` en
  `long`, `int` ou tableau `n[1]` (cadre de 52), suppression de n (618 octets). Même famille
  que P9.550. `x509_parse_algorithm_id` a la même copie morte (n juste sous t2).
- `waveMail_strlen` : r5/r6 permutés. Essais : `x - 0x01010101`, `0xFEFEFEFF + x`, `x += k`,
  constantes en locales, `register`, `long x`, ordres des déclarations.
- `-speed` rapproche `des_encrypt_block` (17 → 8 octets) mais casse le reste de l'objet DES.
- `-inline=200` rapproche `ssl_md2_memset` (10 → 4) mais l'objet MD2 grossit ailleurs.
- `-loop` rapproche `ssl_bn_cmp_words` (66 → 45 octets différents) mais à 74 octets contre 70.

## Points à vérifier

- Le balayage par copie (`near` lue comme `@addr`) repère les near périmées : à refaire après
  chaque phase qui corrige des tailles dans un objet (P9.581).
- Un objet passé en `-size` peut demander une retouche de registre sur des preuves anciennes
  (P9.582) : `dricas_ua.c` en est le cas non résolu.
- La copie morte en pile d'une longueur passée à `asn1_get_tlv` (n juste sous t2, jamais relue)
  apparaît dans deux fonctions X.509. L'idiome d'origine (variable sans `&n;`) reste inconnu.
- Les symboles et `symbols/proofs.csv` ne sont pas mis à jour (consigne) : 5 preuves nouvelles
  à reporter par l'agent principal (8C233006, 8C239C92, 8C232030, 8C2324C8, 8C2389FE).

## Auto-contrôle (graine 2026, 20 éléments sur 113 étiquettes)

Tirage `random.seed(2026); random.sample(étiquettes, 20)` sur les étiquettes `@addr` et `near`
des six fichiers modifiés. Les `near` sont relues comme `@addr` dans une copie et comparées par
`mw_compare.py`.

| Fichier | Adresse | Fonction | Étiquette | Taille | Résultat |
|---|---|---|---|---|---|
| des | 8C2332EC | des_cbc_decrypt | near | 148 | DIFF |
| miniwave | 8C2387E4 | waveMail_strlen | near | 94 | DIFF |
| miniwave | 8C238F4A | waveMail_strrchr_substring_a | @addr | 18 | MATCH |
| miniwave | 8C238F5C | waveMail_skipwhite_substring_a | @addr | 4 | MATCH |
| ua | 8C238242 | ua_build_auth_form | @addr | 60 | MATCH |
| x509 | 8C230E36 | x509_parse_attribute | near | 622 | DIFF |
| des | 8C2330EC | ssl_des3_cbc_cipher | near | 324 | DIFF |
| memfile | 8C232016 | ssl_memfile_close | @addr | 26 | MATCH |
| ua | 8C2380EE | ua_tcp_open | @addr | 50 | MATCH |
| ua | 8C238156 | ua_tcp_connect | @addr | 98 | MATCH |
| miniwave | 8C238FAA | waveMail_euc_first_byte | @addr | 22 | MATCH |
| miniwave | 8C238A72 | waveMail_strcpy | @addr | 24 | MATCH |
| x509 | 8C2306AC | asn1_get_integer | @addr | 128 | MATCH |
| miniwave | 8C238FD6 | waveMail_kanji_first_byte | @addr | 4 | MATCH |
| miniwave | 8C238F8E | waveMail_sjis_second_byte | @addr | 28 | MATCH |
| x509 | 8C230A88 | x509_parse_rsa_pubkey | @addr | 208 | MATCH |
| x509 | 8C2301C8 | ssl_memchr | @addr | 42 | MATCH |
| x509 | 8C230652 | asn1_next | @addr | 90 | MATCH |
| x509 | 8C23061E | asn1_skip_tlv | @addr | 52 | MATCH |
| miniwave | 8C238CDE | waveMail_atotime_substring | @addr | 534 | MATCH |

20 sur 20 cohérents : chaque `@addr` correspond, chaque `near` diffère. Les tailles des near
(148, 94, 622, 324) sont celles de leur commentaire ou du balayage.

Contrôles finaux : `tools/run_proofs.sh` : 1 355 fichiers, 0 échec, 0 erreur ;
`python3 tools/check_proofs_symbols.py -v` : 0 contradiction.
