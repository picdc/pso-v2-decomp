# Phase 83, lot 3 : access_ppp_tcp, seconde moitié (8C1FC1D8-8C20631A)

Spec : `specs/082-shc-2/` (US2). Worktree `phase83-3`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single -size` (docs/45 P9.1, P9.62).

## 0. Résumé

- **100 fonctions prouvées à l'octet** sur 322, 7 734 octets (pools compris), en **14 fichiers**
  `tests/mwshc/shc/` (`@unit-partial access_ppp_tcp`). 6 fonctions restent « near » (sans `@addr`).
- **Objets complets** (toutes les fonctions de l'objet prouvées) : `tcp_call`, `emb_misc`, `iphdr`
  sauf `PP_ntohip`, `main0`, `md5c`, `misc`, `pc`, `ppcomdev`, `pppcmd`, `timer`, `tcppapi`,
  `mdmOpt_`. L'aiguillage `mdm*` est prouvé pour ses 10 fonctions de `functions.csv` sur 11.
- **Découverte** : la pile PPP est compilée avec **`-size`** (P9.62). Sans elle, `PP_TimerTask` et
  `PP_main` ne correspondent pas. `-macsave=0` est observé dans `mbuf` (P9.63).
- **docs/45** : P9.60 à P9.70 et 11 lignes d'index (après la ligne P9.7).
- Contrôles : voir §8.

## 1. Objets de la seconde moitié (frontières, ordre)

Les membres de `ppp.elf.lib` et `mdmapi.elf.lib` (R10.1, `tools/external/katana-sdk-r10.1/Mwerks`)
donnent l'ordre des fonctions ; chaque objet de l'image suit son membre (fin = pool, objet suivant
aligné sur 4). Les noms de membres sont tronqués à 15 caractères dans l'archive ; `tcp_call` et
`timer` ont dû être extraits à la main (le `ar` GNU refuse `tcp_call.obj.el`).

| Image | Membre | Fonctions | Prouvées | Fichier |
|---|---|---:|---:|---|
| 8C1FC1D8-8C1FC29F | `tcp_call.obj` | 5 | 5 | `ppp_tcp_call.c` |
| 8C1FC2A0-8C1FC3DB | `emb_misc.obj` | 8 | 8 | `ppp_emb_misc.c` |
| 8C1FC3DC-8C1FC71B | `iphdr.obj` (+ statique `pp_cksum_partial`) | 6 | 5 | `ppp_iphdr.c` |
| 8C1FC71C-8C1FC7B7 | `main0.obj` | 2 | 2 | `ppp_main0.c` |
| 8C1FC7B8-8C1FC967 | `mbuf.obj` | 7 | 3 | `ppp_mbuf.c` |
| 8C1FC968-8C1FD62B | `md5c.obj` (RFC 1321, statiques comprises) | 9 | 9 | `ppp_md5c.c` |
| 8C1FD62C-8C1FD68F | `misc.obj` | 4 | 4 | `ppp_misc.c` |
| 8C1FD690-8C1FD78B | `pc.obj` | 6 | 6 | `ppp_pc.c` |
| 8C1FD78C-8C1FE193 | `pk_drv.obj` (autre build : `DPD_get_statistics` absent, `pd_*` en plus) | 27 | 0 | — |
| 8C1FE194-8C1FE50F | `ppcomdev.obj` (+ `pp_com_is_set`) | 16 | 16 | `ppp_ppcomdev.c` |
| 8C1FE510-8C1FF207 | `ppp.obj` | 10 | 0 | — |
| 8C1FF208-8C1FFA97 | `pppapi.obj` | 11 | 0 | — |
| 8C1FFA98-8C2002F7 | `pppchap.obj` | 14 | 0 | — |
| 8C2002F8-8C20032B | `pppcmd.obj` | 2 | 2 | `ppp_pppcmd.c` |
| 8C20032C-8C200F57 | `pppcon.obj` | 15 | 0 | — |
| 8C200F58-8C20188B | `pppfsm.obj` | 21 | 0 | — |
| 8C20188C-8C2024F3 | `pppipcp.obj` | 24 | 0 | — |
| 8C2024F4-8C203173 | `ppplcp.obj` | 23 | 0 | — |
| 8C203174-8C203723 | `ppppap.obj` | 15 | 0 | — |
| 8C203724-8C204013 | `slhc.obj` | 11 | 0 | — |
| 8C204014-8C204303 | `tcphdr.obj` | 2 | 0 | — |
| 8C204304-8C2045D7 | `tcppapi.obj` (`pppcall_wrap` = AvepppClose) | 15 | 15 | `ppp_tcppapi.c` |
| 8C2045D8-8C2047AB | `timer.obj` (sans `PP_recvproc`) | 9 | 9 | `ppp_timer.c` |
| 8C2047AC-8C2047FB | `mdmOpt_.obj` | 6 | 6 | `mdm_opt.c` |
| 8C2047FC-8C20502F | `mdmAPI_.obj` (implémentation A) | 17 | 0 | — |
| 8C205030-8C205E4B | implémentation B (`mdm_scif_*` + DDAL) | ~32 | 0 | — |
| 8C205E4C-8C206227 | aiguillage `mdm*` (propre à ce build) | 11 (+8 hors csv) | 10 | `mdm_switch.c` |
| 8C206228-8C20634F | `mdm_scif_hw_init`, `mdm_scif_hw_restore` | 2 | 0 | — |

Noms des fichiers : préfixe `ppp_` + nom du membre, `mdm_` pour le modem. Le lot 2 (8C1F30F8-
8C1FC1D7 : `ask_*`, `dhc_*`, `ADNS_*`) a d'autres membres : pas de collision probable.

## 2. Faits de source

- La pile est du **KA9Q NOS** adapté par ACCESS (`put32`, `pullup`, `pushdown`, `struct ip`,
  `struct timer`, `htonip`, `cksum`, `doppp_active`) ; `md5c.c` est celui de la RFC 1321, mot pour mot
  (`MD5Transform` : 2 712 octets, MATCH).
- Les traces sont `dbPrint(1, "DEBUG: %s(%d)\n", __FILE__, __LINE__)` ; fichiers
  `custom\emb_misc.c`, `custom\main0.c`, `tcppapi\tcppapi.c` (lignes 119, 125, 129, 132, 135, 146,
  154, 161, 184 ; 52, 58, 62).
- En-têtes utilisés : `at_api.h` (codes 0x4101..0x4131, structures `AT_*param`), `aveppp.h`
  (prototypes Aveppp), `mdmAPI.h` (`MDS_DCB` de 12 octets, `MDM`).
- `pppcall` rend un `int` (P9.66) ; `pp_random_seed`/`pp_random_state`, `PADDING`, le condensé MD5,
  la donnée de `AvetcpInitialize` sont des statiques des membres (déclarées `extern` ici pour vérifier
  leur adresse par `@sym`).
- Noms locaux aux preuves (`@sym`, absents de `globals.csv`) : `emb_misc_dbg_fmt`, `emb_misc_file`,
  `main0_dbg_fmt`, `main0_file`, `tcppapi_dbg_fmt`, `tcppapi_file` (chaînes), `pp_mbuf_work`
  (8C509DE8), `PADDING` (8C337EB0), `DspImage` (8C338010), `CountryImage` (8C33EFBC, noms des données
  du membre R10.1, écart 0x6FAC identique), `tcppapi_init_arg` (8C338008), `pp_com_rx_buf`
  (8C50BBE4), `pp_com_tx_buf` (8C50C864).

## 3. Bilan par fichier

| Fichier | Prouvées | Octets | Near |
|---|---:|---:|---|
| `ppp_tcp_call.c` | 5/5 | 200 | — |
| `ppp_emb_misc.c` | 8/8 | 316 | — |
| `ppp_iphdr.c` | 5/6 | 522 | `PP_ntohip` |
| `ppp_main0.c` | 2/2 | 156 | — |
| `ppp_mbuf.c` | 3/7 | 270 | `PP_alloc_mbuf_work`, `PP_trim_mbuf`, `PP_pushdown`, `PP_qdata` |
| `ppp_md5c.c` | 9/9 | 3 268 | — |
| `ppp_misc.c` | 4/4 | 98 | — |
| `ppp_pc.c` | 6/6 | 252 | — |
| `ppp_ppcomdev.c` | 16/16 | 892 | — |
| `ppp_pppcmd.c` | 2/2 | 52 | — |
| `ppp_tcppapi.c` | 15/15 | 724 | — |
| `ppp_timer.c` | 9/9 | 468 | — |
| `mdm_opt.c` | 6/6 | 80 | — |
| `mdm_switch.c` | 10/10 | 436 | `mdm_switch_get_comm_state` |
| **Total** | **100** | **7 734** | 6 |

Une fonction « near » garde sa source mais pas d'`@addr` (`// near ADDR nom : écart`) : elle est
compilée (les autres gardent leurs déplacements) mais n'est pas comparée. Ses écarts sont des
permutations de registres à taille égale.

