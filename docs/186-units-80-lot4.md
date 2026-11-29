# Phase 83, lot 4 : îlot SHC `dricas_auth`

Spec : `specs/082-shc-2/` (US3). Worktree `phase83-4`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single` (P9.1), plus `-macsave=0` pour un objet (P9.83).

## 0. Résumé

- **48 fonctions prouvées** sur 298 de l'îlot (8C22F586-8C23A00E), dans 11 fichiers
  `tests/mwshc/shc/dricas_*.c`. Deux objets complets : `dricas_ssl_cipher.c` (8/8) et
  `dricas_fstream_state.c` (2/2). L'objet ntUA est à 15/18.
- 33 fonctions écrites restent en `// near` avec leur écart.
- docs/45 : P9.80 à P9.88 (9 patterns) et 9 lignes d'index après la ligne P9.7/P9.8.
- Contrôles : `tools/run_proofs.sh` complet sans échec (§8) ; `check_proofs_symbols.py -v` :
  0 contradiction (§8). `symbols/proofs.csv` n'est pas touché.

## 1. Structure de l'îlot

Repérage par les literal pools (cibles des `mov.l/mov.w @(disp,pc)`) et l'alignement sur 4 après
un pool (l'éditeur de liens aligne chaque objet). Les pools tombent aussi au milieu des fonctions,
après un `bra` (P9.5) : ce n'est pas une frontière.

| Plage | Contenu | Repères |
|---|---|---|
| 8C22F498-8C2327D0 | grands entiers (`mp_add`, `ssl_bn_*`, `ssl_dw_*`), plusieurs objets | `mp_add` (8C22F498) et `mp_add_word` sont du même objet que `ssl_bn_carry_inc` : l'îlot commence en fait en 8C22F498 |
| 8C230194-8C2301C8 | `ssl_malloc`, `ssl_free`, `ssl_init_stub` + pool | un objet |
| 8C2301C8-8C231F14 | ASN.1, X.509, vérification de chaîne | non découpé |
| 8C231F14-8C232030 | fichiers mémoire (`ssl_memfile_*`) | un objet, `-macsave=0` |
| 8C232030-8C23337C | magasin racine, DES | non découpé |
| 8C23337C-8C233550 | MD2 (ordre de `md2c.c` de RSAREF) | un objet |
| 8C233550-8C233BBC | MD5 (init, transform, update, final) | un objet ; transform en boucles avec table T 8C344A40, pas l'implémentation déroulée de RSAREF |
| 8C233BBC-8C2348A8 | aléatoire, RC4, RSA, SHA-1 | non découpé |
| 8C2348A8-8C234A34 | propriétés des suites (`ssl_cipher_*`) | un objet, prouvé |
| 8C234A34-8C2380E0 | protocole SSLv3/SSLv2 | non découpé ; `ssl_memmove` existe en trois copies identiques (8C2365F4, 8C237818, 8C237B3C) |
| 8C2380E0-8C2387D0 | ntUA | un objet, 15/18 |
| 8C2387D0-8C2387E2 | `fstream_get_state`, `fstream_is_ready_stub` | un objet, prouvé |
| 8C2387E4-8C239A70 | miniwave (waveMail) | même ordre de membres que `miniwave.obj` de `libwave.a` R10.1 ; version différente (R10.1 a des assertions, 58 demi-mots identiques sur 2 788) |
| 8C239A70-8C239B04 | `vsGetTickCount_wrap`, `wave_strstr_nocase_substring` | un objet |
| 8C239B04-8C239C84 | tas SSL | un objet, 1/3 |
| 8C239C84-8C239E70 | FStream | un objet, 3/6 |
| 8C239E70-8C23A0A0 | temps (`wave_day_of_year`, `wave_time_now`, difftime, `wave_localtime`, `wave_gmtime`) | 8C239F2A : fonction difftime non répertoriée (flottant simple, `double` traité en `float` par `-fpu=single`) |

Aucune bibliothèque du SDK R10.1 ne contient la partie SSL ni ntUA (recherche de chaînes dans
`Gnu/*.a` et `Hitachi/*.lib`) : seul miniwave a un modèle.

## 2. Fichiers créés

| Fichier | Objet | Prouvées | `// near` |
|---|---|---:|---:|
| `dricas_ua.c` | ntUA 8C2380E0 | 15 | 3 |
| `dricas_fstream_state.c` | 8C2387D0 | 2 | 0 |
| `dricas_fstream.c` | FStream 8C239C84 | 3 | 3 |
| `dricas_heap.c` | tas 8C239B04 | 1 | 2 |
| `dricas_ssl_cipher.c` | suites 8C2348A8 | 8 | 0 |
| `dricas_memfile.c` | fichiers mémoire 8C231F14 | 2 | 5 |
| `dricas_md2.c` | MD2 8C23337C | 1 | 5 |
| `dricas_bn.c` | feuilles des grands entiers | 7 | 4 |
| `dricas_alloc.c` | allocation 8C230194 | 1 | 2 |
| `dricas_ssl_leaf.c` | feuilles de trois objets SSL | 3 | 1 |
| `dricas_wavemail.c` | feuilles de miniwave | 5 | 6 |
| **Total** | | **48** | **31** |

Les fichiers « feuilles » (`dricas_bn.c`, `dricas_ssl_leaf.c`, `dricas_wavemail.c`) groupent des
fonctions sans pool ni appel, indépendantes de leur position. Ils dérogent à « un fichier par
objet » : l'objet entier n'est pas écrit (pools au milieu, bsr croisés).

Annotations : `@unit-partial dricas_auth`, `@compiler shc-5.1r13`, `@flags`, `@hypothesis`,
`@sym`. Noms de `symbols/functions.csv`. Noms locaux aux preuves (`@sym`, absents de
`globals.csv`) : `ua_str_*` (chaînes 8C2ED414..8C2ED530), `fstream_str_*` (8C2ED5E0..8C2ED6BC),
`fstream_event_count` (8C345770), `ssl_md2_padding` (8C3449B8), `wave_mdays`, `wave_*_epoch_date`.

## 3. Ce qui a fait correspondre

- **Types du SDK** (P9.80) : `AT_openparam` avec unions `AT_NINT32`/`AT_NINT16` d'`at_api.h` /
  `at_types.h`. Sans elles, `ua_tcp_open` faisait 48 octets au lieu de 50, et tout l'objet ntUA était
  décalé. `AT_stat_r` pour `ua_tcp_connect` et FStream, `SYS_RTC_DATE` (10 octets) pour le temps.
- **Types d'argument cohérents** : `ua_tcp_close(short)` et `ua_tcp_abort(short)` donnent le `bra`
  de 4 octets (avec `unsigned short` d'un côté, SHC ajoute une conversion).
- **Formes** : `else if` dans `ua_tcp_connect`, `goto ok` pour un retour commun, `(char *)&p + 4`
  (P9.87), locales explicites pour les longueurs (`tlen = waveMail_strlen(text)`), résultat d'appel
  rangé dans une variable avant le test (`r = ...; if (r != 0)`), `*(a->d + n - 1)` dans
  `ssl_bn_fix_top`, boucle `do/while` dans `ssl_memfile_init`.
- **`-macsave=0`** (P9.83) pour les fichiers mémoire.
- **Paramètre `volatile`** (P9.84) pour `fstream_write`.
- **Ordre du fichier** (P9.82) : `waveMail_tolower` en tête de `dricas_wavemail.c`.

## 4. Impasses (formes essayées)

- **`UA_Query`** (8C23859C) : ses 4 premiers octets sont patchés dans l'image (P9.85). Le corps
  fait 530 octets contre 532 : l'image fusionne autrement les fins d'erreur `q->reject_cause =
  err ; return 0` (registres r12/r13 pour `&ua_auth_state` et le zéro). Essayé : retour final
  conditionnel en trois formes, ordre des déclarations, effacement des champs dans l'autre ordre,
  `AT_NINT32 addr`, avec et sans `default` (P9.88). `ua_close` hérite du décalage.
- **`ua_header_value`** : 4 octets (r2/r3). Essayé : sept ordres de déclarations et de types
  (`unsigned char *colon`, `char **value`, `++i`, ordre des écritures finales).
- **`fstream_select`** : taille juste (166) avec `volatile int fd`, mais fd est à `@(8,r15)` au lieu
  de `@r15`. Essayé : copie locale `s = fd` (4 ordres de déclarations), `volatile` local.
- **`FStream_Read`** : l'image recharge l'adresse de la chaîne « ok » dans chaque branche. SHC la
  met en commun. Essayé : `else`, résultat dans une variable, test inversé.
- **`ssl_heap_alloc`/`ssl_heap_free`** : l'image garde `&p[1]` et `&p[2]` dans des registres (forme
  par pointeurs de champs). Essayé : structure `{prev, next, size}` et tableau `long *`.
- **Temps (`wave_*`)** : `wave_localtime`/`wave_gmtime` calculent l'adresse de chaque champ de
  `struct tm` par incréments (`add #12`, `add #8`), comme pour des variables distinctes d'un même
  fichier. Essayé : struct externe, définie, `static`, options `-speed`/`-size`, versions 5.0r26 à
  5.1r03. `wave_day_of_year` : r13/r14 permutés. `wave_time_now` : correspond au décalage de pool
  près une fois le reste juste (4 octets). Fichier non versé (0 preuve).
- **`ssl_md2_transform`** : 192 octets contre 194 (copie de `x` dans r9). Essayé : quatre ordres et
  types de déclarations, `-speed`, `-size`, `-loop`, versions 5.0r26 à 5.1r03.
- **`ssl_memfile_seek`** : 70 octets contre 84. L'image garde `&tbl[fd]` dans r14 sans appel,
  n'unit pas les trois écritures du `switch` et écrit `mov #0,r2 ; add r5,r2` pour SEEK_SET.
  Essayé : `0 + off`, `(int)(char *)0 + off`, variable `start`, indexation directe, `register`.
- **`ssl_memfile_read`** : r13/r14 permutés (trois ordres).
- **`ssl_malloc`** : paramètre rangé dans le créneau du `jsr` (`mov.l r4,@r15`). Essayé :
  `volatile`, copie locale, `volatile` local.
- **Feuilles** : `ssl_dw_add`, `ssl_dw_sub`, `ssl_bn_copy`, `waveMail_strcpy`, `waveMail_strcat`,
  `waveMail_memcmp`, `waveMail_strrchr_substring` : registres permutés, seules dans leur fichier
  comme après d'autres. `ssl_bn_cmp_words` : l'image range `i` sur la pile (cadre de 4 octets).
- **`ua_tcp_open` avant les unions** : douze formes (ordres des champs, affectations en chaîne,
  variable `zero`, `register`, transtypages, toutes les versions de 5.0r26 à 5.1r11, `-rtnext`,
  `-debug`, `-macsave`, `-case`, `-pic`…) : rien. La solution était le type.
- **Non tentés** : grands entiers hors feuilles, ASN.1/X.509, magasin, DES, MD5, aléatoire, RC4,
  RSA, SHA-1, protocole SSL (~200 fonctions), miniwave hors feuilles (kanji, dates, base64).

## 5. Outil : limite rencontrée (tools/ non modifié)

`tools/mw_compare.py` (`parse_shc_listing`) plante (`OverflowError: int too big to convert`) sur
une ligne `.DATA.B H'0D,H'0A,H'00` : SHC écrit ainsi la fin d'une chaîne littérale qui contient
`\r\n`, même dans la section `C` que la comparaison n'utilise pas. Contournement : chaînes en
externes nommés avec `@sym` (les relocations sont alors vérifiées). Correction proposée : découper
l'opérande de `.DATA.B/W/L` sur les virgules.

## 6. Version et options (P9.7)

- 5.1r13 avec `-fpu=single` partout. Le balayage des versions (5.0r26 à 5.1r11) sur `dricas_ua.c`,
  `dricas_wavemail.c` et le fichier du temps ne donne aucune correspondance de plus ; 5.0r26/28
  en perdent sur ntUA. Rien n'indique un autre build pour l'îlot.
- `-macsave=0` est requis pour l'objet des fichiers mémoire et neutre ailleurs (six fichiers
  essayés). Il est probable que tout l'îlot ait été compilé ainsi : à vérifier sur un objet qui
  multiplie (RSA, grands entiers).
