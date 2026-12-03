# Phase 98, lot 1 : couche d'enregistrement SSL 3, fin de miniwave, heure wave (SHC)

Lot SHC seulement (spec `specs/097-shc-2/`). Compilateur SHC 5.1r13. Suite de
[200-units-94-lot1.md](200-units-94-lot1.md), section « Pas tentées ».

## Résultats

| Fichier | Objet | Prouvées | Near |
|---|---|---|---|
| `tests/mwshc/shc/dricas_ssl_net.c` | E/S réseau SSL 8C236AB4-8C236B8B | 2 sur 2 | 0 |
| `tests/mwshc/shc/dricas_ssl3_rec.c` | enregistrements SSL 3 8C236B8C-8C23780B | 4 sur 17 | 13 |
| `tests/mwshc/shc/dricas_miniwave_str.c` | miniwave, chaînes et base64 8C2397AE-8C239A25 | 2 sur 7 | 5 |
| `tests/mwshc/shc/dricas_wave_time.c` | heure wave 8C239E70-8C23A0D3 | 0 sur 5 | 5 |

- Nouvelles preuves : `ssl_net_write`, `ssl_net_read`, `ssl3_write_record`, `ssl3_encrypt_record`,
  `ssl3_send_record`, `ssl3_decrypt_record`, `waveMail_strcmp`. Soit 7 fonctions.
- `waveMail_isalpha` est recopiée et reprouvée dans `dricas_miniwave_str.c`. Elle donne le `bsr`
  de `waveMail_isalnum`.
- `waveMail_strncmp` (8C23984C) correspond sous une étiquette d'essai. Elle reste `near`, car elle est
  absente de `functions.csv`.
- Dans `dricas_ssl3_rec.c`, 12 des 13 near ont la taille juste. Les pools et les `bsr` de l'objet
  tombent donc en place. Seule `ssl_des_decrypt`, la dernière fonction, est trop longue (100 contre 88).
- `tools/run_proofs.sh` : 0 échec. `check_proofs_symbols.py -v` : 0 contradiction.
- Patterns P9.680 à P9.685 ajoutés dans [45](45-codegen-patterns.md).

## Objets

- **E/S réseau** : `ssl3_send_record` et `ssl3_read_record_raw` appellent `ssl_net_write` et
  `ssl_net_read` par `jsr`, pas par `bsr`. Ces deux fonctions forment donc un objet à part (P9.680).
  Leur pool est en 8C236B84, juste avant `ssl3_write_record`. Le flag `-size` est nécessaire, sinon
  SHC sort de la boucle les invariants de `ssl_net_write`.
- **Enregistrements SSL 3** : objet écrit d'un bloc dans l'ordre de l'image (P9.461). On y trouve
  l'écriture (taille au plus 0x4E2C, MAC, chiffrement, envoi, numéro de séquence sur 64 bits), le
  chiffrement par flot (RC4, cas 4 et 5) ou par bloc (DES, cas 6 et 7, bourrage), le MAC SSL 3 en
  MD5 ou SHA-1, puis la lecture (en-tête de 5 octets, corps, déchiffrement, vérification du MAC).
  Champs de la structure : `wsec` 0x90, `rsec` 0xC0 (`SECRET` : longueur puis 20 octets), `wctx` 0x178,
  `rctx` 0x280, séquences 0x388 à 0x394, `rcount` 0x4E34, `rneed` 0x4E38.
- **Fin de miniwave** : un fichier de 8C2397AE à la fin du pool de `wave_base64_encode`. Le pool
  porte `__modls` (de `waveMail_safe_mod`) et l'alphabet base64 8C345730.
  `waveMail_tolower` et `waveMail_isdigit` sont hors du fichier. Les appels deviennent donc des `jsr`,
  et les fonctions qui les appellent ne peuvent pas être prouvées ici.
- **Heure wave** : nouvel objet de 8C239E70 à 8C23A183. On y trouve le jour de l'année, l'heure
  courante (`syRtcGetDate`), une différence d'heures en float, `localtime` (décalage de 9 heures,
  0x7E90), `gmtime`, puis `tm_format_asctime` et la suite, non écrits. Les dates de base sont espacées
  de 10 octets, d'où une structure de date de 10 octets (P9.685).

## Near : écarts

