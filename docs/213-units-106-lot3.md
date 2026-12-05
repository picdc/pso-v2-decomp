# 213 : unités 106, lot 3 (phase 109, PPP, modem, réseau, libc)

Le lot reprend 70 `near` compilées par SHC 5.1r13.

| Mesure | Avant | Après |
|---|---:|---:|
| Fonctions recompilées à l'identique (`run_proofs.sh`) | 14 837 | 14 878 |
| `near` du lot | 70 | 29 |

- 41 fonctions sont prouvées. Aucune preuve n'est perdue.
- Aucun `@flags` n'a changé.
- Cinq fichiers n'ont plus de `near` : `mdm_ddal.c`, `mdm_scif_ddal.c`, `ntinf_inf.c`,
  `ppp_mbuf.c` et `sh4scif.c`.

## 1. Fonctions prouvées

« Avant » : octets faux sur la taille compilée. « Essais » : variantes compilées. « - » : pas de compte à part.
« ~ » : compte approché.

| Adresse | Fonction | Fichier | Avant | Essais | Forme |
|---|---|---|---:|---:|---|
| 8C1FBBC6 | `dns_udp_callback` | `dns.c` | 9/114 | ~28 | P9.927 |
| 8C1FBD1A | `dns_encode_label` | `dns.c` | 20/134 | 33 | ordre `s++; *d++ = c; n++;` |
| 8C1FBF54 | `ADNS_GetTicket` | `dns.c` | 11/104 | 23 | P9.929 |
| 8C12F050 | `_log10` | `hitachi_libc_log10.c` | 6/74 | 2 | constante 0.301 ; ses statiques ont la bonne taille (P9.883) |
| 8C12C774 | `_calcint` | `hitachi_libc_xcvt.c` | 30/172 | 16 | P9.936 |
| 8C12E96C | `_in_modfs` | `hitachi_libc_xcvt.c` | 129/152 | 19 | P9.937, aides `ftrunc` et `fclass` |
| 8C12FA88 | `_sub` | `hitachi_libc_xcvt.c` | 125/134 | 17 | P9.934 |
| 8C204BE8 | `mdmSetCommState` | `mdm_api.c` | 9/224 | ~11 | P9.926 |
| 8C204CC8 | `mdmSetCommState2` | `mdm_api.c` | 3/188 | - | libérée par sa voisine (P9.927) |
| 8C204E7E | `mdmPurgeTxBuffer` | `mdm_api.c` | 11/178 | - | P9.926 |
| 8C204F30 | `mdmPurgeRxBuffer` | `mdm_api.c` | 3/120 | - | libérée par sa voisine (P9.927) |
| 8C204FFE | `mdmFinish_8C204FFE` | `mdm_api.c` | 2/50 | - | libérée par sa voisine (P9.927) |
| 8C205BA0 | `GetTxBuffer` | `mdm_ddal.c` | 29/146 | 27 | P9.930 |
| 8C205C32 | `SetRxBuffer` | `mdm_ddal.c` | 5/182 | ~40 | P9.930 |
| 8C20519C | `mdm_scif_open` | `mdm_scif_api.c` | 16/186 | 6 | ordre `ret = 0; a = 0; b = 0;` |
| 8C205D18 | `mdm_scif_get_tx_buffer` | `mdm_scif_ddal.c` | 121/130 | 10 | P9.930, P9.931 |
| 8C205DA2 | `mdm_scif_set_rx_buffer` | `mdm_scif_ddal.c` | 97/126 | 16 | P9.930, P9.931 |
| 8C23E79A | `load_net_info` | `ntinf_inf.c` | 8/98 | 17 | sans `register` |
| 8C23E858 | `ntinf_check_valid_ext` | `ntinf_inf.c` | 2/136 | 14 | `if` imbriqués positifs (P9.927) |
| 8C23EA1C | `_ntInfSetCurrentAccountNumber` | `ntinf_inf.c` | 7/138 | 7 | paramètre relu sur place |
| 8C23F938 | `ntInfSummerTime` | `ntinf_inf.c` | 6/62 | 23 | globale lue deux fois, sans locale |
| 8C23F976 | `ntInfExternalModem` | `ntinf_inf.c` | 6/90 | - | libérée par sa voisine (P9.927) |
| 8C1FABFE | `dhc_poll` | `ppp_dhc.c` | 24/278 | 16 | P9.927 |
| 8C1FAD14 | `dhc_get_state` | `ppp_dhc.c` | 2/56 | 0 | libérée par sa voisine (P9.927) |
| 8C1FAD78 | `dhc_state_discover` | `ppp_dhc.c` | 38/364 | 5 | P9.927 |
| 8C1FAEE4 | `dhc_state_request` | `ppp_dhc.c` | 39/316 | 12 | P9.927, P9.928 |
| 8C1FB020 | `dhc_state_renew` | `ppp_dhc.c` | 78/388 | 47 | P9.929, P9.941 |
| 8C1FB1A6 | `dhc_state_rebind` | `ppp_dhc.c` | 351/410 | 21 | P9.929 |
| 8C1FB34A | `dhc_state_release` | `ppp_dhc.c` | 28/342 | 1 | P9.928 |
| 8C1FB4A0 | `dhc_build_discover` | `ppp_dhc.c` | 278/408 | 13 | P9.925 |
| 8C1FB63C | `dhc_build_request` | `ppp_dhc.c` | 267/450 | 1 | P9.925 |
| 8C1FB802 | `dhc_build_release` | `ppp_dhc.c` | 184/322 | 14 | P9.925 |
| 8C1FC8EE | `PP_qdata` | `ppp_mbuf.c` | 19/44 | 14 | P9.936 |
| 8C1FDFAE | `PP_GetPPPStatus` | `ppp_pk_drv.c` | 79/338 | 9 | P9.932 |
| 8C1FE100 | `PP_ip_route` | `ppp_pk_drv.c` | 47/148 | 10 | P9.928 |
| 8C20032C | `PP_GoScript` | `ppp_pppcon.c` | 52/460 | ~45 | `if (r)` et littéral en registre |
| 8C2004F8 | `WaitNstrRecv` | `ppp_pppcon.c` | 110/160 | ~37 | `int16 st`, `char c[4]` lu par `*c` |
| 8C200598 | `pp_flush_direct_recv` | `ppp_pppcon.c` | 1/58 | - | libérée par sa voisine (P9.927) |
| 8C200600 | `get_word` | `ppp_pppcon.c` | 18/340 | - | libérée par sa voisine (P9.927) |
| 8C202FA8 | `PP_dolcp_open` | `ppp_ppplcp.c` | 25/146 | 12 | P9.931 |
| 8C23C334 | `isr_frxi` | `sh4scif.c` | 9/288 | 5 | P9.927 |

