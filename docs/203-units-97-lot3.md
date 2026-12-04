# Phase 100, lot 3 : PPP, modem, DNS et libc (îlots SHC, `near` proches, suite)

Compilateur : Hitachi SHC 5.1r13 (options de chaque fichier). Plage de patterns : P9.840 à P9.859
(P9.840 à P9.842 utilisés). Aucun script Ghidra.

## 0. Bilan

- **1 preuve nouvelle** : `xtostr_round_digits` 8C13064E (96 octets), statique de l'objet `_xtostr`
  jamais tentée, dans un fichier nouveau `hitachi_libc_xtostr.c` (1/1).
- **1 fichier nouveau sans preuve** : `hitachi_libc_log10.c`, objet `__log10` entier (8C12F050-
  8C12F337) en trois `near` : `_log10` (code identique, seul le pool commun est décalé),
  `FUN_8c12f09a` (frexp statique, cadre 24 contre 28), `FUN_8c12f218` (modf statique, 4 octets de
  trop). La libc « double » (sans `-fpu`) se recompile : les bascules FPSCR.PR viennent du
  compilateur.
- Aucune `near` du recensement levée. Les deux cibles de tête (`ntInfSummerTime`,
  `ntInfExternalModem`) restent à 2 octets ; la forme des retours de l'image est trouvée (if
  imbriqués), pas la recharge de 0x9DC.
- `near` des fichiers du lot : 88 avant, 91 après (3 nouvelles dans `hitachi_libc_log10.c`).
- docs/45 : P9.840, P9.841 (prouvés), P9.842 (observé) après P9.785 ; trois lignes d'index après
  celle de P9.785.

## 1. Fichiers modifiés

- `tests/mwshc/shc/hitachi_libc_xtostr.c` (nouveau) : `xtostr_round_digits` en `@addr` (P9.840,
  P9.841). Écrite sans `static` : SHC n'émet pas une statique jamais appelée (même code).
- `tests/mwshc/shc/hitachi_libc_log10.c` (nouveau) : `_log10`, `FUN_8c12f09a`, `FUN_8c12f218` en
  `near`, compilées sans `-fpu` ; `@sym` `_duchek`, `_mvito4b`, `_lsft`, `_errno` (déjà nommés).
- Commentaires d'essais seuls : `ntinf_inf.c` (`ntInfSummerTime`, `ntInfExternalModem`),
  `ppp_pppipcp.c` (`pp_ipcp_check`), `ppp_pk_drv.c` (`DPD_get_rcv_mode`), `mdm_api.c`
  (`mdmPurgeRxBuffer`), `hitachi_libc_xcvt.c` (`_calcint`).
- `docs/45-codegen-patterns.md`, ce document.

## 2. Recensement des `near` par fichier

Écart en octets (`mw_compare.py` sur une copie au brouillon où chaque `near` devient `@addr`,
relecture P9.581 comprise : aucune `near` du lot ne passe telle quelle).

