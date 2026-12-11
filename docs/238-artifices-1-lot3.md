# 238 — Artifices des preuves SHC, puis `near` SHC, lot 3 (phase 134)

_Chantier de `specs/133-artifices-1/`, US3, lot 3. Worktree `wt/p134-3`, branche `phase134-3`. Sous-agent ;
l'agent principal intègre. 2026-12-11. Brouillon durable : `../scratch/p134/lot3/`
(`shcv.py` variantes mesurées, `v/*.py` les variantes, `bin/addnotes.py` lignes « Phase 134 », `bin/protocmp.py`
prototypes contre preuves, `mesures.csv`, `autocontrole.py`)._

## Bilan

| Mesure | Valeur |
|---|---:|
| Artifices des `@addr` SHC recensés | **7** dans 7 fonctions (8 lignes) |
| Artifices retirés | **1** : `&fd;` de `fstream_write` 8C239D96 (prototype prouvé de l'appelée, P9.1600) |
| Artifices gardés | 6, chacun avec son écart sans lui (4 à 490 octets) |
| `@addr` tombées | **0** (13 fichiers remesurés, mêmes comptes que le dépôt principal) |
| `near` SHC passées | **0** sur 32 fonctions (33 étiquettes) ; aucun écart en baisse |
| Patterns versés | P9.1600 (prouvé), P9.1601, P9.1602 (observés) ; 3 lignes d'index |
| `check_proofs_symbols.py` | 0 contradiction |
| Auto-contrôle | 20/20 |

Lecture d'ensemble :

- La seule forme ordinaire qui marche vient du code déjà prouvé : `fstream_write` appelle `AvetcpSend`, dont la
  preuve (`ppp_tcppapi.c`) prend `short nh, AT_UBYTE *buf, short len`. Avec ce prototype, SHC range `fd` en pile et
  le relit dans le créneau du `jsr`, comme l'image. `&fd;` n'est plus utile.
- Les familles du jeu (P8.3080 à P8.3102) ne passent pas en SHC. SHC propage les constantes et les copies de même
  type (P9.1602). Une aide `#pragma inline` met ses locales en pile et change toute la fonction (P9.1601).
- Les autres `&x;` (`&dummy;`, `&r;`) gardent une variable scalaire en pile, rangée dans un créneau de saut : seule
  une adresse prise ou `volatile` le donne.

## Partie A : tableau des artifices

« Sans » : écart (octets, `tools/mw_compare.py`) sans l'artifice ni autre changement. « Var. » : variantes écrites
(hors `permute.py`).

| Fichier | Adresse | Artifice | Forme essayée ou retenue | Sans | Résultat | Var. |
|---|---|---|---|---:|---|---:|
| `dricas_fstream.c` | 8C239D96 `fstream_write` | `&fd;` (P8.2762) | prototypes prouvés `short AvetcpSend(short, unsigned char *, short)` et `AvetcpReceive` idem (P9.1600) | 28 | **MATCH** (6/6) | 27 |
| `mdm_scif_api.c` | 8C20594C `mdm_scif_hangup` | `&dummy;` (P8.2762) | `char dummy[1]` : 527 ; pointeur `*dp = SCFTDR2` : 538 ; `volatile char dummy` : MATCH (non versé) | 490 | gardé | 4 |
| `dricas_miniwave.c` | 8C238B0C `waveMail_strstr_substring` | `&r;` (P9.460) | `register` sur `n`, `end`, `p`, `q` : 66 à 69 ; copie chaînée de `r` : 70 ; `r` en tête ou en bloc : 71 | 71 | gardé | 15 + `permute.py` |
| `dricas_heap.c` | 8C239B7A `ssl_heap_free` | écriture morte `e = prev + 1;` (P9.949) | `e` relu (`e->p = h`, `e->p = next`) : 7 ; boucle `while ((next = prev[1].p) != 0)` : 130 à 136 ; aide qui range et relit `prev[1].p` : 98 à 148 ; sans `g` : 11 | 7 | gardé | 30 + `permute.py` |
| `hitachi_libc_fmtin.c` | 8C12D414 `fmtin_scan_float` | 2 lectures mortes `switch (in->f1) { default: … }` (P9.871) | cas `l`/`L` à corps égaux : 168 à 174 ; `if`/`else` égaux, ternaire : 134 | 150, 115 | gardé (voir plus bas) | 8 |
| `dricas_random.c` | 8C233BBC `ssl_random_digest` | aide constante `digest_key_len()` (P9.946) | `4`, `len = 4;`, `int k = 4`, `k = 4` à quatre places, `n = 4` dans l'argument : 2 ; aide qui appelle `rc4_set_key` : 59 à 61 ; `k2 = 4; k = k2;` : 63 | 2 | gardé | 23 + `permute.py` |
| `dricas_memfile.c` | 8C232282 `ssl_castore_open` | aide constante `fd_min()` (P9.946) | `< 0`, `n = 0` ou `r = 0` puis `< n`, tests inversés, `else if`, `||` : 4 à 6 ; `switch` : 145 ; aide qui range et relit `s->fd` : 146 à 179 | 4 | gardé | 29 + `permute.py` |

### 8C239D96 `fstream_write` : retiré (P9.1600)

- Image : `mov.l r4,@(4,r15) ; mov.l r6,@r15 ; jsr @r3 ; mov.l @(4,r15),r4`. `fd` est rangé puis relu dans le créneau
  du `jsr`. Sans `&fd;`, SHC passe `fd` dans r4 et n'ouvre pas de cadre (28 octets, deux autres fonctions décalées).
- Le prototype du fichier était `short AvetcpSend(int, void *, int)`. La preuve de l'appelée (`ppp_tcppapi.c`,
  8C204566) est `short AvetcpSend(short nh, AT_UBYTE *buf, short len)`. Avec ce prototype : MATCH, 6/6. Le premier
  paramètre `short` suffit ; `unsigned int` aussi ; `long` : 28.
