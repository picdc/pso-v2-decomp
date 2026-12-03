# Phase 99, lot 3 : near des fichiers PPP, modem, DNS et libc (îlots SHC)

Compilateur : Hitachi SHC 5.1r13 (options de chaque fichier). Plage de patterns : P9.780 à P9.799
(P9.780 à P9.785 utilisés).

## 0. Bilan

- **14 preuves nouvelles** (`near` passées en `@addr`, 2 078 octets avec les pools) :
  - `ppp_pppchap.c` : 12/12 (avant 3/3) ; 9 nouvelles : `pp_chap_recv_challenge` 8C1FFBE4,
    `pp_chap_recv_response` 8C1FFE10, `pp_chap_timeout` 8C200058, `PP_dochap_user` 8C200086,
    `PP_chap_proc` 8C200128, `PP_chap_init` 8C2001BA, `PP_chap_local` 8C20020A, `PP_chap_remote`
    8C20022A, `PP_chap_monitor` 8C200264 ;
  - `ppp_mbuf.c` : 6/6 (avant 3/3) ; `PP_alloc_mbuf_work` 8C1FC7B8, `PP_trim_mbuf` 8C1FC7E6,
    `PP_pushdown` 8C1FC8C4 ;
  - `ppp_dhc.c` : 18/18 (avant 17/17) ; `dhc_find_option` 8C1FA98C ;
  - `mdm_switch.c` : 11/11 (avant 10/10) ; `mdm_switch_get_comm_state` 8C20611A.