| Fichier | `@addr` | `near` | Écarts (octets) |
|---|---:|---:|---|
| `ppp_dhc.c` | 18 | 12 | `dhc_get_state` 2, `dhc_udp_callback` 20, `dhc_poll` 24, `dhc_state_release` 31, `discover` 38, `request` 39, `renew` 78, `dhc_build_*` 196 à 290, `dhc_parse_ack` 323, `rebind` 353 |
| `ppp_iphdr.c` | 5 | 1 | `PP_ntohip` 7 |
| `ppp_mbuf.c` | 6 | 1 | `PP_qdata` 19 |
| `ppp_pk_drv.c` | 23 | 4 | `PP_pkd_lcp_open` 4, `DPD_get_rcv_mode` 4, `PP_ip_route` 47, `PP_GetPPPStatus` 79 |
| `ppp_pppapi.c` | 8 | 2 | `ppp_is_abort` 15, `ppp_open_sub` 622 |
| `ppp_ppp.c` | 7 | 3 | `ppp_proc` 11, `pp_hdlc_encode` 58, `ppp_recv` 360 (taille juste) |
| `ppp_pppcon.c` | 10 | 5 | `pp_flush_direct_recv` 1, `get_word` 28, `PP_GoScript` 58, `WaitStringConnect` 76, `WaitNstrRecv` 110 |
| `ppp_pppipcp.c` | 23 | 1 | `pp_ipcp_check` 5 |
| `ppp_ppplcp.c` | 22 | 2 | `PP_dolcp_open` 25, `pp_lcp_check` 277 |
| `ppp_tcphdr.c` | 1 | 1 | `PP_ntohtcp` 28 |
| `mdm_api.c` | 12 | 6 | `mdmSetCommState2` 3, `mdmPurgeRxBuffer` 3, `mdmFinish_8C204FFE` 8, `mdmSetCommState` 9, `mdmPurgeTxBuffer` 17, `mdmOpen` 235 |
| `mdm_ddal.c` | 3 | 2 | `SetRxBuffer` 11, `GetTxBuffer` 29 |
| `mdm_scif_api.c` | 18 | 3 | `get_comm_state2` 9, `get_comm_state` 9, `mdm_scif_open` 16 |
| `mdm_scif_ddal.c` | 0 | 2 | `set_rx_buffer` 97, `get_tx_buffer` 121 |
| `dns.c` | 14 | 4 | `dns_udp_callback` 9, `ADNS_GetTicket` 11, `dns_encode_label` 20, `ADNS_Initialize` 34 |
| `ntinf_inf.c` | 45 | 13 | `ntInfSummerTime`, `ntInfExternalModem` (2 octets trop courtes, cinq voisines décalées par le pool) ; autres 2 à 48 |
| `ntinf_us.c` | 0 | 7 | `netinfus_wait_done` 1 (pool), 14 à 169 |
| `sh4scif.c` | 10 | 1 | `isr_frxi` 9 |
| `hitachi_libc_2.c` | 24 | 2 | `_app_atans` 6, `_app_sins` 6 |
| `hitachi_libc_xcvt.c` | 8 | 5 | `_calcint` 30, `_setsbit` 123, `_sub` 125, `_in_modfs` 129, `_mult` 173 |
| `hitachi_libc_fmtin.c` | 3 | 3 | `_fmtin` 10, `fmtin_scan_int` 20, `fmtin_scan_float` 1 045 |
| `hitachi_libc_fmtout.c` | 3 | 2 | `_fmtout` 96, `fmtout_format_int` 180 |
| `hitachi_libc_inf.c` | 0 | 2 | `_in_asins` 213, `_in_logs` 278 |
| `hitachi_libc_xcvt3.c` | 0 | 3 | `_rnd` 20, `_its` 205, `_calcfpow` 320 |
| `hitachi_libc_strtol.c` | 0 | 1 | `strtol` 6 |
| `hitachi_libc_log10.c` (nouveau) | 0 | 3 | `_log10` 6 (pool), `FUN_8c12f218` 173 (4 octets de trop), `FUN_8c12f09a` 248 (cadre) |
| `hitachi_libc_xtostr.c` (nouveau) | 1 | 0 | — |

## 3. Formes trouvées

- **P9.840** (prouvé) : `*(buf + i)` au lieu de `buf[i]` dans une boucle : deux pointeurs
  d'induction (test sur r6, écriture sur r5) au lieu de trois.
- **P9.841** (prouvé) : `i = n - 1; (*(buf + i))++; for (; i > 0; i--)` : l'adresse commune est
  rangée en pile (`mov.l r5,@r15`) et relue après l'écriture d'octet ; cadre de 4 octets.
- **P9.842** (observé) : sans `-fpu`, `if (r = f())` rend `tst r0,r0 ; bt.s ; mov r0,r4` ;
  `if ((r = f()) != 0)` donne `cmp/eq #0,r0`.
- Libc double : un fichier sans `-fpu` rend le code de l'image pour `_log10` (`float fpul,dr2`,
  `ftrc`, bascules `or 0x80000` / `and 0xFFE7FFFF` autour des calculs et des appels), comme
  `_duchek` (P9.21). Le membre `_log10.obj` de `Gnu/libsh4nlfzn.a` sert de guide (lecture seule).
- `ntInfSummerTime` : la forme en if imbriqués (`if (r == 0) { r = …; if (r == 0) { ni = …; if
  (flag & 0x80000000) { if (flag & 1) return 1; } } } return 0;`) rend l'ordre de l'image (return 1
  en ligne, return 0 commun en fin, 62 octets avec la recharge manquante) ; il manque la recharge
  `mov.w` de 0x9DC avant la seconde lecture et r2/r3 du premier littéral.

## 4. Impasses (formes essayées)

- **`ntInfSummerTime`, `ntInfExternalModem` (2 octets)** : la recharge de 0x9DC ne vient d'aucune
  forme : register sur ni ou r, `!= 0`, `>> 31`, `(Sint32)flag < 0`, `0x80000000UL`, octet
  `((Uint8 *)&flag)[3]`, volatile, étiquette ou goto avant le second test, `do/while (0)`,
  `ntinf_data` relu (charge aussi ntinf_data), `NetworkCommonInfo *c` (62 octets mais `add` puis
  `@(4,r4)`), cast `(Uint8 *)ni + 0x9DC`, fonction `#pragma inline` (statique émise), locale `f`
  (62 octets, `mov #1 ; tst`), ternaire après `return 0` (66 octets ; les cinq voisines tombent
  juste car 66 + 86 = 62 + 90 : compensation, non retenue), versions 5.0r26 à 5.1r11 (même code).