- Lecture : la valeur convertie pour l'appel n'est pas propagée (même famille que P9.1460). Aucun `exts` : l'appelée
  convertit.
- Autres essais : copie `f = fd` (`unsigned int`, `long`, `unsigned long`) : 6 (rangée, mais l'ordre des deux
  rangements s'inverse) ; pointeur `*p` : 42 ; tableau `f[1]` : 38 ; paramètre `unsigned int fd` : MATCH (non retenu,
  type sans raison).
- Versé : les deux prototypes (`AvetcpReceive` aussi, même preuve ; `FStream_Read` inchangée). L'en-tête du fichier
  et une ligne « Phase 134 » le disent.

### 8C20594C `mdm_scif_hangup` : gardé

- L'image range chaque relecture de `SCFTDR2` dans `@r15` (`mov.b r3,@r15`). `dummy` est un scalaire de la case 0,
  avant `port` (@4) et `mask` (@12). Sans adresse prise, SHC supprime ces rangements et réorganise le cadre (490).
- Un tableau `dummy[1]` garde les rangements mais va après les scalaires (case 16, adresse dans r9) : 527.
- Seul `volatile char dummy` donne MATCH. Voir « Points à trancher ».

### 8C238B0C `waveMail_strstr_substring` : gardé

- L'image garde `r` en pile ; le décrément est rangé dans le créneau du `bt.s` (`mov.l r2,@r15`). C'est P9.460 : une
  adresse prise, pas un `volatile`. Elle sauve aussi r13 et r14 (`end`, `n`).
- `permute.py` 10 min depuis la forme sans `&r;` (graine 13404, 9 613 essais) : 31, par `register` et cinq copies
  sans raison (`_t802 = slen; _t460 = _t802;` …) : rejeté.

### 8C239B7A `ssl_heap_free` : gardé

- Sans l'écriture morte : 7 octets. `g` (`h + 2`) et `prev + 1` échangent r0 et r1 ; le calcul de `prev + 1` est hissé
  dans les deux cas.
- `e` relu là où l'image écrit `prev[1].p` : 7, sans changement. L'écriture morte placée avant le premier test :
  MATCH aussi (même artifice).
- `permute.py` 10 min (graine 13401, 12 410 essais) : 7.

### 8C12D414 `fmtin_scan_float` : gardé, l'image a la lecture

