# 239 — SHC : fonctions non prouvées, lot 3 (phase 135)

_Chantier de `specs/134-sdksrc-1/`, US3, lot 3. Worktree `wt/p135-3`, branche `phase135-3`. Sous-agent ; l'agent
principal intègre. 2026-12-11. Brouillon durable : `../scratch/p135/lot3/`
(`shcv.py` variantes mesurées, `v/*.py` les variantes, `runs.txt` et `runall.sh` qui les rejouent, `mesures.csv`,
`d.sh` écart lisible, `m.sh` mesure, `bin/protocmp.py` prototypes contre preuves, `bin/addnotes.py` lignes « Phase
135 », `autocontrole.py`, `avant.txt` et `apres.txt`, `diffs/` les écarts de départ)._

## Bilan

| Mesure | Valeur |
|---|---:|
| Étiquettes `// near` SHC au départ | **33** (31 adresses ; `wave_strstr_nocase_substring` dans deux fichiers) |
| `near` passées en `@addr` | **0** |
| `near` passée en `// doublon` | **1** : `_xtostr` 8C12FF50, déjà prouvée par `@library` (P9.1420) |
| Écarts en baisse | **0** ; aucun écart en hausse (32 `near` remesurées, `avant.txt` = `apres.txt`) |
| Forme changée sans changer l'écart | **1** : `ssl2_write_record`, arité prouvée de `ssl_block_pad_len` (sens juste, P9.1660) |
| Variantes écrites | 183 mesures dans `mesures.csv` (dont 4 formes de départ et 63 de balayage : options 31, `mp_add_word` 32) |
| `permute.py` | aucune course (aucune hypothèse ne rapproche) |
| Patterns versés | P9.1660 (prouvé, `near`), P9.1661 à P9.1663 (observés) ; 4 lignes d'index |
| `@addr` tombées | **0** (24 fichiers : mêmes comptes que `HEAD`, fichier par fichier) |
| `run_proofs.sh` (24 fichiers) | 24/24, 0 échec, 246 fonctions |
| `check_proofs_symbols.py` | 0 contradiction |
| Auto-contrôle | 20/20 |

Le compte « 29 » de la mission ne colle pas aux étiquettes : il en reste 33 au départ (32 après le doublon). Le tableau
les donne toutes.

Lecture d'ensemble :

- Les écarts restants sont presque tous des choix de registres. Trois familles les couvrent : registres de travail
  r0 à r4 (P9.1662, 9 `near`), registre sauvé « fantôme » à un autre rang (P9.1663, 2), cases de pile échangées
  (P9.1563, `ssl2_write_record`, `ssl_dw_div_word`, `ssl_bn_mul_word`, `ssl_md5_transform`). Aucune version de SHC ni
  aucune option ne les bouge (`ssl_read_data` : 10 versions, 21 options).
