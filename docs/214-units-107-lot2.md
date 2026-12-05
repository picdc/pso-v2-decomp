# 214 : unités 107, lot 2 (phase 110, ASK, PPP, modem, réseau, libc)

Le lot reprend 58 `near` SHC 5.1r13 : ASK, PPP, modem, DHCP, DNS et la libc Hitachi.

| Mesure | Valeur |
|---|---:|
| `near` du brief | 58 |
| Prouvées (`@addr`) | 5 |
| Améliorées, encore `near` | 5 |
| Retentées sans gain | 21 |
| Preuves perdues | 0 |
| Patterns versés | P9.965 à P9.975 |

## 1. Fonctions prouvées

Écart : octets faux sur la taille compilée. « Essais » : compilations passées par l'outil du lot (`t.py`), mesures
comprises.

| Adresse | Fonction | Fichier | Avant | Après | Essais | Forme |
|---|---|---|---:|---:|---:|---|
| 8C1F99D0 | `ask_seg_find_words` | `ask_phrases.c` | 6/768 | 0 | 9 | P9.965 ; cas 2 sans `else` avant `return 0;` |
| 8C1F775C | `ask_is_jis_code` | `ask_code.c` | 3/40 | 0 | 24 | P9.966 |
| 8C204198 | `PP_ntohtcp` | `ppp_tcphdr.c` | 6/362 | 0 | 18 | P9.967 |
| 8C2027B8 | `pp_lcp_check` | `ppp_ppplcp.c` | 16 | 0 | 12 | P9.968 |
| 8C12F3CC | `_mult` | `hitachi_libc_xcvt.c` | 10/204 | 0 | 3 | P9.971 |

## 2. Fonctions améliorées, encore `near`

| Fonction | Fichier | Avant | Après | Essais | Forme | Ce qui manque |
|---|---|---:|---:|---:|---|---|
| `ask_can_end_phrase` | `ask_conn.c` | 320, 346 contre 352 | 8, taille juste | 34 | P9.972, P9.973, P9.974 | copie `p` en r4, image r14 |
| `ask_make_word_nodes` | `ask_phrases.c` | 8 | 4 | 49 | P9.975 | len et ref échangés (r10/r9) |
| `ask_extend_phrases` | `ask_phrases.c` | 38 | 32 | 19 | P9.970 | `mov #3 ; add ; mov.b` de l'image |
| `pp_ipcp_check` | `ppp_pppipcp.c` | 5 | 2 | 33 | P9.969 | r3 au lieu de r2 |
| `_rnd` | `hitachi_libc_xcvt3.c` | 8 | 6 | 19 | P9.965 | stockage dans le créneau du `bf.s` |