- L'image charge `in->f1` (`mov.b @(1,r14),r0`, 8C12D80C et 8C12D836) puis écrase r0 sans test. Le `switch` à un seul
  `default` reproduit ce chargement. Ce n'est pas un artifice d'allocation : la lecture est dans le code.
- Les formes à vrais cas (`'l'`, `'L'`) gardent une comparaison (`cmp/eq #108,r0`) : 134 à 174.

### 8C233BBC et 8C232282 : aides P9.946 gardées (P9.1602)

- `ssl_random_digest` : sans l'aide, l'adresse de `rc4_set_key` passe de r3 à r2 (2 octets). La constante 4 est
  propagée à travers toute locale ou paramètre réutilisé : les formes P8.3101 disparaissent avant l'attribution.
- `ssl_castore_open` : sans l'aide, `s->mode` et 0x281 échangent r1 et r2 dans la seconde branche (4 octets). Même
  constat.
- `permute.py` 10 min chacune (graines 13403 et 13402 ; 12 812 et 11 151 essais) : 2 et 4.

### Hors du recensement

- `&n; &dst;` (`ask_codes_to_sjis`), `ssl_dw_add;` (`ssl_bn_mul_word`), `&r;` (`wave_strstr_nocase_substring`, deux
  copies) : dans des `near`, pas des `@addr`.
- `&klen;` (`main_snssyn`), `(&w->conj)` (`make_bsmem`) : copies `// doublon`, déjà prouvées par la bibliothèque.
- `wave_align_pad` (`dricas_wave_keyword.c`, P9.744) : fonction de calage inventée pour aligner le pool. C'est un
  artifice de structure, hors des catégories de la mission ; non traité.

## Partie B : `near` SHC

Familles neuves seulement : `#pragma inline` (équivalent de P8.3080), affectation dans la condition, locale
réutilisée. Puis un angle tiré de la partie A : prototypes repris des preuves des appelées (types, pas présence).

### Vérification de `#pragma inline` (5.1r13)

- Accepté sur une fonction `static` ou externe de la même unité. Il doit précéder toute déclaration de la fonction
  (sinon erreur 2805, « already declared »).
- Une aide `static` non appelée ne change pas l'objet (`dricas_fstream.c` : 6/6).
- Une fonction externe sous le pragma reste émise et est développée à l'appel (`mdm_scif_get_comm_state2` :
  mêmes octets que la macro).
- Dans une fonction cible, l'aide change le cadre et l'attribution : pire partout (P9.1601).

### Tableau des `near`

« Avant » : écart de l'en-tête. « Essais phase 134 » : meilleures mesures. `—` : non tentée (familles neuves sans
prise ; écart dominé par des causes déjà décrites).