## 4. Version et options (P9.7)

- 5.1r13 seule a été utilisée (les autres versions n'ont pas été balayées : aucune raison de douter
  de P9.1).
- `-size` : nécessaire (P9.62), mis dans les 14 fichiers par cohérence (aucun n'échoue avec).
- `-macsave=0` : `ppp_mbuf.c` seulement (P9.63, observé ; la fonction concernée reste near).
- `-speed`, `-loop`, `-optimize=0` : essayés sur `ppp_timer.c`, moins bons.

## 5. Formes retenues qui ne sont pas « naturelles »

- `AvetcpInitialize` : cadre de 12 octets avec l'argument en +4 ; écrit
  `struct { long r1; AT_VOID *arg; long r2; } prm;` (forme supposée).
- `PP_timerproc` : `while (ppp_recv() && 0) {…}` (P9.65) ; la condition fausse est sans doute une macro.
- `_PP_srandom` : graine écrite deux fois (P9.61).
- `PP_ComOpen` : `register MDM *port;` affecté après le premier test (P9.67).
- `PP_Com_ioctl` : `default: ret = 0;` après `int ret = 0;` (P9.69).

## 6. Impasses et formes essayées

- **Outil** (`tools/mw_compare.py`, non modifié) : une chaîne terminée par `\n` donne dans le listing
  `.DATA.B H'0A,H'00` (deux octets sur une ligne), que `parse_shc_listing` convertit avec la taille
  d'un octet : `OverflowError: int too big to convert`. Contournement : chaînes déclarées `extern`
  avec `@sym` (adresses vérifiées, mieux que masquées). Correction proposée : découper l'opérande de
  `.DATA.B`/`.DATA.W` sur les virgules.
- `PP_alloc_mbuf_work` : `bp->data = bp->buf`, `pp_mbuf_work[type].data = …`, `bp = pp_mbuf_work +
  type`, `(char *)bp + 0x98` : registres r1/r4 permutés, constante 0x98 chargée plus tôt dans l'image.
- `PP_trim_mbuf` : `&&` en un `if`, `if` imbriqués, retour anticipé, locale `bp`, `int len` : l'image
  garde `exts.w(length)` dans r6 et relit `*bpp` dans r4.
- `PP_pushdown` : `size <= …`, `… >= size`, casts `(int)`, `!(… < size)` : r2/r3 permutés.
- `PP_qdata` : l'image range `data` en pile avant de charger `&ppp_qdata_mbuf` ; non résolu.
- `PP_ntohip` : ordre des déclarations (4 essais), `?:` contre `if/else` : r10/r11 permutés (bp et la
  constante 0).
- `mdm_switch_get_comm_state` : `break`/`return` dans les cas, `if/else`, `(int)`, `default` : r3/r0
  et r2/r3 permutés.
- Non tentés (taille et budget) : `pk_drv`, `ppp`, `pppapi`, `pppchap`, `pppcon`, `pppfsm`,
  `pppipcp`, `ppplcp`, `ppppap`, `slhc`, `tcphdr`, `mdmAPI_`, implémentation B, `mdm_scif_hw_*`
  (222 fonctions). `pppfsm` et `ppppap` sont regardés : structure KA9Q reconnaissable, mais
  `PP_fsm_proc` (904 octets) et les tables de noms d'états rendent l'objet long à finir ; une fonction
  ratée y décale les déplacements de toutes celles qui la précèdent.

## 7. Points à vérifier par l'agent principal

- **Fonctions absentes de `functions.csv`** dans l'aiguillage `mdm*` : 8C205E4C (DropDtr), 8C205E70
  (EnableDtr), 8C205EC2 (RxFreeSize), 8C205EF0 (TxAvailSize), 8C206004 (SetCommState, pool au
  milieu), 8C206146 (PurgeTxBuffer), 8C20616A (PurgeRxBuffer), 8C2061C0 (`ModemMainCall(0)` si le
  port vaut 1). Ecrites dans `mdm_switch.c` sans `@addr` sous des noms `…_ADDR`. Les deux pools de
  l'objet tombent dans leurs plages : leurs relocations ne sont donc **pas** vérifiées (les
  déplacements le sont). Les ajouter à `functions.csv` (et `8C205E22`, `8C205E26`, deux `rts ; nop`
  de l'objet B) rendrait la preuve complète.
- `pppcall_wrap` (8C204418) est `AvepppClose` (R10.1, `aveppp.h`) ; `mdmWrite` (8C205FD6) est
  l'aiguillage et `mdmWrite_8C204B02` l'implémentation A (même inversion que docs/61 §3.4).
- `vsPausePppDaemon`/`vs_*` : rien de neuf. `pp_arp_timer_stopped` reçoit 0 dans
  `PP_stop_arp_timer` : le nom est douteux.
- Les fonctions SHC comptent déjà comme prouvées pour `match_units.py`, `coverage.py` et
  `check_proofs_symbols.py` (docs/185 §7). `symbols/proofs.csv` n'est pas touché.
- `-size` vaut sans doute aussi pour la première moitié (lot 2) : à croiser.

## 8. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1250 as expected: 1250 failed: 0
  errors: 0` ; `recompiled 13375` ; 30 contre-épreuves ; relocations 60 549 / 61 928.
- `python3 tools/check_proofs_symbols.py -v` : 13 340 fonctions prouvées, **0 contradiction**,
  0 exception périmée.

## 9. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 100 prouvées (`random.seed(2026)`, `random.sample`), relues contre
`symbols/functions.csv` (adresse, nom ou suffixe `._nom`) et recomparées (`MATCH`) : **20/20**
conformes (`PP_len_p`, `pp_com_is_set`, `AvepppOpen`, `pppcall_wrap`, `PP_stop_arp_timer`, `PP_main`,
`PP_put16`, `PP_stop_timer`, `PP_TimerTask`, `AvetcpAbort`, `PP_doppp_close`, `AvetcpSend`,
`AvetcpClose`, `mdmOpen_8C205F72`, `mdmFinish`, `mdmClose_8C20618E`, `AvepppTerminate`,
`mdmSetCommState2_8C2060AC`, `PP_start_timer`, `PP_ifconfig`).

## 10. Usage

Environ 1 M jetons (estimation), dominé par la lecture des désassemblages et les essais de formes
(`var.py` du brouillon : quelques variantes par fonction, pas de balayage massif).
