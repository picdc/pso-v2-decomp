# 223 — SHC 8, lot 4 (phase 119, US2) : PPP, modem, DNS, libc Hitachi

_Chantier de `specs/118-shc-8/`, US2, lot 4. 15 fichiers de `tests/mwshc/shc/`, 25 `near`. SHC 5.1r13.
2026-12-06._

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` du lot | 25 |
| Prouvées (`@addr`) | 4 (PP_ntohip, ppp_proc, _calcfpow, _in_asins) |
| Améliorées, encore `near` | 2 (_in_atans 320 → 59, _its 205 → 47) |
| Sans gain | 19 |
| Preuves perdues | 0 |
| Patterns versés | P9.1060, P9.1061, P9.1062, P9.1063 |

Méthode : une file de `permute.py` (deux recherches à la fois, `--jobs 4 --iters 1000000 --max-minutes 10`)
sur toutes les `near`, par écart croissant ; en parallèle, variantes écrites à la main (outil du lot :
copie, `near` → `@addr`, `mw_compare.py`, diff aligné sur les adresses de l'image).

## 1. Tableau par `near`

« Variantes » : variantes écrites et compilées à la main (ou par le petit balayage d'écritures mortes
`dw.py`, compté dedans). « Permute » : minutes de `permute.py`, nombre d'essais.

| Adresse | Nom | Fichier | Écart (octets) avant → après | Variantes | Permute (min, essais) | Forme qui a marché / cause de l'impasse |
|---|---|---|---|---:|---|---|
| 8C1FC53C | PP_ntohip | ppp_iphdr.c | 7 → **MATCH** | 12 | 0 (vérif.) | écriture morte `if (0) *bpp = bp;` (P9.1060) |
| 8C1FECC0 | ppp_proc | ppp_ppp.c | 11 → **MATCH** | 4 (+3 à la main) | 0 (vérif.) | `x = x + 1` pour InPAP et InIPCP (P9.1062) |
| 8C12C578 | _calcfpow | hitachi_libc_xcvt3.c | 13 → **MATCH** | 34 | 0,2 (160 essais) | `sh` en `unsigned long` (P9.1063), trouvé par permute |
| 8C12E3AC | _in_asins | hitachi_libc_inf.c | 167 → **MATCH** | 15 | 4,2 (2 587) | copie `register float xr = x`, `register unsigned int k`, `register float r`, trouvé par permute |
| 8C12E4A0 | _in_atans | hitachi_libc_inf.c | 320 → 59 | 4 | 10 (12 607) | k, s `unsigned int` + copie `register int kr = k` (amélioration retenue, encore `near`) ; reste : partage de 0x7f800000 contre 1 |
| 8C12EF20 | _its | hitachi_libc_xcvt3.c | 205 → 47 | 16 | 10 (11 744) | copies `o = off`, `l = len` (amélioration retenue) ; reste r10/r11 et queue de boucle |
| 8C12EB10 | _in_exps | hitachi_libc_inf.c | 2 → 2 | 23 | 10 (7 034) | ordre de deux chargements ; `e = e - 1`, copies, types : rien |
| 8C12F7C0 | _rnd | hitachi_libc_xcvt3.c | 6 → 6 | 18 | 10 (6 430) | créneau de délai du `bf.s` |
| 8C12F950 | _setsbit | hitachi_libc_xcvt.c | 3 → 3 | 15 | 10 (8 913) | registres temporaires |
| 8C12FF50 | _xtostr | hitachi_libc_xtostr.c | 353 → 353 | 1 | 10 (19 068) | structure va_arg et pile ; permute : 127 avec un cast `(short)sp->prec` qui change le sens (prec est `int`) et ne rend pas le `exts.w` de l'image : rejetée ; sans le cast 300 (réordonnancements seuls, non retenu) |
| 8C2048D4 | mdmOpen | mdm_api.c | 2 → 2 | 4 | 10 (8 867) | constante 1 en registre sauvé ; aide en ligne (P9.946) sans effet |
| 8C2056D4 | mdm_scif_get_comm_state2 | mdm_scif_api.c | 9 → 9 | 30 (les deux) | 10 (6 549) | `t` partage r14 avec `zero` ; meilleure écriture morte : 7, non retenue |
| 8C205774 | mdm_scif_get_comm_state | mdm_scif_api.c | 9 → 9 | (ci-dessus) | 10,4 (5 825) | idem |
| 8C23E404 | copyPhoneNumber | ntinf_us.c | 2 → 2 | 9 | 10 (9 601) | registres temporaires |
| 8C1FA75C | dhc_udp_callback | ppp_dhc.c | 5 → 5 | 6 | 10 (4 394) | registres temporaires |
| 8C1FB948 | dhc_parse_ack | ppp_dhc.c | 21 → 21 | 4 | 10 (7 566) | registres ; permute sans gain |
| 8C1FBEEC | ADNS_Initialize | dns.c | 34 → 34 | 23 | 10 (10 033) | permute : 7 avec une forme qui change le sens (boucle `_t27++`, stockage avant chargement) : rejetée ; P9.1061 |
| 8C1FD7EA | PP_pkd_lcp_open | ppp_pk_drv.c | 4 → 4 | 21 | 10 (5 944) | registres temporaires |
| 8C1FDD62 | DPD_get_rcv_mode | ppp_pk_drv.c | 4 → 4 | 21 | 10 (6 711) | r1/r2 échangés |
| 8C1FF362 | ppp_is_abort | ppp_pppapi.c | 8 → 8 | 10 | 10 (7 383) | registres |
| 8C1FF410 | ppp_open_sub | ppp_pppapi.c | 622 → 622 | 2 | 10 (14 258) | allocation globale ; permute : 263 avec une forme qui change le sens (`_t284` lu avant d'être écrit) : rejetée ; types de `timeout`/`start` seuls : pire |
| 8C1FE684 | pp_hdlc_encode | ppp_ppp.c | 58 → 58 | 98 | 10 (9 387) | constante 4 de `len` non propagée ; 36 avec deux écritures mortes (non retenu) ; permute 27 avec une forme qui change le sens (`len -= hdr_len` déplacé hors du `if`) : rejetée |
| 8C1FEA7C | ppp_recv | ppp_ppp.c | 360 → 360 | 6 | 10 (13 274) | `ppp_recv_mbuf` gardé en registre, l'image le relit ; permute : 197 avec deux formes qui changent le sens (`cnt++` perdu, `escape \|= 1` après `continue`) : rejetée ; copie de `len` seule : pire |
| 8C200CDC | WaitStringConnect | ppp_pppcon.c | 7 → 7 | 17 | 11 (7 425) | `mov #48` sorti de la boucle dans l'image |
| 8C201A6E | pp_ipcp_check | ppp_pppipcp.c | 2 → 2 | 14 | 10 (4 565) | registres temporaires |