| Fichier | Adresse | Fonction | Avant | Essais phase 134 | Var. | Résultat |
|---|---|---|---:|---|---:|---|
| `dricas_ssl3_rec.c` | 8C236EFA | `ssl3_mac_md5` | 1 | `q` réutilisée pour `&seq.lo` : 245 ; `q = q + 1` : 247 ; `q = q2` : 54 ; `p = p + 4` : 216 ; prototypes prouvés (`sha1_update` `int`, `ssl_cipher_bulk`/`mac` `unsigned short`, `ssl_des_cbc_cipher`) : 1 | 10 | sans gain |
| `dricas_ssl3_rec.c` | 8C237098 | `ssl3_mac_sha` | 1 | mêmes prototypes : 1 | 5 | sans gain |
| `dricas_ssl2.c` | 8C2356B8 | `ssl2_get_server_hello` | 4 | — | 0 | non tentée |
| `dricas_ssl_io.c` | 8C237968 | `ssl_read_data` | 5 | `(unsigned int)(t = s->nread) >= len` : 7 ; `len <= …` : 10 ; `t` réutilisée pour `len` : 5 ; `n` dans la condition : 423 | 4 | sans gain |
| `ppp_dhc.c` | 8C1FA75C | `dhc_udp_callback` | 5 | aide `#pragma inline` cas 4 et 5 : 494, cas 4 : 421 ; `(r = dhc_reply_pending) != 0` : 5 ; copie de `pkt + 16` : 14 | 4 | sans gain |
| `ask_code.c` | 8C1F79E4 | `ask_codes_to_sjis` | 6 | — (familles de la phase 130 déjà vues) | 0 | non tentée |
| `dricas_bn_mul.c` | 8C22FE70 | `ssl_bn_mul_word` | 6 | sans la lecture morte : 10 ; boucle tournée (`goto`) : 100 ; aide en ligne du pas : 146 | 3 | sans gain |
| `dricas_miniwave.c` | 8C239A76 | `wave_strstr_nocase_substring` | 7 | — | 0 | non tentée |
| `ppp_pppapi.c` | 8C1FF362 | `ppp_is_abort` | 8 | — (cause interne, P9.1501) | 0 | non tentée |
| `dricas_des.c` | 8C232CEE | `des_pc2` | 9 | — (phase 133 : mêmes familles) | 0 | non tentée |
| `mdm_scif_api.c` | 8C2056D4 | `mdm_scif_get_comm_state2` | 9 | appel en ligne de `mdm_scif_get_comm_state` (`#pragma inline`) : 9 | 2 | sans gain |
| `mdm_scif_api.c` | 8C205774 | `mdm_scif_get_comm_state` | 9 | même essai : 9 | 0 | sans gain |
| `dricas_ssl3_cipher.c` | 8C236882 | `ssl3_send_change_cipher_spec` | 11 | prototypes prouvés (4) : 11 | 5 | sans gain |
| `dricas_wave_keyword.c` | 8C239A76 | `wave_strstr_nocase_substring` | 12 | — | 0 | non tentée |
| `dricas_x509_verify.c` | 8C231CA0 | `ssl_verify_cert_chain` | 13 | aides en ligne des codes d'erreur : 338, 379 ; prototypes prouvés : 13 | 5 | sans gain |
| `dricas_des.c` | 8C2330EC | `ssl_des3_cbc_cipher` | 14 | — (phase 133 : mêmes familles) | 0 | non tentée |
| `dricas_x509.c` | 8C23024E | `asn1_time_to_seconds` | 14 | aide en ligne des nombres à deux chiffres : 471, 503 | 2 | sans gain |
| `dricas_bn_add.c` | 8C22F530 | `mp_add_word` | 20 | — | 0 | non tentée |
| `dricas_ssl3_client.c` | 8C234BAC | `ssl_send_client_hello` | 20 | — | 0 | non tentée |
| `ppp_dhc.c` | 8C1FB948 | `dhc_parse_ack` | 21 | — | 0 | non tentée |
| `dricas_bn_add.c` | 8C22F498 | `mp_add` | 22 | — | 0 | non tentée |
| `dricas_ssl2_rec.c` | 8C237B76 | `ssl2_write_record` | 22 | — | 0 | non tentée |
| `dricas_bn_shift.c` | 8C22FF40 | `ssl_bn_lshift` | 24 | — | 0 | non tentée |
| `dricas_bn_div.c` | 8C22F7D8 | `ssl_bn_div_word` | 31 | prototypes prouvés (`ssl_bn_sub_words`, `ssl_bn_cmp_words` non signés) : 31 | 3 | sans gain |
| `dricas_ssl3_kdf.c` | 8C236114 | `ssl3_generate_key_block` | 36 | — | 0 | non tentée |
| `dricas_bn_dword.c` | 8C22F966 | `ssl_word_mul` | 37 | — | 0 | non tentée |
| `dricas_bn_dword.c` | 8C22F9BC | `ssl_dw_div_word` | 40 | — | 0 | non tentée |
| `dricas_md5.c` | 8C23356A | `ssl_md5_transform` | 93 | — | 0 | non tentée |
| `dricas_bn_shift.c` | 8C230052 | `ssl_bn_rshift` | 97 | — | 0 | non tentée |
| `dricas_ssl2.c` | 8C235944 | `ssl2_send_client_master_key` | 135 | — (P9.1561 : aide en ligne pire) | 0 | non tentée |
| `dricas_ua.c` | 8C23859C | `UA_Query` | 137 | — | 0 | non tentée |
| `hitachi_libc_xtostr.c` | 8C12FF50 | `_xtostr` | 347 | — | 0 | non tentée |
| `ppp_pppapi.c` | 8C1FF410 | `ppp_open_sub` | 622 | prototypes prouvés (`_PP_delay(unsigned short)`, `PP_pkd_*` en `int16`) : 622 à 692 | 5 | sans gain |