- P9.1600 (prototype prouvé de l'appelée) ne donne rien de plus dans les `near` : aucune n'a un `int` passé à un
  `short` vivant après l'appel. Les changements de signe à même largeur sont sans effet (15) ou pires (3, P9.1661).
- `bin/protocmp.py` trouve une arité fausse : `ssl_block_pad_len` déclaré à un argument dans `dricas_ssl2_rec.c`,
  prouvé à deux. Les octets ne changent pas (la valeur était déjà dans r5), mais l'appel lit maintenant ce que
  l'image passe : `len + 16` (P9.1660). Forme gardée.
- Les globales lues ont déjà le type de `symbols/globals.csv` à la largeur près (seul le signe diffère, `u32` contre
  `long` par exemple) ; les définir dans l'unité ou les déplacer ne change rien (`dhc_udp_callback`).

## Tableau des `near`

« Avant » : écart au départ (`tools/mw_compare.py`). « Var. » : variantes écrites, hors balayage d'options. « Meilleur » :
plus petit écart obtenu par une forme ordinaire. Familles : P = prototypes ou types repris des preuves (P9.1600) ;
G = globales (type, définition, place) ; F = forme du code autour de l'écart ; T = types de locales ; O = options ou
versions ; L = lecture seule (famille épuisée, aucune forme neuve). « non tentée » : phase 134.

| Fichier | Adresse | Fonction | Avant | Lecture de l'écart, hypothèse | Familles | Var. | Meilleur | Gardé |
|---|---|---|---:|---|---|---:|---:|---|
| `dricas_ssl3_rec.c` | 8C236EFA | `ssl3_mac_md5` | 1 | `&seq.lo` tiré de q (r6) dans l'image, de r12 ici. q2 = q + 1 tire bien de q mais échange q/q2 et rec/pad1 | F (q2 = q + 1, 5 places, 6 ordres) | 11 | 1 | inchangé |
| `dricas_ssl3_rec.c` | 8C237098 | `ssl3_mac_sha` | 1 | même écart que `ssl3_mac_md5` | L | 0 | 1 | inchangé |
| `dricas_ssl2.c` | 8C2356B8 | `ssl2_get_server_hello` | 4 | non tentée. L'image range `conn_id_len` entre la préparation des arguments et le `jsr` (`add #72,r4` au créneau) : affectation dans l'argument ? | F (affectation dans l'appel, sans e ni cid), P (4) | 11 | 4 | inchangé |
| `dricas_ssl_io.c` | 8C237968 | `ssl_read_data` | 5 | registres de travail (t dans r3, ici r4 ; puis r10/r11) | P (`ssl_heap_alloc(int)` : une `@addr` tombe), O (10 versions, 21 options) | 1 | 5 | inchangé |
| `ppp_dhc.c` | 8C1FA75C | `dhc_udp_callback` | 5 | cas 4 : adresse r0 et valeur r1 dans l'image, l'inverse ici ; le cas 5 (même source) a les registres de l'image | F (test, cas joints, corps des cas 1 et 2), G (définie dans l'unité, place, `extern` séparés) | 16 | 5 | inchangé |
| `ask_code.c` | 8C1F79E4 | `ask_codes_to_sjis` | 6 | non tentée. `s = src` (`mov r4,r12`) après les rangements de `dst` et `n` | F (`register` sur src, src sans s, ordre de `&n` `&dst`), T (`short n` K&R : 150) | 7 | 6 | inchangé |
| `dricas_bn_mul.c` | 8C22FE70 | `ssl_bn_mul_word` | 6 | ordre de `mov #0,r14` et `add #1,r3`, deux cases de pile | L (prototypes déjà prouvés) | 0 | 6 | inchangé |
| `dricas_miniwave.c` | 8C239A76 | `wave_strstr_nocase_substring` | 7 | non tentée. n et end échangés (r10/r9) ; `waveMail_tolower(int)` comme la preuve | L (P9.1662) | 0 | 7 | inchangé |
| `ppp_pppapi.c` | 8C1FF362 | `ppp_is_abort` | 8 | non tentée. r1 et r3 échangés après l'appel ; prototype de `PP_GetTimeLow` et types des globales déjà justes ; membre du kit identique (P9.1501) | L (P9.1662) | 0 | 8 | inchangé |
| `dricas_des.c` | 8C232CEE | `des_pc2` | 9 | non tentée. Fantôme : l'image saute r13 et r10 (28 dans r12), ici r12 et r10 | L (P9.1663) | 0 | 9 | inchangé |
| `mdm_scif_api.c` | 8C2056D4 | `mdm_scif_get_comm_state2` | 9 | même macro que `mdm_scif_get_comm_state` | voir la ligne suivante | 0 | 9 | inchangé |
| `mdm_scif_api.c` | 8C205774 | `mdm_scif_get_comm_state` | 9 | t (`SCSMR2`) dans r14 ici, r3 dans l'image ; 64 dans r0 ici, r1 dans l'image (P9.1563) | F (ordre de s[0] et smr, affectations chaînées, smr = s[0]), T (t `int`, `char`) | 6 | 9 | inchangé |
| `dricas_ssl3_cipher.c` | 8C236882 | `ssl3_send_change_cipher_spec` | 11 | p et l'argument buf partagent r5 dans l'image ; `buf[5]` écrit par r14 ; sans la copie q, p passe en r4 | F (buf[5] direct, p = buf puis += 3, `*p++`, places de p) | 14 | 11 | inchangé |
| `dricas_wave_keyword.c` | 8C239A76 | `wave_strstr_nocase_substring` | 12 | non tentée. Copie de la fonction de `dricas_miniwave.c` (7) | L | 0 | 12 | inchangé |
| `dricas_x509_verify.c` | 8C231CA0 | `ssl_verify_cert_chain` | 13 | registres en tête | P (`int waveMail_strlen` : une `@addr` tombe) | 1 | 13 | inchangé |
| `dricas_des.c` | 8C2330EC | `ssl_des3_cbc_cipher` | 14 | non tentée. Registres de travail (e dans r3, ici r4 ; r3/r2 au 2e appel) ; prototypes déjà ceux des preuves | L (P9.1662) | 0 | 14 | inchangé |
| `dricas_x509.c` | 8C23024E | `asn1_time_to_seconds` | 14 | registres de la fin (phase 95, P9.540) | L | 0 | 14 | inchangé |
| `dricas_bn_add.c` | 8C22F530 | `mp_add_word` | 20 | non tentée. Le premier mot est le corps de `mp_add` à retenue 0 (`cmp/hs r14,r14` puis `or`) ; la somme reste dans r14 (w) | F (balayage : 2 corps × 16 jeux de `register`) | 32 (balayage) | 48 | inchangé |
| `dricas_ssl3_client.c` | 8C234BAC | `ssl_send_client_hello` | 20 | non tentée. o dans r4 (image r3) ; l'image range `*p` avant de calculer `s->challenge + t` | P (5, seuls et ensemble) | 6 | 20 | inchangé |
| `ppp_dhc.c` | 8C1FB948 | `dhc_parse_ack` | 21 | non tentée. Le 0 final du masque vient de r14 (constante 0 de la fonction) dans l'image, `mov #0,r4` ici | F (`0UL`, `0U`, `m & 0`, `0L` : 380) | 4 | 21 | inchangé |
| `dricas_bn_add.c` | 8C22F498 | `mp_add` | 22 | non tentée. Fantôme : l'image saute r10, ici r12 ; sans les copies de `permute.py` le fantôme reste en r12 | F (sans yy, sans c0, forme saine : 30 à 135) | 7 | 22 | inchangé |
| `dricas_ssl2_rec.c` | 8C237B76 | `ssl2_write_record` | 22 | non tentée. Arité : l'image laisse `len + 16` dans r5 pour `ssl_block_pad_len` (prouvée à deux arguments) ; restent les cases de keylen et p | P (arité, `ssl_cipher_bulk(unsigned short)`) | 7 | 22 | **prototypes et appel à deux arguments** (sens, P9.1660) |
| `dricas_bn_shift.c` | 8C22FF40 | `ssl_bn_lshift` | 24 | non tentée. L'image met la constante 0 et z dans r13 (registre de words, mort), p dans r6 ; ici 0 dans r6 et p dans r13 | F (c = 0 avant la boucle, z ou words réutilisés pour 0), T (z) | 9 | 24 | inchangé |
| `dricas_bn_div.c` | 8C22F7D8 | `ssl_bn_div_word` | 31 | registres ; prototypes repris en phase 134 | L | 0 | 31 | inchangé |
| `dricas_ssl3_kdf.c` | 8C236114 | `ssl3_generate_key_block` | 36 | non tentée. L'image copie s dans r13 d'abord et calcule cr, sr depuis r13 | P (bulk et mac `unsigned short` : 36 ; `ssl_md5_update(…, unsigned int)` : 143) | 4 | 36 | inchangé |
| `dricas_bn_dword.c` | 8C22F966 | `ssl_word_mul` | 37 | non tentée. L'image range v (`u << 16`) en pile, garde bh et a >> 16 dans r13 et r12 | F (6 formes saines, ordre des produits, `register u`) | 6 | 37 | inchangé |
| `dricas_bn_dword.c` | 8C22F9BC | `ssl_dw_div_word` | 40 | non tentée. ch/cl échangés (r11/r10), cases de mh et ml échangées ; appelées du même fichier | L | 0 | 40 | inchangé |
| `dricas_md5.c` | 8C23356A | `ssl_md5_transform` | 93 | non tentée. Pas 1 et 4 de la première boucle, cases de aa et cc | L | 0 | 93 | inchangé |
| `dricas_bn_shift.c` | 8C230052 | `ssl_bn_rshift` | 97 | non tentée. Impasse P9.123 et P9.1402 (a->d et r->d relus à chaque tour) | L | 0 | 97 | inchangé |
| `dricas_ssl2.c` | 8C235944 | `ssl2_send_client_master_key` | 135 | non tentée. Registres de travail dès la tête (r3, ici r2), puis P9.1561 | P (4, seuls et ensemble) | 5 | 135 | inchangé |
| `dricas_ua.c` | 8C23859C | `UA_Query` | 137 | non tentée. 4 octets patchés dans l'image (MATCH impossible) ; fusion des fins d'erreur (P9.1401) | P (3, seuls et ensemble) | 4 | 137 | inchangé |
| `hitachi_libc_xtostr.c` | 8C12FF50 | `_xtostr` | 347 | non tentée. Adresse déjà prouvée par `@library` (`hitachi_libc_asm.c`, membre `_xtostr.obj.elf`) | — | 0 | 347 | **`// doublon`** (P9.1420) |
| `ppp_pppapi.c` | 8C1FF410 | `ppp_open_sub` | 622 | registres ; prototypes `int16` essayés en phase 134 | L | 0 | 622 | inchangé |

## Détails

### 8C237B76 `ssl2_write_record` : arité prouvée (P9.1660)

- Image, en tête : `mov.l @r15,r5 ; … mov #16,r11 ; … add #16,r5`. r5 vaut `len + 16`, le total des cas 4 et 5.
  Cas 7 : `mov.l lit,r3 ; mov #8,r2 ; mov r11,r9 ; mov.l r2,@(8,r15) ; jsr @r3 ; mov r8,r4`. r5 n'est pas écrit.
- La preuve de l'appelée (`dricas_ssl_cipher.c`, 8C234944) est `unsigned char ssl_block_pad_len(int bulk, int len)`
  et calcule `(8 - len % 8) % 8`. Le fichier déclarait `ssl_block_pad_len(int cipher)`.
- `pad = ssl_block_pad_len(cipher, len + mac);` : mêmes octets (22). `len + 16` aussi. `len` seul : 226. Le
  remplissage SSL 2 porte bien sur les données et le MAC.
- `ssl_cipher_bulk(unsigned short)` (preuve) : sans effet, gardé avec l'autre.
- Restent les cases de pile de keylen et p (8 et 4 dans l'image, 4 et 8 ici) et l'ordre de `buf + hdr`.

### P9.1600 étendu aux `near`

- `bin/protocmp.py` : 223 paires `extern` contre preuve dans les 22 fichiers à `near` ; une centaine à types
  différents, presque tous de signe ou de pointeur (même largeur).
- Changements essayés (P9.1661) : 15 sans effet ; 3 pires (`ssl_md5_update(…, unsigned int)` dans
  `dricas_ssl3_kdf.c` : 143 ; `ssl_heap_alloc(int)` dans `dricas_ssl_io.c` et `int waveMail_strlen` dans
  `dricas_x509_verify.c` : une `@addr` voisine tombe).
- Arités : `ssl_block_pad_len` (gardé, ci-dessus) ; `PP_ifconfigdown` appelée à deux arguments par `ppp_close_sub`,
  `@addr` qui passe (l'image passe aussi les deux registres : la déclaration de l'appelant différait de la
  définition) ; les `extern` K&R sans paramètres de `ppp_dhc.c` (forme de l'objet, laissée).
- Globales (`symbols/globals.csv`) : mêmes largeurs partout ; seul le signe varie (`u32` contre `long`). Pour
  `dhc_reply_pending` : définition dans l'unité, `extern` séparés, déclaration en tête : 5 partout.

### 8C1FA75C `dhc_udp_callback` : deux choix pour la même source

- Image : cas 1 `mov.l @r1,r2`, cas 2 `mov.l @r1,r0`, cas 4 et 5 `mov.l lit,r0 ; mov.l @r0,r1 ; tst r1,r1`.
- Ici : cas 4 comme le cas 2 (`mov.l lit,r1 ; mov.l @r1,r0`), cas 5 comme l'image. Les cas 4 et 5 ont la même
  source et SHC leur donne deux choix.
- Hypothèse testée : les corps des cas 1 et 2 (fusionnés plus bas par saut croisé) décalent l'état de l'allocateur.
  Formes (pkt, buf, opts - 236 pour `dhc_recv_buf`, ordre des écritures du cas 1) : 15 à 462. Rejetée.

### 8C2356B8 `ssl2_get_server_hello`

- Image, fin : `mov.w @(4,r15),r0 ; mov r13,r4 ; mov.l lit,r3 ; mov r14,r5 ; mov r0,r6 ; mov #104,r0 ; extu.w r6,r6 ;
  mov.l r6,@(r0,r13) ; jsr @r3 ; add #72,r4`. `conn_id_len` est rangé après la préparation des arguments.
- Hypothèse : `waveMail_memcpy(s->conn_id, cur, s->conn_id_len = idlen)`. Mesures : 98 ; avec e : 45 ; avec cid :
  47 à 481. Rejetée (l'ordre des copies e et cid de la phase 124 reste le meilleur).

### 8C22FF40 `ssl_bn_lshift`

- Image : `mov #0,r13 ; mov.l r13,@r6 ; add #4,r6` dans la première boucle, `mov r13,r7` pour c, puis `movt r13`
  pour z. r13 tient words, puis 0, puis z ; p est dans r6.
- Hypothèses : une même variable pour 0 et c (`c = 0` avant la boucle, `*p++ = c`) : 44 et 55 ; z ou words
  réutilisés pour 0 : 24 et 50 ; `register int z` : 53 ; z non signé : 24. Rejetées.

### 8C22F530 `mp_add_word`

- Image, premier mot : `mov.l @(12,r15),r14 ; mov.l @r12+,r4 ; add r4,r14 ; cmp/hs r4,r14 ; mov.l r14,@r13 ; movt r0
  ; cmp/hs r14,r14 ; movt r1 ; add #-1,r1 ; xor #1,r0 ; mov r0,r4 ; neg r1,r1 ; … ; or r1,r4`. C'est le corps de
  `mp_add` (`carry = (x < y) | (s < x)`) avec une retenue d'entrée nulle : `s = 0 + x` vaut x.
- Balayage : ce corps (avec x ou avec w pour la somme) sous 16 jeux de `register` : 48 à 78. La forme versée (20)
  écrit déjà `(w < y) | (w < w)`. Rejetée.

### Options et versions (`ssl_read_data`)

- 5.0r26, 5.0r28 : 30 ; 5.0r31, 5.0r32 : 11 ; 5.1r01 à 5.1r11 : 5 ; 5.0r10 : erreur d'analyse.
- `-cpu=sh2`, `sh2e`, `sh3`, `sh3e` : 83 à 85 ; `-speed`, `-nospeed`, `-pic=1`, `-case=table` : 358 à 470 ;
  `-optimize=0` : 898 ; `-fpu=double`, `-noinline`, `-loop`, `-macsave=0` ou `1`, `-case=ifthen`, `-goptimize`,
  `-debug` : 5. Confirme P9.1662.

## Fichiers modifiés

- `tests/mwshc/shc/dricas_ssl2_rec.c` : prototypes de `ssl_block_pad_len` (deux arguments) et `ssl_cipher_bulk`
  (`unsigned short`) repris de `dricas_ssl_cipher.c`, appel `ssl_block_pad_len(cipher, len + mac)`, ligne « Phase 135 ».
- `tests/mwshc/shc/hitachi_libc_xtostr.c` : `// near 8C12FF50` devenue `// doublon` (P9.1420), ligne « Phase 135 ».
- Lignes « Phase 135 » seulement (code inchangé), 29 blocs : `ask_code.c`, `dricas_bn_add.c` (2), `dricas_bn_div.c`,
  `dricas_bn_dword.c` (2), `dricas_bn_mul.c`, `dricas_bn_shift.c` (2), `dricas_des.c` (2), `dricas_md5.c`,
  `dricas_miniwave.c`, `dricas_ssl2.c` (2), `dricas_ssl3_cipher.c`, `dricas_ssl3_client.c`, `dricas_ssl3_kdf.c`,
  `dricas_ssl3_rec.c` (2), `dricas_ssl_io.c`, `dricas_ua.c`, `dricas_wave_keyword.c`, `dricas_x509.c`,
  `dricas_x509_verify.c`, `mdm_scif_api.c` (2), `ppp_dhc.c` (2), `ppp_pppapi.c` (2).
- `docs/45-codegen-patterns.md` : P9.1660 à P9.1663, 4 lignes d'index.
- Aucun fichier de `symbols/` ni d'outil. Aucun début de fonction nouveau.

## Points à trancher

- **`_xtostr` en `// doublon`** : l'adresse est comptée par la preuve `@library` de `hitachi_libc_asm.c` ; la copie C
  reste comme contexte. À confirmer : `tools/coverage.py` ne doit plus la compter parmi les `near`.
- **Arité prouvée sans changement d'octets** (`ssl2_write_record`) : gardée parce que le sens devient celui de
  l'image. Même règle à appliquer ailleurs : `bin/protocmp.py` du brouillon liste les arités (une seule fausse dans
  les `near`).
- **Déclarations divergentes** (P9.1660, P9.1661) : `ppp_close_sub` et trois prototypes « pires » montrent que des
  objets ont été compilés avec des déclarations différentes des définitions. Les preuves gardent la déclaration qui
  rend l'image ; faut-il le noter dans l'en-tête de ces fichiers ?
- **Impasses à déclarer** : les `near` dont l'écart se réduit à P9.1662 ou P9.1663 (`ssl3_mac_md5`, `ssl3_mac_sha`,
  `ssl_read_data`, `dhc_udp_callback`, `ppp_is_abort`, `des_pc2`, `ssl_des3_cbc_cipher`, `mp_add`,
  `wave_strstr_nocase_substring`) ont été balayées par `permute.py` à chaque phase depuis la 119. Proposition : ne
  plus les reprendre sans outil nouveau.

## Plafonds

- Variantes écrites (hors balayage) : `dhc_udp_callback` 16, `ssl3_send_change_cipher_spec` 14, `ssl3_mac_md5` 11,
  `ssl2_get_server_hello` 11, `ssl_bn_lshift` 9, les autres 0 à 7. Sous les plafonds.
- Balayages de script : `mp_add_word` 32 formes, options et versions 31 (`ssl_read_data`). Sous 300.
- `permute.py` : aucune course (consigne : seulement si une hypothèse rapproche ; aucune ne l'a fait).

## Auto-contrôle

20 éléments tirés au hasard (graine 2026) parmi 183 mesures (`mesures.csv`, `autocontrole.py`), remesurés par
`shcv.py` et `tools/mw_compare.py` : **20/20** conformes. 32 `near` remesurées après les lignes « Phase 135 » :
mêmes écarts qu'au départ (`avant.txt`, `apres.txt`). `tools/run_proofs.sh` sur les 24 fichiers touchés : 24/24,
0 échec ; comptes de fonctions identiques à `HEAD` fichier par fichier. `tools/check_proofs_symbols.py` : 0
contradiction.
