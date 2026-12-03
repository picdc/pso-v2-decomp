# Phase 98, lot 3 : near des fichiers PPP, modem et DNS (îlots SHC)

Compilateur : Hitachi SHC 5.1r13 (options de chaque fichier). Plage de patterns : P9.720 à P9.739
(P9.720 à P9.724 utilisés).

## 0. Bilan

- **16 preuves nouvelles** (`near` passées en `@addr`, 4 610 octets avec les pools) :
  - `mdm_scif_api.c` : 18/18 (avant 11/11) ; 7 nouvelles : `mdm_scif_set_comm_state` 8C205418,
    `mdm_scif_set_comm_state2` 8C20551E, `mdm_scif_set_baud` 8C20561E, `mdm_scif_purge_tx_buffer`
    8C205846, `mdm_scif_purge_rx_buffer` 8C20588C, `mdm_scif_close` 8C2058D2, `mdm_scif_hangup`
    8C20594C ;
  - `ppp_ppplcp.c` : 22/22 (avant 19/19) ; `pp_lcp_request` 8C202AA2, `pp_lcp_ack` 8C202BEC,
    `pp_lcp_nak` 8C202C92 ;
  - `ppp_pppipcp.c` : 23/23 (avant 21/21) ; `pp_ipcp_request` 8C201DEE, `pp_ipcp_ack` 8C201F18 ;
  - `ppp_pppfsm.c` : 21/21 (avant 19/19) ; `PP_fsm_send` 8C20103C, `PP_fsm_proc` 8C201318 ;
  - `ppp_ppppap.c` : 15/15 (avant 13/13) ; `pp_pap_recv_request` 8C2032D0, `pp_pap_recv_reply`
    8C2034BC.
- `near` des fichiers du lot (hors `ppp_dhc.c`) : 66 avant, 50 après.
- `mdm_scif_get_comm_state2` et `mdm_scif_get_comm_state` ont la taille de l'image (160 octets, 10
  de plus) : toute la suite de l'objet SCIF retombe en place (P9.720, P9.623). Elles restent near
  (9 octets chacune).
- `pp_ipcp_check` passe de 31 à 9 octets d'écart (P9.722).
- Impasses levées : P9.146 (par P9.721), P9.100 pour `PP_fsm_send`, `PP_fsm_proc` et
  `pp_pap_recv_reply` (P9.723, P9.724). P9.100 reste ouverte pour `mdm_ddal.c`.
- docs/45 : P9.720 à P9.724 (après P9.670) et cinq lignes d'index (après celle de P9.670).
- Non fait, faute de temps : `dhc_build_*` (P9.346) et `dhc_state_renew`/`rebind` dans
  `ppp_dhc.c`.

## 1. Fichiers modifiés

- `tests/mwshc/shc/mdm_scif_api.c` : macro `GET_COMM_STATE` réécrite (P9.720), sept `@addr`.
- `tests/mwshc/shc/ppp_ppplcp.c` : `option_result = t = pp_lcp_check(...)` et
  `result = t = pp_lcp_check(...)` (P9.721).
- `tests/mwshc/shc/ppp_pppipcp.c` : même forme dans `pp_ipcp_request` ; `ack_char = pullchar(...)`
  à part dans `pp_ipcp_ack` ; second `x = pullchar(bpp)` à part dans `pp_ipcp_check` (near).
- `tests/mwshc/shc/ppp_pppfsm.c` : dernier cas sans `break` dans `PP_fsm_send` ; `default: break;`
  dans cinq `switch` internes de `PP_fsm_proc` (P9.723).
- `tests/mwshc/shc/ppp_ppppap.c` : garde `if (config->id != fsm_p->lastid) return -1;` dans
  `pp_pap_recv_reply` (P9.724) ; `userlen = pullchar(&data);` à part (P9.722).
- Commentaires d'essais mis à jour : `ppp_pk_drv.c` (`DPD_get_rcv_mode`), `mdm_api.c`
  (`mdmPurgeRxBuffer`), `mdm_switch.c`, `mdm_ddal.c` (`GetTxBuffer`), `ppp_pppchap.c`
  (`pp_chap_recv_challenge`), `mdm_scif_api.c` (`get_comm_state*`).
- `docs/45-codegen-patterns.md` (P9.720 à P9.724), ce document.

## 2. Recensement des near restantes

Toutes les `near` des fichiers `ppp_*.c` (hors `ppp_dhc.c`), `mdm_*.c` et `dns.c`, compilées en
`@addr` dans une copie au brouillon, après les changements. Taille SHC : octets de la fonction et
de son pool. Octets différents : sortie de `tools/mw_compare.py`.