`ask_can_end_phrase` a maintenant la bonne taille : ses voisines ne sont plus décalées (P9.883). Aucune n'est
devenue exacte pour autant (c'est la dernière fonction de `ask_conn.c`).

## 3. Retentées sans gain

| Fonction | Fichier | Écart | Essais | Formes |
|---|---|---:|---:|---|
| `mdmOpen` | `mdm_api.c` | 2 | 15/15 | locale `ret = 1`, `else` vides, ordre des tests |
| `_setsbit` | `hitachi_libc_xcvt.c` | 3 | 13/15 | `t = *s ; t \|= mask ; *s = t` |
| `ask_seg_find_phrases` | `ask_phrases.c` | 6 | 18 | ordre des zéros et des copies de paramètres |
| `ask_codes_to_sjis` | `ask_code.c` | 6 | 5/15 | place de `i`, `else` vide |
| `ask_sjis_to_jis` | `ask_code.c` | 19 | 15/15 | sans `lo` ni `h2` : 20 ; ancienne forme remise |
| `caseD_f`, `caseD_14`, `caseD_19` | `ask_cmd.c` | 6, 7, 4 | 4/15, 10, 5 | `else` vides, `switch`, locale pour `b` |
| `PP_ntohip` | `ppp_iphdr.c` | 7 | 5 | `register`, zéro en locale |
| `DPD_get_rcv_mode` | `ppp_pk_drv.c` | 4 | 16 | locale `m` et `else` : 2 octets, forme artificielle non versée |
| `PP_pkd_lcp_open` | `ppp_pk_drv.c` | 4 | 5 | `else` vide, `else if` après `return` |
| `ppp_is_abort` | `ppp_pppapi.c` | 8 | 6 | `else` vides, `switch` |
| `ppp_proc` | `ppp_ppp.c` | 11 | 18 | `InLCP += 1`, test PAP positif |
| `dhc_udp_callback` | `ppp_dhc.c` | 5 | 12 | cas 2 et 4 en `if`/`else`, `!= 0`, conditions séparées |
| `dhc_parse_ack` | `ppp_dhc.c` | 21 | 8/15 | masque en `if`/`else` (500 octets), `(long)m >= 0` |
| `WaitStringConnect` | `ppp_pppcon.c` | 7 | 10/15 | `for (p = buf + sp_skip(buf);;)` |
| `_calcfpow` | `hitachi_libc_xcvt3.c` | 13 | 3/15 | `register` sur k, sh, ex, p |
| `ask_sysdic_lookup_exact` | `ask_sysdic.c` | 10 | 5 | `register` sur idx, n, r, blk |
| `ask_entry_remove_word` | `ask_sysdic.c` | 36 | 5 | `sz` lu par `e`, `*p`, `register` |
| `copyPhoneNumber` | `ntinf_us.c` | 2 | 5/15 | test de `close` inversé, `start = ++close` |
| `ask_can_connect` | `ask_conn.c` | 70 | 3 | prototype de bloc : 188 octets |

Pas retentées : `ask_dic_*` (sauf les deux ci-dessus), `ask_analyze`, `ask_seg_first_candidate`, `ask_phrase_candidates`,
`comkan_*`, `ask_reading_*`, `ask_dic_parse_words`, `ask_symbol_to_jis`, `ask_number_format`, `ask_romaji_parse`,
`ask_connection_score`, `_in_asins`, `_in_atans`, `_in_exps`, `_its`, `_xtostr`, `pp_hdlc_encode`, `ppp_recv`,
`ppp_open_sub`, `mdm_scif_get_comm_state(2)`, `ADNS_Initialize`.

## 4. Impasses

- **Rotation r2/r3 dans un créneau** (`_rnd`, `dhc_udp_callback`) : les bascules `else` vide changent le registre mais
  pas la place du stockage ou du chargement.
- **Ordre du prologue** (`ask_seg_find_phrases`, `mdmOpen`) : l'image charge un zéro ou une constante avant la copie
  d'un paramètre. Ni l'ordre des déclarations ni les initialiseurs ne le reproduisent.
- **Lecture `mov #3 ; add ; mov.b`** (`ask_extend_phrases`) : forme unique dans l'image, non reproduite.
- **Masques de `dhc_parse_ack`** : r2 et r3 échangés dans la chaîne de tests ; un `if`/`else` déplace tout (500 octets).
- **`ask_can_connect`** : le prototype de bloc de P9.972 ne l'aide pas (188 octets contre 180).

## 5. Points à vérifier

- `ask_can_end_phrase` : prototype ANSI `unsigned char ask_conj_index(unsigned char);` déclaré dans la fonction, alors
  que la définition est K&R. SHC l'accepte ; c'est un levier de génération, pas un fait sur la source.
- `PP_ntohtcp` : l'étiquette `opt:` n'est jamais visée. Elle est conservée (sans elle : 366 octets) ; un commentaire le
  signale. Le `;` vide qui suivait le `switch` est retiré (preuve inchangée).
- `pp_lcp_check` : `option_result = CONFIG_REJ;` est écrit deux fois (cas groupés, puis `default:` sans `break`).
- `ask_is_jis_code` : `register` et la locale `min = 0x21` n'existent que pour les registres.
- `ask_sjis_to_jis` : la forme réécrite (sans `lo` ni `h2`, 20 octets) n'est pas gardée ; la forme de la phase 109
  (19 octets) est remise telle quelle.
- `symbols/proofs.csv` n'est pas mis à jour.

## 6. Écarts aux consignes

- **Comptes** : les mesures de l'auto-contrôle passent par l'outil et ajoutent un essai à chaque fonction mesurée.
  Les commentaires `near` donnent le compte d'avant cette mesure. `mdmOpen` atteint ainsi 15 sur 15.
- **Modifications par script** : les commentaires `near` ont été remplacés par un petit script, une fonction à la fois,
  avec un texte écrit à la main pour chacune.
- **Écriture automatique** : l'outil réécrit la fonction quand une variante correspond. Il l'a fait pour `PP_ntohtcp`
  (retrait du `;` vide) pendant un essai de nettoyage ; la preuve reste exacte.

## 7. Auto-contrôle

Tirage de 20 fonctions parmi les 31 touchées (graine 2026) : `DPD_get_rcv_mode`, `PP_ntohip`, `PP_pkd_lcp_open`,
`ask_can_connect`, `ask_can_end_phrase`, `ask_codes_to_sjis`, `ask_entry_remove_word`, `ask_is_jis_code`,
`ask_seg_find_phrases`, `ask_seg_find_words`, `ask_sjis_to_jis`, `caseD_14`, `caseD_19`, `caseD_f`, `dhc_parse_ack`,
`mdmOpen`, `pp_ipcp_check`, `pp_lcp_check`, `ppp_is_abort`, `ppp_proc`.

- Les trois `@addr` tirées (`ask_is_jis_code`, `ask_seg_find_words`, `pp_lcp_check`) passent `run_proofs.sh`.
- Les 17 `near` recompilées donnent l'écart écrit dans leur commentaire et dans les tableaux ci-dessus.
  `ask_sjis_to_jis` (plafond atteint) est mesurée par sa voisine : 19 octets.

`run_proofs.sh` : 1 380 fichiers, 0 échec. `check_proofs_symbols.py -v` : 0 contradiction.