- **`pp_ipcp_check` (5)** : x déclaré en tête, premier pullchar à part, temporaire int32 du pull32
  d'IPCP_ADDRESS, `else` après le `break` de `!request` (9 octets), `else` au lieu du `break` du cas
  compressé. Restent r3/r2 du premier pullchar et r2/r1 du pull32.
- **`DPD_get_rcv_mode` (4)** : pointeur local, `mode[0]`, `*&g`, `(&g)[0]`, `char *p = &g` (pire),
  retour par locale, if positif, `else`.
- **`mdmPurgeRxBuffer` (3)** : `(&mdmOpenStatus)[0]`, `*&`, pointeur, `(int)`, bloc if positif,
  `set_imask` dans les deux branches ou `return` dans le bloc, `mask` int/char/unsigned/register.
  La forme du membre R10.1 (`SEND_EVENT_HANG`) donne aussi r2 ici, alors que le membre a r1.
- **`_calcint` (30)** : P9.840 dans la boucle, `&buf[8 - n]`, `q = t + 8 - n`, `&t[8 - n]`.
- **`FUN_8c12f09a`** (objet `_log10`) : l'image range trois adresses en pile (p = &x + 6, h =
  &x + 4, buf autour des appels) et garde &x (r13), 0x800f (r8), 16 (r9), buf, buf + 1, `_mvito4b`
  et e dans les sept registres sauvés. Essais : `((unsigned short *)&x)[3]` direct, pointeurs p et
  h, `xp`, `b = buf`, `m` short/int/long/register, `n` local, `(*e = …) + 1022 == 0`, `== -1022`.
- **`FUN_8c12f218`** : 4 octets de trop ; k = 52 - n recopié deux fois avant le saut (image : k
  dans r5, copie dans r0 à chaque usage) ; 0x7ff à gauche, masque avant décalage, casts, k % 32 à
  part, register sur k ou n, ordre des déclarations. `m` unsigned ou register déplace m.
- **Non tentés faute d'usage** : `__in_coss` 8C12EA08, `_in_exps` 8C12EB10 (corps flottants
  simples, famille de `_in_asins`, P9.381/P9.346), `_xti` 8C12FC3C (724 octets, appelle `_log10`),
  `mdmSetCommState2`, `mdm_scif_get_comm_state*`, `_app_atans`/`_app_sins`, `ppp_recv` et le reste
  du recensement (P9.840 à P9.842 n'y ont pas été essayés, sauf sur `_calcint`).

## 5. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 1 preuve à ajouter (`xtostr_round_digits` 8C13064E,
  `tests/mwshc/shc/hitachi_libc_xtostr.c`).
- `xtostr_round_digits` est écrite sans `static` (statique dans l'image) : le nom vient de
  functions.csv (ANALYSIS), aucun renommage.
- `hitachi_libc_log10.c` n'a aucun `@addr` (0/0) : il documente l'objet. Le prouver demande
  `FUN_8c12f09a` à l'octet (allocation des registres sauvés).
- docs/45 : sections P9.840 à P9.842 avant « ## 10. Méthode de travail », index après la ligne
  P9.785.
- Rendement : faible (1 fonction, 96 octets) ; ~170 appels d'outils, ~3 M jetons d'entrée cumulés
  (estimation), environ 2 h 30.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1364 as expected: 1364 failed: 0
  errors: 0` ; 14 292 fonctions recompilées identiques ; 30 contre-épreuves.
- `python3 tools/check_proofs_symbols.py -v` : 14 224 fonctions prouvées, **0 contradiction**.
- Aucun processus laissé en cours. Les scripts d'essai sont restés au brouillon.

## 7. Auto-contrôle (graine 2026)

20 éléments tirés (`random.seed(2026)`, `random.sample` sur la liste triée) parmi les 144
étiquettes `@addr` et `near` des sept fichiers modifiés ou créés, relus contre
`symbols/functions.csv` (nom à l'adresse) ; les `@addr` sont MATCH dans `run_proofs.sh`.

- **20/20 conformes** (14 `@addr`, 6 `near`). Deux noms sont sous la forme `r10.libppp.a._…` ou
  `r11.libmdmapi.a._…` dans functions.csv (`PP_doipcp_compress`, `mdmClose` : étiquettes acceptées
  par le contrôle).
- Deux `near` nouvelles de `hitachi_libc_log10.c` (`_log10`, `FUN_8c12f218`) figurent dans
  l'échantillon ; `xtostr_round_digits` n'y figure pas (MATCH vérifié à part).