- `difftime` (8C239F2A) en `float` confirme `-fpu=single` (ou `-double=float`).

## 7. Points à vérifier par l'agent principal

- **Bornes** : l'îlot `dricas_auth` de `translation-units.csv` commence en 8C22F586, mais `mp_add`
  (8C22F498) et `mp_add_word` sont du même objet SHC (`source-layout.csv` dit aussi 8C22F586).
- **Fonction manquante** : 8C239F2A (difftime, 58 octets, après `wave_time_now`) n'est pas dans
  `functions.csv`.
- **UA_Query** : `ua_auth_query` (8C2385A0) est le corps de `UA_Query` sans son prologue patché
  (P9.85). Le nom `ua_auth_query` désigne une adresse qui n'est pas un début de fonction du source.
- **`fstream_write` volatile** : forme qui correspond, origine non prouvée (P9.84).
- **Noms locaux** : les chaînes `ua_str_*` et `fstream_str_*` et `fstream_event_count` pourraient
  entrer dans `globals.csv`.
- **Comparateur** : §5.
- `symbols/proofs.csv` non mis à jour (consigne).

## 8. Contrôles

- `tools/run_proofs.sh tests/mwshc/shc/*.c` : 16 fichiers, 0 échec, 80 fonctions (32 + 48), 75
  relocations sur 75 vérifiées.