## 2. Fonctions encore proches

| Adresse | Fonction | Fichier | Avant | Après | Essais | Reste |
|---|---|---|---:|---:|---:|---|
| 8C1FBEEC | `ADNS_Initialize` | `dns.c` | 34/100 | 34/100 | 47 | registres |
| 8C12E3AC | `_in_asins` | `hitachi_libc_inf.c` | 167/244 | 167/244 | 6 | classe en r14 au lieu de r4 |
| 8C12E4A0 | `_in_atans` | `hitachi_libc_inf.c` | 320/484 | 320/484 | 0 | à laisser (consigne) |
| 8C12EB10 | `_in_exps` | `hitachi_libc_inf.c` | 2/376 | 2/376 | 0 | à laisser (consigne) |
| 8C12F09A | `FUN_8c12f09a` | `hitachi_libc_log10.c` | 247/370 | 0/382 | 40 | juste, mais avec `errno` `volatile` (section 5) |
| 8C12F218 | `FUN_8c12f218` | `hitachi_libc_log10.c` | 169/292 | 0/288 | 37 | juste, mais avec `errno` `volatile` (section 5) |
| 8C12F3CC | `_mult` | `hitachi_libc_xcvt.c` | 167/208 | 10/204 | 36 | produit en r5 au lieu de r6 |
| 8C12F950 | `_setsbit` | `hitachi_libc_xcvt.c` | 123/128 | 3/132 | 50 | octet écrit par r4 au lieu de r1 |
| 8C12C578 | `_calcfpow` | `hitachi_libc_xcvt3.c` | 320/492 | 249/496 | 50 | 13 octets avec `errno` `volatile` (section 5) |
| 8C12EF20 | `_its` | `hitachi_libc_xcvt3.c` | 197/300 | 197/300 | 34 | `y + off` partagé ; l’image le recalcule |
| 8C12F7C0 | `_rnd` | `hitachi_libc_xcvt3.c` | 20/236 | 8/236 | 42 | r2 et r3 échangés dans la boucle |
| 8C2048D4 | `mdmOpen` | `mdm_api.c` | 220/372 | 2/372 | 49 | registres |
| 8C2056D4 | `mdm_scif_get_comm_state2` | `mdm_scif_api.c` | 9/160 | 9/160 | 47* | registres |
| 8C205774 | `mdm_scif_get_comm_state` | `mdm_scif_api.c` | 9/210 | 9/210 | 47* | registres |
| 8C23E404 | `copyPhoneNumber` | `ntinf_us.c` | 2/266 | 2/266 | 48 | registres |
| 8C1FA75C | `dhc_udp_callback` | `ppp_dhc.c` | 20/454 | 5/454 | 37 | registres |
| 8C1FB948 | `dhc_parse_ack` | `ppp_dhc.c` | 301/492 | 21/496 | **56** | registres ; plafond dépassé |
| 8C1FD7EA | `PP_pkd_lcp_open` | `ppp_pk_drv.c` | 4/100 | 4/100 | 30 | valeur en r5 au lieu de r2 |
| 8C1FDD62 | `DPD_get_rcv_mode` | `ppp_pk_drv.c` | 4/44 | 4/44 | 20 | r1 et r2 échangés |
| 8C1FE684 | `pp_hdlc_encode` | `ppp_ppp.c` | 58/764 | 58/764 | 0 | à laisser (consigne) |
| 8C1FEA7C | `ppp_recv` | `ppp_ppp.c` | 349/580 | 349/580 | 12 | pointeur gardé en r10 ; l’image le relit |
| 8C1FECC0 | `ppp_proc` | `ppp_ppp.c` | 11/1016 | 11/1016 | 13 | ordre de chargement, blocs PAP et IPCP |
| 8C1FF362 | `ppp_is_abort` | `ppp_pppapi.c` | 15/174 | 8/174 | 30 | registres |
| 8C1FF410 | `ppp_open_sub` | `ppp_pppapi.c` | 599/1012 | 599/1012 | 39 | structure du code |
| 8C200CDC | `WaitStringConnect` | `ppp_pppcon.c` | 74/372 | 7/372 | 45 | registres |
| 8C201A6E | `pp_ipcp_check` | `ppp_pppipcp.c` | 5/896 | 5/896 | 7 | r1, r2 et r3 |
| 8C2027B8 | `pp_lcp_check` | `ppp_ppplcp.c` | 274/746 | 16/746 | 40 | r10 et r11 échangés |
| 8C204198 | `PP_ntohtcp` | `ppp_tcphdr.c` | 28/362 | 6/362 | 44 | `add` et `sub` échangés |