| Fonction | Écart |
|---|---|
| `ssl3_encrypt_stream_record` | taille juste ; `data` dans r11, total dans r14, résultat dans r5 chez l'image |
| `ssl_rc4_encrypt`, `ssl_rc4_decrypt` | taille juste (P9.682) ; 2e `rc4_crypt` appelé par r2 au lieu de r3 |
| `ssl3_encrypt_block_record` | taille juste ; registres et boucle de bourrage, pas travaillée |
| `ssl_des_encrypt` | taille juste ; ctx dans r3 chez l'image au lieu d'une relecture en pile |
| `ssl3_compute_mac`, `ssl3_mac_md5`, `ssl3_read_record` | taille juste ; seul le placement d'un pool diffère |
| `ssl3_mac_sha` | taille juste ; r5 et r6 échangés |
| `ssl3_read_record_raw` | taille juste ; registres de `hdr` et `buf` |
| `ssl3_decrypt_stream_record` | taille juste ; `rec` et `q` échangés (r10, r11) |
| `ssl3_decrypt_block_record` | taille juste ; `len` et `rec` échangés (r9, r11) |
| `ssl_des_decrypt` | 100 octets contre 88 ; forme non trouvée |
| `waveMail_strcmp_nocase` | `jsr` vers `waveMail_tolower` ; avec une cible dans le fichier, seule la cible du `bsr` diffère |
| `waveMail_isalnum` | `jsr` vers `waveMail_isdigit` ; sinon, seule la cible du `bsr` diffère |
| `waveMail_safe_mod` | code exact ; pool décalé par les deux near au-dessus |
| `wave_base64_encode` | boucle exacte ; ordre des pointeurs de `tmp`, fin en `switch` chez l'image |
| `wave_day_of_year` | 130 contre 128 ; l'image calcule `year % 100` à chaque tour |
| `wave_time_now` | code exact ; pool décalé |
| `wave_difftime` (8C239F2A) | absente de `functions.csv` ; 80 octets contre 86 |
| `wave_localtime`, `wave_gmtime` | trois adresses de la structure `tm` au pool chez l'image ; une seule base chez SHC |

## Impasses (formes essayées)

- **`ssl_rc4_encrypt` et `ssl_rc4_decrypt`** : pour garder ctx dans r14 comme l'image, on a essayé
  `register`, l'ordre des locales, ctx lu avant l'appel, `void *`. Rien. Seul un 4e paramètre donne la
  taille juste (P9.682).
- **`ssl_des_encrypt` et `ssl_des_decrypt`** : `if`, `switch`, `s = (SSL3 *)s->wctx`, `&ctx;`,
  4e paramètre. `ssl_des_encrypt` arrive à 3 octets d'écart, mais la même forme donne 100 octets pour
  `ssl_des_decrypt`.
- **`ssl3_mac_md5`** : séquence en tableau, en structure `SEQ`, pointeurs q et q2, `p++`,
  `*(q + 1)`, `register`. Au mieux, seul le placement du pool diffère.
- **`ssl3_mac_sha`** : ordre des locales, `SEQ`, tableaux initialisés. r5 et r6 restent échangés.
- **`ssl3_encrypt_stream_record`** : `REC_LEN`, pointeurs hi et lo, ordres, `data` en ligne.
- **`ssl3_decrypt_stream_record`** : `register` sur `rec`, `q` ou `data`. Rien.
- **`ssl3_decrypt_block_record`** : `len = len - pad - macsz - 1` (220 octets), `len -= pad; len -=
  macsz;` (216), `p = rec + 3` pour lire et écrire la longueur, `register`, ordre des locales.
- **`ssl3_compute_mac`** : ternaire inversé, `if`/`else`, pointeur vers le champ de chiffrement.
- **`wave_base64_encode`** : la fin en `switch` donne la forme de l'image (`bra` et pool), mais
  change les registres de la boucle. Ont aussi été essayés : `n -= i`, `n == i + 1`, `*(p - 2)`,
  `case` sans `break`, `if` en série.
- **`wave_day_of_year`** : sans `-size`, `-size`, `-speed`, pointeurs p et q, `int (*)[13]`, test
  complet dans la boucle. SHC sort toujours `year % 100` de la boucle.
- **`wave_localtime` et `wave_gmtime`** : tableau `extern`, `struct tm` `extern`, définition dans le
  fichier. SHC prend toujours une base unique.
- **`wave_time_now`** : `&t;` met la case de t au-dessus de la date (P9.684). L'ordre des déclarations
  ne change rien (24 permutations).