- `tools/run_proofs.sh` complet depuis le worktree : `files: 1247 as expected: 1247 failed: 0
  errors: 0` ; `recompiled 13323` ; 30 contre-épreuves ; relocations 60 466 / 61 843.
- `python3 tools/check_proofs_symbols.py -v` : 13 288 fonctions prouvées, **0 contradiction**,
  0 exception périmée ; aucune ligne « à relire » dans l'îlot.

## 9. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 48 prouvées (`random.seed(2026)`, `random.sample`), relues contre
`symbols/functions.csv` (adresse, nom) et recomparées (`mw_compare.py`) : **20/20** conformes
(nom identique, `MATCH`). Tirage : `ssl_bn_lshift_words`, `ssl_block_pad_len`, `ua_tcp_connect`,
`waveMail_strchr_substring`, `ua_abort`, `ssl_bn_fix_len`, `ssl_md2_memcpy`, `ua_find_header`,
`ua_get_header_value`, `ua_build_auth_form`, `ssl_random_bytes_needed`, `ua_build_post_request`,
`ua_parse_auth_response`, `ua_tcp_stat`, `ua_cert_verify_cb`, `ssl_memfile_write`, `ssl_free`,
`ssl_mac_size`, `ssl_dw_cmp`, `ssl_bn_set_word`.

## 10. Usage

Environ 1,1 M jetons (estimation), ~200 appels d'outils. Coût dominé par les essais de formes
sur ntUA, FStream, le tas et le temps.