| Fichier | Adresse | Fonction | Taille SHC | Octets différents |
|---|---|---|---|---|
| `ppp_iphdr.c` | 8C1FC53C | `PP_ntohip` | 310 | 7 |
| `ppp_mbuf.c` | 8C1FC7B8 | `PP_alloc_mbuf_work` | 42 | 16 |
| `ppp_mbuf.c` | 8C1FC7E6 | `PP_trim_mbuf` | 38 | 26 |
| `ppp_mbuf.c` | 8C1FC8C4 | `PP_pushdown` | 42 | 9 |
| `ppp_mbuf.c` | 8C1FC8EE | `PP_qdata` | 44 | 19 |
| `ppp_pk_drv.c` | 8C1FD7EA | `PP_pkd_lcp_open` | 100 | 4 |
| `ppp_pk_drv.c` | 8C1FDD62 | `DPD_get_rcv_mode` | 44 | 4 |
| `ppp_pk_drv.c` | 8C1FDFAE | `PP_GetPPPStatus` | 338 | 79 |
| `ppp_pk_drv.c` | 8C1FE100 | `PP_ip_route` | 148 | 47 |
| `ppp_pppapi.c` | 8C1FF362 | `ppp_is_abort` | 174 | 15 |
| `ppp_pppapi.c` | 8C1FF410 | `ppp_open_sub` | 1012 | 622 |
| `ppp_ppp.c` | 8C1FE684 | `pp_hdlc_encode` | 764 | 58 |
| `ppp_ppp.c` | 8C1FEA7C | `ppp_recv` | 576 | 531 |
| `ppp_ppp.c` | 8C1FECC0 | `ppp_proc` | 1016 | 12 |
| `ppp_pppchap.c` | 8C1FFBE4 | `pp_chap_recv_challenge` | 552 | 391 |
| `ppp_pppchap.c` | 8C1FFE10 | `pp_chap_recv_response` | 588 | 440 |
| `ppp_pppchap.c` | 8C200058 | `pp_chap_timeout` | 116 | 56 |
| `ppp_pppchap.c` | 8C200086 | `PP_dochap_user` | 90 | 8 |
| `ppp_pppchap.c` | 8C200128 | `PP_chap_proc` | 178 | 41 |
| `ppp_pppchap.c` | 8C2001BA | `PP_chap_init` | 80 | 5 |
| `ppp_pppchap.c` | 8C20020A | `PP_chap_local` | 32 | 1 |
| `ppp_pppchap.c` | 8C20022A | `PP_chap_remote` | 28 | 1 |
| `ppp_pppchap.c` | 8C200264 | `PP_chap_monitor` | 168 | 41 |
| `ppp_pppcon.c` | 8C20032C | `PP_GoScript` | 460 | 58 |
| `ppp_pppcon.c` | 8C2004F8 | `WaitNstrRecv` | 160 | 110 |
| `ppp_pppcon.c` | 8C200598 | `pp_flush_direct_recv` | 58 | 1 |
| `ppp_pppcon.c` | 8C200600 | `get_word` | 340 | 28 |
| `ppp_pppcon.c` | 8C200CDC | `WaitStringConnect` | 372 | 76 |
| `ppp_pppipcp.c` | 8C201A6E | `pp_ipcp_check` | 896 | 9 |
| `ppp_ppplcp.c` | 8C2027B8 | `pp_lcp_check` | 746 | 277 |
| `ppp_ppplcp.c` | 8C202FA8 | `PP_dolcp_open` | 146 | 25 |
| `ppp_tcphdr.c` | 8C204198 | `PP_ntohtcp` | 362 | 28 |
| `mdm_api.c` | 8C2048D4 | `mdmOpen` | 372 | 235 |
| `mdm_api.c` | 8C204BE8 | `mdmSetCommState` | 224 | 9 |
| `mdm_api.c` | 8C204CC8 | `mdmSetCommState2` | 188 | 3 |
| `mdm_api.c` | 8C204E7E | `mdmPurgeTxBuffer` | 178 | 17 |
| `mdm_api.c` | 8C204F30 | `mdmPurgeRxBuffer` | 120 | 3 |
| `mdm_api.c` | 8C204FFE | `mdmFinish_8C204FFE` | 50 | 8 |
| `mdm_ddal.c` | 8C205BA0 | `GetTxBuffer` | 146 | 29 |
| `mdm_ddal.c` | 8C205C32 | `SetRxBuffer` | 182 | 11 |
| `mdm_scif_api.c` | 8C20519C | `mdm_scif_open` | 186 | 16 |
| `mdm_scif_api.c` | 8C2056D4 | `mdm_scif_get_comm_state2` | 160 | 9 |
| `mdm_scif_api.c` | 8C205774 | `mdm_scif_get_comm_state` | 210 | 9 |
| `mdm_scif_ddal.c` | 8C205D18 | `mdm_scif_get_tx_buffer` | 130 | 121 |
| `mdm_scif_ddal.c` | 8C205DA2 | `mdm_scif_set_rx_buffer` | 126 | 97 |
| `mdm_switch.c` | 8C20611A | `mdm_switch_get_comm_state` | 44 | 4 |
| `dns.c` | 8C1FBBC6 | `dns_udp_callback` | 114 | 9 |
| `dns.c` | 8C1FBD1A | `dns_encode_label` | 134 | 20 |
| `dns.c` | 8C1FBEEC | `ADNS_Initialize` | 100 | 34 |
| `dns.c` | 8C1FBF54 | `ADNS_GetTicket` | 104 | 11 |