- **`UA_Query` (`ua_auth_query` 8C2385A0)** : `ua_auth_query` est le corps de `UA_Query`, déjà near
  dans `dricas_ua.c` (P9.85). Essayé : fins d'erreur réunies par `goto` (486 octets, trop court),
  `register` sur q (530 octets, 287 octets d'écart). Rien de mieux que le near existant, qui n'a pas
  été modifié.
- **8C238FEA** (`waveMail_convert_to_internal_text` dans R10.1, 1420 octets) : pas d'export C, pas
  tentée.

## Points à vérifier

- **Fonctions absentes de `functions.csv`** : 8C23984C `waveMail_strncmp` (elle correspond), 8C239F2A
  `wave_difftime`, 8C238FEA (non écrite). Les trois noms viennent de `sdk-symbols.txt` (R10.1) ou de la
  lecture.
- **Objet E/S réseau séparé** : il est déduit des `jsr` et de la place du pool (P9.680). Il faut le
  confirmer, et voir si `functions.csv` doit couper l'objet.
- **`ssl3_write_record`** : il ouvre l'objet des enregistrements SSL 3, alors que la mission annonçait
  12 fonctions à partir de 8C236BF0.
- **Noms des champs SSL** (`wsec`, `rsec`, `wctx`, `rctx`, `SECRET`) : ils viennent de la lecture.
  Ils sont à rapprocher de `dricas_ssl3_cipher.c` et `dricas_ssl3_kdf.c`.
- **Taille de `SysRtcDate`** : 10 octets ici, alors que la structure du Katana fait 8 octets. Elle est
  peut-être propre à la bibliothèque wave.
- **`dricas_wave_time.c` sans preuve** : ce fichier n'a que des near. Il sert de brouillon pour l'objet.
- **Noms de données** donnés par `@sym` : `wave_base64_alphabet`, `wave_month_days`, `wave_*_date`,
  `wave_localtime_tm`, `wave_gmtime_tm`. Ils sont tous à confirmer.

## Auto-contrôle (20 éléments, graine 2026)

Tirage par `random.seed(2026)` puis `random.sample` sur les 31 fonctions des quatre fichiers. Pour
chaque fonction, l'étiquette du fichier (`@addr` ou `near`) doit dire la même chose que
`mw_compare.py` sur une copie où toutes les `near` sont devenues des `@addr`.

| Adresse | Fonction | Résultat | Étiquette | Accord |
|---|---|---|---|---|
| 8C236AB4 | `ssl_net_write` | MATCH | `@addr` | oui |
| 8C236B12 | `ssl_net_read` | MATCH | `@addr` | oui |
| 8C236BF0 | `ssl3_encrypt_record` | MATCH | `@addr` | oui |
| 8C236E20 | `ssl_des_encrypt` | DIFF | `near` | oui |
| 8C236EFA | `ssl3_mac_md5` | DIFF | `near` | oui |
| 8C237098 | `ssl3_mac_sha` | DIFF | `near` | oui |
| 8C2373E2 | `ssl3_read_record` | DIFF | `near` | oui |
| 8C237440 | `ssl3_read_record_raw` | DIFF | `near` | oui |
| 8C237548 | `ssl3_decrypt_record` | MATCH | `@addr` | oui |
| 8C2375AE | `ssl3_decrypt_stream_record` | DIFF | `near` | oui |
| 8C23767C | `ssl_rc4_decrypt` | DIFF | `near` | oui |
| 8C2376DC | `ssl3_decrypt_block_record` | DIFF | `near` | oui |
| 8C2377B4 | `ssl_des_decrypt` | DIFF | `near` | oui |
| 8C2397AE | `waveMail_isalpha` | MATCH | `@addr` | oui |
| 8C2397D0 | `waveMail_strcmp` | MATCH | `@addr` | oui |
| 8C2397FC | `waveMail_strcmp_nocase` | DIFF | `near` | oui |
| 8C239874 | `waveMail_safe_mod` | DIFF | `near` | oui |
| 8C2398A6 | `waveMail_isalnum` | DIFF | `near` | oui |
| 8C239F2A | `wave_difftime` | DIFF | `near` | oui |
| 8C23A00E | `wave_gmtime` | DIFF | `near` | oui |

Résultat : 20 accords sur 20. Hors tirage, la seule near qui donne MATCH est `waveMail_strncmp`.
Elle est near parce qu'elle est absente de `functions.csv`.