- Rapprochements sans preuve : `pp_ipcp_check` 9 → 5 octets (P9.782) ; `ppp_recv` taille juste
  (576 → 580 octets, 531 → 360 octets d'écart, P9.781) ; `_app_atans` et `_app_sins` écrites en C
  (`hitachi_libc_2.c`, taille juste, 6 octets d'écart chacune).
- `near` des fichiers du lot : 91 avant (plus 2 sans code dans `hitachi_libc_2.c`), 77 après (plus
  2 avec code).
- docs/45 : P9.780 à P9.785 (après P9.724) et six lignes d'index (après celle de P9.724).

## 1. Fichiers modifiés

- `tests/mwshc/shc/ppp_pppchap.c` : `value_size = pullchar(&data);` à part (P9.722), `if (name_len
  != 0)` (P9.780), `strcpy(&message[0], …)` dans les deux branches (P9.781) ; neuf `@addr`.
- `tests/mwshc/shc/ppp_mbuf.c` : `PP_trim_mbuf` en if imbriqués avec `bp = *bpp` ; `(char
  *)&bp->head[0]` ; `bp->data = pp_mbuf_work[type].buf` (P9.784) ; trois `@addr`.
- `tests/mwshc/shc/ppp_dhc.c` : locale `int r` dans `dhc_find_option` (P9.783) ; commentaires
  de `dhc_poll`, `dhc_state_discover`, `dhc_state_renew`.
- `tests/mwshc/shc/mdm_switch.c` : `switch (mdm_port_state[1])` (P9.785).
- `tests/mwshc/shc/ppp_pppipcp.c` : ordre des deux écritures (P9.782) ; commentaire.
- `tests/mwshc/shc/ppp_ppp.c` : `&ppp_recv_frame[0]` dans `ppp_recv` ; commentaire.
- `tests/mwshc/shc/hitachi_libc_2.c` : `_app_atans`, `_app_sins` en C (near), deux `@sym`
  (`app_atan_scale` 8C291308, `app_sin_scale` 8C291340, déjà dans globals.csv).
- Commentaires d'essais seuls : `ntinf_inf.c`, `mdm_api.c`, `mdm_scif_api.c`, `ppp_pk_drv.c`.
- `docs/45-codegen-patterns.md`, ce document.

## 2. Recensement des near restantes

Écart en octets (`mw_compare.py`, copie au brouillon où chaque `near` devient `@addr`).

| Fichier | Fonction | Taille | Écart | Nature |
|---|---|---|---|---|
| `ppp_dhc.c` | `dhc_udp_callback` | 454 | 20 | registres |
| `ppp_dhc.c` | `dhc_poll` | 278 | 24 | r1/r2 de `TIMER_GetCounter`, rotation |
| `ppp_dhc.c` | `dhc_get_state` | 56 | 2 | r3/r2, rotation héritée de `dhc_poll` |
| `ppp_dhc.c` | `dhc_state_discover` | 364 | 38 | r2/r3 après `dhc_udp_open` ; cas 2 |
| `ppp_dhc.c` | `dhc_state_request` | 316 | 39 | registres |
| `ppp_dhc.c` | `dhc_state_renew` | 388 | 78 | r9/r10 (n, &dhc_renew_wait_ms) |
| `ppp_dhc.c` | `dhc_state_rebind` | 410 | 353 | taille |
| `ppp_dhc.c` | `dhc_state_release` | 342 | 31 | registres |
| `ppp_dhc.c` | `dhc_build_discover`/`request`/`release` | 408/450/322 | 290/267/196 | P9.346 |
| `ppp_dhc.c` | `dhc_parse_ack` | 492 | 323 | P9.346 |
| `ppp_iphdr.c` | `PP_ntohip` | 310 | 7 | registres |
| `ppp_mbuf.c` | `PP_qdata` | 44 | 19 | ordre des instructions |
| `ppp_pk_drv.c` | `PP_pkd_lcp_open` | 100 | 4 | r5/r2 |
| `ppp_pk_drv.c` | `DPD_get_rcv_mode` | 44 | 4 | r1/r2 |
| `ppp_pk_drv.c` | `PP_GetPPPStatus`, `PP_ip_route` | 338/148 | 79/47 | registres |
| `ppp_pppapi.c` | `ppp_is_abort`, `ppp_open_sub` | 174/1012 | 15/622 | |
| `ppp_ppp.c` | `pp_hdlc_encode`, `ppp_recv`, `ppp_proc` | 764/580/1016 | 58/360/11 | |
| `ppp_pppcon.c` | `PP_GoScript`, `WaitNstrRecv`, `pp_flush_direct_recv`, `get_word`, `WaitStringConnect` | | 58/110/1/28/76 | |
| `ppp_pppipcp.c` | `pp_ipcp_check` | 896 | 5 | r3/r2 (1er pullchar), r2/r1 (pull32) |
| `ppp_ppplcp.c` | `pp_lcp_check`, `PP_dolcp_open` | 746/146 | 277/25 | |
| `ppp_tcphdr.c` | `PP_ntohtcp` | 362 | 28 | |
| `mdm_api.c` | `mdmOpen`, `mdmSetCommState`, `mdmSetCommState2`, `mdmPurgeTxBuffer`, `mdmPurgeRxBuffer`, `mdmFinish_8C204FFE` | | 235/9/3/17/3/8 | r1/r2 du test de `mdmOpenStatus` |
| `mdm_ddal.c` | `GetTxBuffer`, `SetRxBuffer` | 146/182 | 29/11 | |
| `mdm_scif_api.c` | `mdm_scif_open`, `get_comm_state2`, `get_comm_state` | 186/160/210 | 16/9/9 | P9.720 |
| `mdm_scif_ddal.c` | `get_tx_buffer`, `set_rx_buffer` | 130/126 | 121/97 | |
| `dns.c` | `dns_udp_callback`, `dns_encode_label`, `ADNS_Initialize`, `ADNS_GetTicket` | | 9/20/34/11 | |
| `ntinf_inf.c` | 13 near | | 2 à 48 | `ntInfSummerTime`, `ntInfExternalModem` 2 octets trop courtes : le pool commun décale cinq voisines |
| `ntinf_us.c` | 7 near | | 1 à 169 | `netinfus_load` 10 octets trop courte (constantes non repliées) |
| `hitachi_libc_*` | `_fmtin`, `fmtin_scan_*`, `_fmtout`, `fmtout_format_int`, `_in_asins`, `_in_logs`, `strtol`, `_rnd`, `_its`, `_calcfpow`, `_calcint`, `_in_modfs`, `_mult`, `_setsbit`, `_sub`, `_app_atans`, `_app_sins` | | 6 à 1 045 | |
| `sh4scif.c` | `isr_frxi` | 288 | 9 | r2/r3 |

## 3. Formes trouvées

- **P9.780** : `if (x != 0)` dans un if à part, pour un int16 : une seule extension gardée.
- **P9.781** : `&tab[0]` au lieu du nom du tableau (adresse gardée dans un registre sauvé).
- **P9.782** : deux écritures émises dans l'ordre inverse du source.
- **P9.783** : valeur de retour lue dans une locale `int`.
- **P9.784** : `tab[i].champ` au lieu de `bp->champ`.
- **P9.785** : globale lue comme `tab[1]` d'indice constant (adresse dans r0).
- Relecture P9.581 : aucune near périmée hors de l'objet pppchap (toutes les near ont été
  recompilées en `@addr` au brouillon) ; `dhc_state_renew` n'a plus le repli du littéral signalé en
  phase 98 (taille juste, reste r9/r10).

## 4. Impasses (formes essayées)

- **`mdm_scif_get_comm_state*` (9)** : `s[0] = SCSMR2` puis `smr = s[0]`, `smr = s[0] = SCSMR2`,
  union `{char ; short}`, `smr` char : 156 à 216 octets.
- **`pp_ipcp_check` (5)** : premier pullchar en if/else ou à part, `x` int ou register, second
  pullchar dans une autre locale, cas compressé en if/else, `<= 0`.
- **`DPD_get_rcv_mode`, `PP_pkd_lcp_open` (4)**, **`mdmSetCommState2`, `mdmPurgeRxBuffer` (3)** :
  balayage automatique `if (x)`/`if (x != 0)`/`if (!x)`/`== 0`, `&x[0]` : sans effet.
- **`dhc_get_state`, `dhc_poll`** : locale, `(void)`, `(int)`, pointeur local ; register sur
  now/last, opérations écrites en entier, borne inversée.
- **`dhc_state_discover`** : `if (dhc_udp_socket >= 0) ; else { … }` : 38 → 26 octets (non
  retenu) ; le reste (cas 2) suit P9.785 avec un tableau fictif `dhc_vars`, qui casse 7 fonctions
  s'il est appliqué au fichier.
- **`dhc_state_renew`** : register sur n, now ou r ; n long ou unsigned ; test inversé ; `n >= 300`.
- **`dhc_build_*`, `dhc_parse_ack`** : non repris (P9.346, autos en pile ; aucune forme nouvelle).
- **`ntInfSummerTime`, `ntInfExternalModem` (2 octets trop courtes)** : `(flag & 1) != 1` donne la
  taille (62/90) mais `and ; cmp/eq` au lieu de la recharge de 0x9DC et de `tst #1` ;
  `if (flag & 1) r = 1;` (64) ; goto vers un `return 0` commun, `&&`, if imbriqués, volatile, champ
  de bits, `(&ni->comm_info)->flag`, `ni[0]` (60). Avec les deux tailles justes, cinq near suivantes
  du fichier tombent juste : forme compensatoire non retenue.
- **`ntinf_check_valid_ext` (2)** : ternaire, test inversé, `else`, `else if`, cast, conditions
  regroupées.
- **`ppp_recv`** : c unsigned char/char/unsigned/register (592), `ppp_recv_mbuf` volatile (616),
  tests sans `!= 0`, `& 0xff`.
- **`PP_qdata`** : `&bp->buf[0]`, `ppp_qdata_mbuf.buf`, `memcpy(bp->buf, …)`, locale p.
- **`_app_atans`/`_app_sins`** : `return x * r`, `r * x`, `x2 = r` puis `x * x2` ou `x2 * x`,
  `r *= x`, `x *= r`, `(x2 = r) * x`, `r = x * r` (40 octets).
- **libc jamais tentée** (`__in_coss`, `_in_exps`, `_log10`, FUN_8c12f09a, FUN_8c12f218, `_xti`,
  `xtostr_round_digits`) : non tentée faute de temps. `_log10` (74 octets) bascule FPSCR.PR autour
  de calculs double (`lds fpscr`, `float`, `ftrc`) : il faut d'abord un modèle de `double` sous
  `-fpu=single`.
- **`netinfus_load`** : non repris (constantes 4 + 1, 60 + 68 calculées dans l'image ; voir
  phase 98).

## 5. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 14 preuves à ajouter (liste au §0).
- `ppp_pppchap.c` : l'objet pppchap est entier (12/12) ; l'étiquette `@unit-partial` du fichier
  peut passer en unité complète si la plage 8C1FFA98-8C2002F7 est couverte.
- P9.785 réécrit `mdm_switch_mode` en `mdm_port_state[1]` dans une seule fonction ; la fonction
  cachée 8C206004 (non étiquetée) garde `mdm_switch_mode`.
- `_app_atans`/`_app_sins` : les deux `#pragma section` ajoutées ne changent pas les 24 preuves du
  fichier.
- Rendement : ~2,3 M jetons d'entrée cumulés (estimation), ~200 appels d'outils, 14 fonctions.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1362 as expected: 1362 failed: 0
  errors: 0` ; 14 265 fonctions recompilées identiques ; 30 contre-épreuves.
- `python3 tools/check_proofs_symbols.py -v` : 14 198 fonctions prouvées, **0 contradiction**.
- Aucun processus laissé en cours. Les scripts d'essai sont restés au brouillon.

## 7. Auto-contrôle (graine 2026)

20 éléments tirés (`random.seed(2026)`, `random.sample` sur la liste triée) parmi les 244 étiquettes
`@addr` et `near` des onze fichiers modifiés, relus contre `symbols/functions.csv` (nom à l'adresse)
et, pour les `@addr`, contre `mw_compare.py` (MATCH).

- **20/20 conformes** (15 `@addr` MATCH, 5 `near`). Deux noms sont sous la forme
  `r10.libppp.a._…` dans functions.csv (étiquettes acceptées par le contrôle).
- `PP_chap_proc` 8C200128, preuve nouvelle de cette phase, figure dans l'échantillon.