Les plus petits écarts restants sont des rotations de registres (`PP_chap_local`, `PP_chap_remote`,
`pp_flush_direct_recv` : un octet de pool décalé par une voisine de taille fausse).

## 3. Formes trouvées

- **P9.720** (`mdm_scif_get_comm_state*`) : 0 et 1 dans des locales (`register char one`, `char
  zero` affecté juste avant le test de longueur), octet de SCSMR2 rangé dans `char s[1]` jamais
  relu, lecture par `short t`, tests en `== 0`, longueur en trois branches. 150 puis 160 octets.
  Écart restant : la lecture de SCSMR2 va dans r14 (t), r3 chez l'image ; 64 dans r0, r1 chez
  l'image.
- **P9.721** : `r = t = check(...); if (r == -1)` avec `int t`. L'affectation dans le test étendait
  deux fois la valeur.
- **P9.722** : `v = pullchar(...);` à part, puis le test.
- **P9.723** : fin de `switch` sans `break`, ou `default: break;`.
- **P9.724** : garde en tête au lieu du corps imbriqué.

## 4. Impasses (formes essayées)

- **`mdm_scif_get_comm_state*` (9 octets)** : t `int`, `short`, `unsigned short`, `register` ;
  `register` sur chaque locale (32 combinaisons) ; 720 ordres de déclaration ; `s` volatile ou
  `char[1]` ; affectations en chaîne (`smr = s = SCSMR2`, `smr = (char)(s = SCSMR2)`, six formes) ;
  `smr` `char`, `short`, `long`.
- **`pp_chap_recv_challenge`/`response`** (552 contre 556, 588 contre 584 ; elles fixent les sept
  autres near de l'objet) : 64 combinaisons (`value_size` int16 ou int, `register`, `pullchar` à
  part ou par `int t`, `len` en tête). L'image garde la valeur brute de `pullchar` (r11) et sa copie
  étendue (r14) ; aucune forme ne la rend.
- **`pp_ipcp_check` (9 octets)** : premier `pullchar` à part ou par `int t`, `x` int ou `register`,
  `else` après les blocs qui finissent par `break` ou `return` (six sites).
- **`DPD_get_rcv_mode` (4 octets)** : `else` après le `return` (6 octets) ; `else` avec une locale
  `int` ou `char` (2 octets, valeur dans r4 au lieu de r1) ; casts, `mode[0]`, pointeur local.
- **`mdmSetCommState2`, `mdmPurgeRxBuffer` (3 octets)** : `else` après le `return`, `if (st != 0)
  {}`, évènement en `if/else`, `return` final, type de `mdmOpenStatus` (char, unsigned, signed,
  volatile).
- **`mdm_switch_get_comm_state` (4 octets)** : `mdm_switch_mode` volatile, locale `long`,
  `default: return`.
- **`GetTxBuffer` (29 octets)** : 16 combinaisons de `register`, locale `register` inutilisée,
  copie `register` de `req`. L'image garde `dst` dans r13 seul (r14 libre).
- **`pp_lcp_check`** : aucun test avec affectation (P9.722 sans objet).
- **`ppp_proc`** : le seul site P9.722 est sans effet (12 octets).

## 5. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 16 preuves à ajouter (liste au §0).
- P9.146 est levée par P9.721, P9.100 en partie par P9.723 et P9.724. Selon la consigne, leurs
  lignes ne sont pas modifiées : à corriger à l'intégration (section et index).
- P9.720 est une forme « taille seulement » : `one`, `zero`, `t` et `s` sont des hypothèses.
- `PP_fsm_proc` : `default: break;` dans cinq `switch` sur six est une hypothèse de forme ; dans
  TERM_REQ il ajoute 10 octets d'écart. Les `default` des `switch` d'ECHO_REQ et du cas par défaut
  sont neutres (non ajoutés).
- `ppp_dhc.c` (`dhc_build_*`, `state_renew`/`rebind`) : non traité.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1358 as expected: 1358 failed: 0
  errors: 0` ; 14 229 fonctions recompilées identiques ; 30 contre-épreuves.
- `python3 tools/check_proofs_symbols.py -v` : 14 168 fonctions prouvées, **0 contradiction**.
- Aucun processus laissé en cours. Les scripts d'essai sont restés au brouillon (hors dépôt).

## 7. Auto-contrôle (graine 2026)

20 éléments tirés (`random.seed(2026)`, `random.sample` sur la liste triée) parmi les 178
étiquettes `@addr` et `near` des dix fichiers modifiés. Chacun est relu contre
`symbols/functions.csv` (nom à l'adresse) et, pour les `@addr`, contre `mw_compare.py` (MATCH).

- **20/20 conformes** (19 `@addr` MATCH, 1 `near` : `PP_ip_route` 8C1FE100). Quatre noms sont sous
  la forme `r10.libppp.a._PP_...` dans functions.csv (étiquettes existantes, acceptées par le
  contrôle).
- `pp_lcp_nak` 8C202C92, preuve nouvelle de cette phase, figure dans l'échantillon.