## 2. Formes qui ont marché

- **`PP_ntohip`** (8C1FC53C, `ppp_iphdr.c`) : `if (0) *bpp = bp;` juste avant le `return` final. L'écriture est
  éliminée ; elle ajoute un usage à `bp` et `bpp`, et SHC range `bp` en r11, la constante 0 en r10, comme
  l'image (P9.1060). Commentaire sur la ligne (décision du 2026-12-04). `if (0) bp->cnt = 0;` donne trop de
  poids (bp passe avant bpp) ; `if (0) bp = bp;` ou `bp++` n'ont pas d'effet.
- **`ppp_proc`** (8C1FECC0, `ppp_ppp.c`) : `ppp_p->InPAP = ppp_p->InPAP + 1;` et
  `ppp_p->InIPCP = ppp_p->InIPCP + 1;` au lieu de `x++`. Le bloc CHAP garde `x++`. Source ordinaire, sans
  artifice (P9.1062). Les phases 109 et 110 avaient essayé `++x`, `x += 1`, pas `x = x + 1`.
- **`_calcfpow`** (8C12C578, `hitachi_libc_xcvt3.c`) : le compteur `sh` (0 à 7) en `unsigned long` au lieu
  d'`int`. Même code pour `sh`, mais k, 0x80 et `a` prennent r11, r10, r9 comme l'image (P9.1063). Trouvé par
  permute en 160 essais, après 34 variantes à la main.
- **`_in_asins`** (8C12E3AC, `hitachi_libc_inf.c`) : copie de `x` dans `register float xr`, `k` en
  `register unsigned int`, `r` en `register float`. k reste dans r4 et 8 est rechargé, comme l'image. Trouvé
  par permute (2 587 essais) ; temporaire renommée `xr`, `4 & k` remis en `k & 4`. Même sens.
- **`_in_atans`** (8C12E4A0, amélioration) : la même idée (k et s en `unsigned int`, copie `register int kr`
  pour les tests) rend 320 → 59 octets. Forme nettoyée d'après le meilleur résultat de permute.
- **`_its`** (8C12EF20, amélioration) : copies `o = off` et `l = len` autour de `_umemcmp` et `_sub` :
  205 → 47 octets. Forme nettoyée d'après le meilleur résultat de permute.

## 3. Impasses notables

- **Registres temporaires r1 à r3** (`mdmOpen` hors constante, `copyPhoneNumber`, `pp_ipcp_check`,
  `DPD_get_rcv_mode`, `PP_pkd_lcp_open`, `ppp_is_abort`, `dhc_udp_callback`, `_setsbit`) : ni l'écriture morte
  (P9.1060), ni l'aide en ligne qui rend une constante (P9.946), ni `x = x + 1` ne les touchent ; permute non
  plus (10 minutes chacune).