`_xtostr` (`hitachi_libc_xtostr.c`) est la 70e. Elle était à laisser, et n'a pas été touchée.

`*` : les 47 essais de `mdm_scif_get_comm_state2` et de `mdm_scif_get_comm_state` sont communs.

## 3. Ce qui a marché

- **Écrire avec des sorties anticipées.** La rotation de r1, r2 et r3 redevient juste pour toute la fonction (P9.927).
- **Corriger une fonction libère ses voisines.** L'état de rotation passe de l'une à l'autre.
- **Retirer ou ajouter un usage.** Une affectation dans la condition ou une copie de paramètre change le registre sauvé.
- **Regarder les constantes.** `_log10` multipliait par log10(2). L'image multiplie par 0.301.
- **Réutiliser les aides du même îlot.** `ftrunc` et `fclass`, déjà écrites dans `hitachi_libc_inf.c`, ont donné `_in_modfs`.

Les formes sont décrites dans [docs/45](45-codegen-patterns.md), P9.925 à P9.944.

## 4. Impasses

- `_its` : toutes les écritures de `y + off` donnent une adresse partagée. L'image la recalcule à chaque appel.
- `ppp_recv` : SHC garde `ppp_recv_mbuf` en registre. `volatile` donne 24 octets de trop.
- `ppp_open_sub` : 39 essais sans gain.
- `_in_asins` : la classe passe en r14 dans toutes les formes.
- `pp_ipcp_check`, `ppp_proc`, `DPD_get_rcv_mode`, `PP_pkd_lcp_open` : deux ou trois registres échangés.

## 5. Écarts aux consignes

- `dhc_parse_ack` a reçu 56 essais. Le plafond était de 50.
- `FUN_8c12f09a` et `FUN_8c12f218` sont identiques à l'image, mais seulement avec `errno` `volatile`. La règle réserve
  `volatile` aux registres matériels et aux variables d'interruption : elles restent `near`. La déclaration `volatile`
  était déjà dans le fichier. D'autres fichiers de la libc prouvent des fonctions avec elle : la décision reste à prendre.
- Pour la même raison, `_calcfpow` garde 249 octets faux. Elle tombe à 13 avec `errno` `volatile`.
- Plusieurs comptes d'essais sont approchés (« ~ »).

## 6. Points à vérifier

- `mdm_api.c` : une étiquette sans saut, signalée par un commentaire (P9.926).
- `_log10` dépend de la taille de ses deux statiques `near`. La modifier casse cette preuve.
- `mdm_ddal.c` et `mdm_scif_ddal.c` : les compteurs globaux sont en `Sint32`.
- P9.111 et P9.346 sont levés, le second pour les `dhc_build_*` seulement. Leurs lignes n'ont pas été modifiées.

## 7. Auto-contrôle

Tirage de 20 fonctions parmi les 41 (graine 2026), recompilées : 20 sur 20 identiques. Relocations
vérifiées : 102 sur 106, les autres sont masquées.

`run_proofs.sh` : 1 381 fichiers, 0 échec. `check_proofs_symbols.py -v` : 0 contradiction.