### Prototypes repris des preuves des appelées (angle de la partie A)

- `bin/protocmp.py` compare les `extern` des fichiers à `near` aux définitions `@addr` des autres fichiers : 223
  paires, dont une soixantaine à types différents (`int` contre `unsigned int`, `int` contre `short`, `void *` contre
  un type de structure).
- Essais (22 variantes, 5 fichiers, une à une puis toutes) : aucun octet ne change dans une `near`. Les écarts de
  signe à même largeur ne créent pas de copie. Seul un rétrécissement (`int` → `short`) sur une valeur vivante en pile
  agit (P9.1600) ; aucune `near` restante n'a ce cas.
- Ce n'est pas la famille épuisée de P9.1560 (prototypes présents ou absents) : ici le type vient de la preuve.

## Fichiers modifiés

- `tests/mwshc/shc/dricas_fstream.c` : prototypes de `AvetcpSend` et `AvetcpReceive` repris de `ppp_tcppapi.c`,
  `&fd;` retiré, en-tête et ligne « Phase 134 ».
- Lignes « Phase 134 » seulement (code inchangé) : `mdm_scif_api.c` (8C20594C, 8C2056D4), `dricas_miniwave.c`,
  `dricas_heap.c`, `hitachi_libc_fmtin.c`, `dricas_random.c`, `dricas_memfile.c`, `dricas_ssl_io.c`, `ppp_dhc.c`,
  `dricas_ssl3_rec.c`, `dricas_bn_mul.c`, `dricas_x509_verify.c`, `dricas_x509.c`.
- `docs/45-codegen-patterns.md` : P9.1600 à P9.1602, 3 lignes d'index.
- Aucun fichier de `symbols/` ni d'outil. Aucun début de fonction nouveau.

## Points à trancher

- **`volatile char dummy`** (8C20594C) : MATCH, comme `&dummy;`. `dummy` reçoit la relecture d'un registre
  matériel (`SCFTDR2`). Le même fichier d'objet garde déjà `volatile int i` pour les attentes (`mdm_scif_hw_init`,
  8C206228). Faut-il ranger ce `volatile` parmi les usages matériels admis, ou garder `&dummy;` signalé ?
- **Lectures mortes de `fmtin_scan_float`** : l'image contient le chargement mort de `in->f1`. La forme le reproduit
  au lieu de l'inventer. À sortir du compte des artifices ?
- **`#pragma inline`** : admis par la mission si l'aide est de la même unité et ne change pas le sens. Aucune preuve
  versée n'en dépend dans ce lot ; les aides P9.946 déjà versées (`fd_min`, `digest_key_len`) restent les seules.
- **Prototypes repris des preuves** (P9.1600) : changer un prototype pour le type prouvé de l'appelée est une forme
  ordinaire (le code de l'appelée fait foi). À étendre aux autres fichiers SHC quand une variable reste en pile.

## Plafonds

- Variantes écrites : `ssl_heap_free` 30, `ssl_castore_open` 29, `fstream_write` 27, `ssl_random_digest` 23,
  `waveMail_strstr_substring` 15, les autres 2 à 10. Partie B : 59 en tout (prototypes compris). Sous les plafonds.
- `permute.py` : 4 courses de 10 min (`ssl_heap_free`, `ssl_castore_open`, `ssl_random_digest`,
  `waveMail_strstr_substring`), `--jobs 2`, arrêt à l'heure. Aucun balayage au-delà des variantes listées.

## Auto-contrôle

20 éléments tirés au hasard (graine 2026) parmi 36 mesures (`mesures.csv`, `autocontrole.py`), remesurés avec
`tools/mw_compare.py` : **20/20** conformes (4 `MATCH`, 16 écarts). `tools/run_proofs.sh` sur les 13 fichiers
touchés : 13/13, 0 échec ; comptes identiques au dépôt principal (`mw_compare.py`, fichier par fichier).
`tools/check_proofs_symbols.py` : 0 contradiction.