- **`mdmOpen`** : la constante 1 de `ret = 1` reste en registre sauvé même passée par une aide en ligne (P9.946).
  Une aide `static` émise entre deux fonctions décale les `bsr` des voisines (15/18) ; `#pragma section` autour
  n'y change rien.
- **`mdm_scif_get_comm_state(2)`** : `t` (lecture de SCSMR2) partage r14 avec `zero` ; l'image le lit dans r3.
  Une écriture morte après `s[0] = t;` rend le 32 en r3 (9 → 7 octets) sans séparer `t` de `zero` ; non retenue.
  Une écriture morte après `zero = 0;` n'est pas pliée (P9.1061).
- **`pp_hdlc_encode`** : l'image ne propage pas la constante 4 de `len` (`mov r8,r2` contre `mov #4,r2`), d'où
  un usage de plus et l'ordre r8/r10/r11. Deux écritures mortes `if (0) ppp_p->OutError = len;` rendent 58 → 36
  octets (ppp_p et accm justes) ; non retenues (deux artifices, plafond de 100 variantes presque atteint).
- **`ADNS_Initialize`** : l'image range `p` en pile (jamais relu) et garde `in_def_domain` en r4. `if (0)` sur
  `p` n'est pas plié : r14 tient 0 (P9.1061).
- **`ADNS_Initialize`, `pp_hdlc_encode`** : les meilleurs résultats de permute (7 et 27 octets) changent le sens
  (boucle qui incrémente une autre variable, stockage avant chargement, `len -= hdr_len` sorti du `if`) :
  rejetés.
- **`WaitStringConnect`** : l'image sort `mov #48` de la boucle (invariant), pas `#57`. Aucune forme de boucle
  (for, while, goto, test inversé, `c - '0'` à part) ne le reproduit.
- **`_rnd`** : `*q = *q & ~mk;` sort le stockage du créneau du `bf.s` mais le met avant `extu.b` (6 octets aussi).

## 4. Points à trancher

- `PP_ntohip` : écriture morte `if (0) *bpp = bp;` (admise par la décision du 2026-12-04, commentaire sur la
  ligne). À relire.
- `ppp_proc` : forme `x = x + 1` dans deux blocs, `x++` dans le troisième (CHAP). C'est un fait sur la source
  (bloc par bloc), pas un artifice.
- `_in_asins` : trois `register` et une copie de `x` ; `_calcfpow` : un `unsigned long` pour un compteur de 0 à 7.
  Ce sont des formes ordinaires trouvées par permute, sans artifice. À relire.
- `_in_atans`, `_its` : améliorations gardées dans la source alors qu'elles restent `near`. À garder ou non.
- `symbols/proofs.csv` n'est pas mis à jour (agent principal).

## 5. Écarts aux consignes

- Aucun pragma `opt_*`, aucun `volatile` ajouté, `@flags` inchangés (les essais de `-size`, `-speed`,
  `-macsave=0` sur `hitachi_libc_xcvt3.c` n'ont pas été gardés).
- `pp_hdlc_encode` : 98 variantes écrites (dont 70 par `dw.py`), près du plafond de 100.
- `_xtostr`, `ppp_open_sub`, `ppp_recv` : passés à permute en fin de phase seulement (après la file principale).
- Les meilleurs résultats de permute qui changent le sens (`ADNS_Initialize` 7, `pp_hdlc_encode` 27, `ppp_recv` 197,
  `ppp_open_sub` 263, `_xtostr` 127) sont rejetés. Ils sont notés pour donner des pistes ; aucun n'est dans la source.
- Le compte des variantes inclut les essais qui ne compilent pas (premier passage de `dw.py`).

## 6. Auto-contrôle

Script `auto.py` (brouillon) : 20 lignes du tableau tirées avec `random.seed(2026)` ; pour chacune, l'écart
« après » est remesuré (`mw_compare.py` sur le fichier, ou copie avec la `near` passée en `@addr`).

- 20 lignes tirées : 1, 2, 3, 4, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 25.
- 19 conformes du premier coup (4 MATCH, 15 écarts identiques).
- 1 écart corrigé : `ppp_open_sub` mesure 622 octets, pas 599. Le 599 venait du commentaire `near` d'une phase
  passée ; permute part aussi de 622. Tableau et commentaire corrigés (« 622 octets (599 noté avant la
  phase 119) »).
- Autres contrôles : `tools/run_proofs.sh` sur les 15 fichiers : 15/15, 0 échec, 192 fonctions identiques ;
  `check_proofs_symbols.py -v` : 0 contradiction. Aucune `@addr` perdue. Aucun `#pragma`, `volatile` ni
  `@flags` ajouté (`git diff` relu).
