# 236 — `near` SHC restantes et restes de données, lot 4 (phase 132)

_Chantier de `specs/131-near-13/`, US4, lot 4. Worktree `wt/p132-4`, branche `phase132-4`. Sous-agent ;
l'agent principal intègre. 2026-12-09. Brouillon durable : `../scratch/p132/lot4/`
(`m.sh` mesure, `v.py` variantes, `queue.sh` files de `permute.py`, `bin/` scripts, `globals-rows.csv`)._

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` SHC passées en `@addr` | **0** sur 29 fonctions (31 étiquettes) |
| `near` en baisse | **1** : `ssl_des3_cbc_cipher` 16 → **14** ; `ssl_read_data` reste à 5 avec une forme plus simple |
| Patterns versés | P9.1560 à P9.1563 (observés) ; 4 lignes d'index |
| `_header` (8C4FC900) | **structure `AskDicHeader`** (`globals.h`) ; ligne `header` `sdk-reloc` `certain` ; 4 lignes d'analyse englobées |
| Noms R10.1 `roc_k56` et `dte_vxd` | **30 lignes** `probable` → `certain` (27 + 3), preuve dans la note |
| Demandes du coordinateur (partie B) | `sygRtcDbgLogAddr`/`Max` corrigés (B.3) ; 9 noms de bibliothèque (B.4) |
| `permute.py` | 20 fonctions, 10 à 20 min ; un gain |
| `check_globals.py` | **OK** (0 erreur) |
| `check_proofs_symbols.py --check` | **0 contradiction** |

## Partie A : `near` SHC

Mesure : `m.sh` (copie du fichier, la `near` devient `@addr`, `tools/mw_compare.py`). Départ égal aux en-têtes.

### A.1 `ssl_read_data` (8C237968) : 5 octets

- Écart relu (`--diff`) : `s->nread` du premier test dans r4 (image r3, une temporaire) ; `s->rbuf` de la branche
  SSL 2 dans r11 (image r10, le registre de `buf`, mort à cet endroit).
- **Forme versée** : les copies `t0` et `u` de la phase 131 sont remplacées par la locale `t` déjà déclarée
  (`t = s->nread; if ((unsigned int)t >= len)` ; `t = len; s->nread = n - t; ssl_read_memmove(s->rbuf, s->rbuf + t,
  s->nread);`). Même écart (5), deux locales de moins (P9.1562). Sens : copies de même valeur, lues aussitôt.
- Nouvel angle, sans effet : prototypes retirés (`waveMail_memcpy`, `ssl3_read_record`, `ssl2_read_record`, tous),
  `ssl_read_memmove` en K&R ou `static`, `ssl_read_data` en K&R : 5 partout. Déplacer la fonction dans le fichier
  ne se mesure pas (objet décalé, voir P9.1560). 57 ordres des déclarations : 5 partout.
- Autres formes (14) : `nread` et `bufsize` `unsigned int` (casse `ssl_write_data`), `buf`/`rec`/`p`/`q` pour
  `s->rbuf` (107), `&s->rbuf[t]` (5), `t + s->rbuf` (18), `total += len` après l'appel (8 : `t` passe en r11 et
  `s->rbuf` en r10, l'inverse de l'image ailleurs), `return total + len` (81), `t = n - len` (8, 95), `break` au lieu
  de `return` (5, 163).
- Lecture : SHC prend pour la temporaire de `s->rbuf` le premier registre sauvé mort (r11 avant r10). Dans l'image,
  r11 n'est pas libre à cet endroit ; aucune écriture trouvée ne l'y garde.
- `permute.py` 15 min depuis la forme versée (graine 13201, 11 837 essais) : 5.

### A.2 `ssl2_send_client_master_key` (8C235944) : 135 octets

- Lecture : l'image garde `p` dans r13 jusqu'au dernier `waveMail_memcpy` ; `i` et `rp` restent en pile (@8, @12)
  dans les deux boucles ; `n2` @0, `n1` @4. Ici la copie `pe` (nécessaire à la taille, phase 124) libère r13 et `i`
  y passe dans la seconde boucle ; d'où l'ordre des cases (`i` @0, `n2` @4, `n1` @8).
- Essais : seconde paire de locales (`j`, `rp2`) ou `j` seul, locales de bloc pour la première boucle : 135 ;
  sans `pe` (avec `j`/`rp2`, `p + secretlen` en argument, ordre des copies d'IV) : 278 à 288 (580 octets) ;
  `ssl_random_generate(rp++, …)` : 153 ; aide `#pragma inline` pour les deux boucles (paramètre `SSL *` ou `char *`,
  avec ou sans `pe`) : 409 à 466 (P9.1561) ; prototypes retirés : 221.
- `permute.py` 15 min (graine 13202, 11 284 essais) : 135.

### A.3 Angle neuf : prototypes, voisines, ordre

- Balayage sur les 24 fichiers à `near` (`bin/noproto_sweep.py`, 72 compilations) : prototypes des externes retirés,
  prototypes de toutes les fonctions du fichier ajoutés en tête, les deux. Ajoutés : aucun octet ne change.
  Retirés : aucun changement sauf promotions d'arguments `char`/`short`/`float` (pire : `ask_codes_to_sjis` 111,
  `ssl_bn_div_word` 135, `ssl2_send_client_master_key` 221, `ssl2_get_server_hello` 5 ; `mdm_scif_api.c` et
  `ppp_pppapi.c` ne compilent plus). P9.1560.
- Ordre des fonctions : fixé par l'image (pool commun, `bsr`) ; un ordre différent décale tout l'objet. `static`
  sur la voisine appelée : sans effet.
- Conclusion : SHC compile chaque fonction seule ; ni les voisines ni les prototypes n'orientent l'allocation.

### A.4 `ssl_des3_cbc_cipher` (8C2330EC) : 16 → 14 octets

- `permute.py` 10 min (graine 13218, 5 270 essais) : 14, par deux copies (les autres changements, `1 != r` et
  l'ordre des déclarations, sont sans effet). Réduit à la main : `int e; unsigned int n;`, `e = ctx->encrypt;
  if (e)` et `n = len;` avant le 2e `des_cbc_encrypt` (argument `n`). Chacune seule : 39 et 20 ; `n` aussi au 2e
  `des_cbc_decrypt` : 22. Versée (copies de même type, lues aussitôt). Reste r2/r3 au 2e appel.
- `permute.py` 10 min depuis la forme à 14 (graine 13229, 8 692 essais) : 14.

### A.5 `mdm_scif_get_comm_state2` et `mdm_scif_get_comm_state` (9 octets)

- Macro `GET_COMM_STATE` développée à la main dans le brouillon (même mesure, 9) pour l'essayer.
- Affectation chaînée `smr = s[0] = SCSMR2;` sans `t` : 156 octets (le masque passe en pile, r14 n'est plus pris).
  Avec `register short mask` : taille juste, 18 (masque et `smr` échangés r6/r7). Autres formes (`register` sur
  `zero`, `smr`, `one`, types de `zero`, `mask`, `t` en `char`, `s[0] = SCSMR2; smr = s[0];`) : 16 à 169. P9.1563.
- Pas de `permute.py` (macro) ; non versé.

### A.6 `permute.py` sur les autres (10 min chacune, graines 13211 à 13228)

| Adresse | Fonction | Graine | Essais | Écart |
|---|---|---:|---:|---:|
| 8C1FA75C | `dhc_udp_callback` | 13211 | 4 242 | 5 |
| 8C1F79E4 | `ask_codes_to_sjis` | 13212 | 5 923 | 6 |
| 8C22FE70 | `ssl_bn_mul_word` | 13213 | 6 362 | 6 |
| 8C232CEE | `des_pc2` | 13214 | 4 920 | 9 |
| 8C236882 | `ssl3_send_change_cipher_spec` | 13215 | 5 581 | 11 |
| 8C231CA0 | `ssl_verify_cert_chain` | 13216 | 5 618 | 13 |
| 8C23024E | `asn1_time_to_seconds` | 13217 | 4 246 | 14 |
| 8C2330EC | `ssl_des3_cbc_cipher` | 13218 | 5 270 | **14** (16) |
| 8C234BAC | `ssl_send_client_hello` | 13219 | 5 261 | 15 par `unsigned short t` : refusé (20 gardé) |
| 8C22F530 | `mp_add_word` | 13220 | 6 615 | 20 |
| 8C1FB948 | `dhc_parse_ack` | 13221 | 4 541 | 21 |
| 8C22F498 | `mp_add` | 13222 | 6 448 | 22 |
| 8C237B76 | `ssl2_write_record` | 13223 | — | 22 |
| 8C22FF40 | `ssl_bn_lshift` | 13224 | — | 24 |
| 8C22F7D8 | `ssl_bn_div_word` | 13225 | — | 31 |
| 8C2356B8 | `ssl2_get_server_hello` | 13226 | — | 4 |
| 8C22F966 | `ssl_word_mul` | 13227 | — | 37 |
| 8C236114 | `ssl3_generate_key_block` | 13228 | — | 36 |

Un seul gain (`ssl_des3_cbc_cipher`). Les en-têtes de ces `near` reçoivent une ligne « Phase 132 ».

### A.7 Tableau par fonction

« Var. » : variantes écrites à la main ; « Bal. » : essais de balayage (prototypes, ordres) ; « Perm. » : minutes
de `permute.py`.

| Adresse | Fonction | Avant | Après | Var. | Bal. | Perm. | Résultat |
|---|---|---:|---:|---:|---:|---:|---|
| 8C237968 | `ssl_read_data` | 5 | 5 | 31 | 60 | 15 | forme à `t` versée (deux locales de moins) |
| 8C235944 | `ssl2_send_client_master_key` | 135 | 135 | 15 | 3 | 15 | impasse : `pe` libère r13 |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 | **14** | 6 | 3 | 20 | copies `e`, `n` versées |
| 8C2056D4 / 8C205774 | `mdm_scif_get_comm_state2` / `mdm_scif_get_comm_state` | 9 | 9 | 36 | 3 | 0 | P9.1563 |
| 8C234BAC | `ssl_send_client_hello` | 20 | 20 | 0 | 3 | 10 | `unsigned short t` refusé |
| 8C239A76 | `wave_strstr_nocase_substring` (deux fichiers) | 7 / 12 | inchangés | 0 | 3 | 0 | lu (`n`/`end` r10/r9, `&r;` gardé) |
| 16 autres de A.6 | — | — | inchangés | 0 | 3 | 10 | — |
| 8C236EFA, 8C237098, 8C1FF362, 8C1FF410, 8C23859C, 8C12FF50, 8C23356A, 8C230052 | `ssl3_mac_md5`, `ssl3_mac_sha`, `ppp_is_abort`, `ppp_open_sub`, `UA_Query`, `_xtostr`, `ssl_md5_transform`, `ssl_bn_rshift` | — | inchangés | 0 | 3 | 0 | balayage de prototypes seul (impasses relues des phases 109 à 131) |

## Partie B : données (`globals.csv`)

### B.1 `_header` (8C4FC900) : structure `AskDicHeader`

- Symbole `_header` B+0 du module `dic_page` de NETSDK104 ASK.LIB ; base B = 8C4FC900 par 21 relocations des
  fonctions identiques à l'octet (phase 131) ; symbole suivant `_mainupper` en B+0x400 : 0x400 octets.
- Références : mots de pool B+0 (`read_head`, `chk_entry2`), B+0x30 (pool partagé lu par `flush_head`), B+0x4E
  (`api_khlong`, module `api68k` ; valeur initiale de `entry2code`). Relocations internes du module : +0 (2), +0x30
  (1) ; externe : +0x4E. Toutes tombent dans un champ.
- Usages (preuves `@addr` de `tests/mwshc/shc/ask_dicfile.c`) : `read_head` lit 0x400 octets du fichier, compare le
  début à la chaîne 8C2961A8, lit les mots 16 bits +0x2E (→ `mainupper`), +0x30 (→ `temp_page`), +0x34 (→
  `suji_mode`) ; `flush_head` réécrit 6 octets dès +0x30 (`temp_page`, `gaku_mode`, `suji_mode`).
- Appliqué : `typedef struct AskDicHeader` dans `symbols/types/globals.h` (taille 0x400 : `magic[0x2E]`,
  `main_upper[2]`, `page[2]`, `gaku[2]`, `lo`, `hi`, `_pad_0036[0x18]`, `buffer[256]`, `_pad_014E[0x2B2]`) ; ligne
  `8C4FC900 header AskDicHeader sdk-reloc certain` ; les 4 lignes d'analyse `ask_dic_header_page`, `_lo`, `_hi`,
  `_buffer` retirées (leurs noms sont ceux des champs, cités dans la note et le commentaire du type). Note de
  `entry2code` : « vaut header+0x4E (champ buffer) ». `buffer[256]` garde l'étendue de l'ancienne ligne
  (`probable` dans le commentaire du champ).
- Les `@sym` des preuves (`ask_dic_header` 8C4FC900 et `ask_dic_header_page` 8C4FC930 dans `ask_dicfile.c`,
  `ask_dic_header_buffer` 8C4FC94E dans `ask_cmd.c`) sont des noms locaux de relocation, non contrôlés contre
  `globals.csv` (`check_proofs_symbols.py` : 0 contradiction) : laissés.

### B.2 `roc_k56` et `dte_vxd` : `probable` → `certain`

- `bin/rocbsg.py` de la phase 131 relancé avec Katana R10.1 `Hitachi/modem.lib` (lien `MODEM.LIB` : le script ne lit
  que `*.LIB`) : `roc_k56` BSG **211 relocations de 51 fonctions identiques, une base 8C5D6338** ; `dte_vxd` BSG
  **19 relocations de 12 fonctions, une base 8C5D3FF0** (`_dteGetStatus` reloge +0xA3C et +0xA40).
- Les 37 symboles BSG des deux modules ont tous une ligne au bon nom (contrôle par script). 30 lignes `sdk-reloc`
  `probable` passent à `certain` (27 de `roc_k56`, `Buffer_memory`, `pCallbackTx`, `pCallbackRx`) ; la note reçoit
  la preuve (base, nombre de relocations, décalage du symbole). `dp_state_flags` (8C5D633F, `analysis`, dans
  l'étendue de `rcflags`) n'est pas touchée.

### B.3 `sygRtcDbgLogAddr` (demande du coordinateur)

- `bin/litmap.py` (instructions `mov.l @(disp,PC)` du membre R10.1 `sg_syRtc` de `Hitachi/shinobi.lib`, mot lu par la
  même instruction dans l'image) : `_sygRtcCount`, `_sygRtcStat`, `_sygRtcChain` donnent la base **8C5782A8**
  (11 relocations de `syRtcFinish`, `syRtcGetDate`, `syRtcSetDate`, `syRtcSetServerMode`, `syRtcGetStat`,
  `syRtcDbgSetLogAddr`, `syRtcDbgWriteLog`) ; `_sygRtcDbgLogAddr` (BSG+0x10) et `_sygRtcDbgLogMax` (BSG+0x14) donnent
  **8C5782A4** (4 relocations de `syRtcDbgSetLogAddr` et `syRtcDbgWriteLog`, code identique aux déplacements des
  `mov.l` près).
- Conclusion : le BSG lié est d'une autre version : un mot de moins avant `_sygRtcDbgLogAddr` (pas de
  `_sygRtcChangeStatFlag` à cet endroit). Ce n'est pas un décalage de toutes les lignes : les trois premières sont
  justes. Aucun mot de pool ne vise un autre mot du BSG (relevé `poolrefs.py` de 8C5782A8 à 8C5782BC).
- Corrigé : 8C5782B4 `sygRtcChangeStatFlag` → **`sygRtcDbgLogAddr`** ; 8C5782B8 `sygRtcDbgLogAddr` →
  **`sygRtcDbgLogMax`** (`sdk-reloc`, `certain`, ancien nom en note).

### B.4 Noms de bibliothèque pour `sdk_equiv` (demande du coordinateur)

Liste du lot 3 (`scratch/p132/lot3/version-review.csv`, refus `lit`). Même méthode (`bin/litmap.py`) : le mot lu
dans l'image par chaque `mov.l` du membre donne l'adresse du symbole relogé ; une base par section.

| Adresse | Ancien nom (`analysis`) | Nouveau nom | Preuve |
|---|---|---|---|
| 8C5386D8 | `mwply_sfd_err_count` | `mwg_sfd_errcnt` | `mwsfdsub` BSG+0x15B54 (R10.1 `sofdec.lib`), base 8C522B84 : 24 relocations de `mwPlySfdErrFunc`, `mwPlySfdCreateSj`, `mwPlySfdCreate` (avant son écart de version) |
| 8C538698 | `mwply_sfd_err_codes` | `mwg_sfd_errcode` | idem, BSG+0x15B14 (étendue 0x40 : `s32[16]` juste) |
| 8C538694 | `mwply_sfd_sj_buffer` | `mwg_sfd_sjadr` | idem, BSG+0x15B10 |
| 8C40B6F8 | `mwply_sfd_fx_init_count` | `mwg_sfd_init_cnt` | `mwsfdifx` DSG+0, 2 relocations (`mwPlyResetSfdFx`, `mwPlyInitSfdFx`) |
| 8C5BA3E8 | `pd_recv_buffer` | `pf_ifnum` | `pd_ftp` B+0x10 (mêmes décalages R10.1 et NETSDK104), base 8C5BA3D8 : 5 relocations de `pd_ftp_close`, `pd_ftp_getaddr`, `pd_receiver_2nd` |
| 8C5BA3EC | `pd_address_len` | `pf_mac_len` | idem, B+0x14 |
| 8C5BA3F0 | `pd_ftp_handle1` | `pf_hndl_arp` | idem, B+0x18 |
| 8C5BA3F4 | `pd_ftp_handle2` | `pf_hndl_ip` | idem, B+0x1C |
| 8C5CF970 | `tcp_packet_queue` | `tcp_que_tbl` | externe `_tcp_que_tbl` (B+0 de `tcp_que`), 2 relocations de `pd_receiver_1st` (NETSDK104) |

- Non renommés : `_pd_disp` (8C5BA3F8, `pd_driver_funcs`) : les champs visés diffèrent de 4 entre R10.1 et l'image
  (`_pd_disp+8` lu en 8C5BA404) : autre disposition de la table, preuve par nom impossible ; NETSDK104 n'a pas
  `_pd_disp` dans `pd_ftp`. Les mots +4 à +0x28 après `_mwg_sfd_errcnt` (`mwply_sfd_work_sizes`) n'ont pas de
  symbole (statique) : ligne gardée.
- Ces 9 noms couvrent les 8 fonctions du lot 3 sauf les littéraux vers `_pd_disp` (`pd_ftp_send`, `pd_ftp_close`,
  `pd_ftp_getaddr` gardent un littéral `_pd_disp+N`) et les appels/externes de code (`_SJRBF_Create`,
  `_tcp_que_available`, `_PKTDRV_Recv` : fonctions, hors de `globals.csv`). À remesurer par le lot 3.

### B.5 Contrôles

- `python3 tools/check_globals.py` : **OK (0 erreurs)** ; `header` (AskDicHeader) contrôlé dans les 23 dumps.
- `python3 tools/check_proofs_symbols.py --check` : **0 contradiction**.
- Lignes rendues à part : `scratch/p132/lot4/globals-rows.csv` (colonne `action` en tête : `add`, `remove (champ de
  header)`, `note`, `certain`, `rename (ancien …)`) ; scripts `bin/apply_rows.py`, `bin/apply_rows2.py` (rejouables
  sur un `globals.csv` d'origine), `bin/litmap.py`.

## Impasses (lectures nouvelles)

- `ssl_read_data` : la temporaire de fin va au premier registre sauvé mort (r11) ; l'image a r10. Seule une valeur
  vivante dans r11 l'en empêcherait (variante `total += len` après l'appel : `t` en r11, `s->rbuf` en r10, mais 8).
- `ssl2_send_client_master_key` : `pe` est nécessaire à la taille et c'est lui qui libère r13 ; impasse de
  l'allocation (P9.346).
- `ssl_send_client_hello` : `permute.py` (graine 13219) : 15 par `unsigned short t` : famille refusée (type court
  sans raison, phases 123 à 131). Non versée.
- Prototypes, voisines, `static`, K&R, ordre des déclarations : aucun effet en SHC (P9.1560, P9.1562).

## Points à trancher

1. **`ssl_read_data`** : forme à `t` réutilisée (même écart que `t0`/`u`, deux locales de moins). Versée ; à relire.
2. **`ssl_des3_cbc_cipher`** : deux copies `e = ctx->encrypt` et `n = len` (16 → 14). Versées.
3. **`AskDicHeader`** : 4 noms d'analyse deviennent des champs. L'export (`globals.h`, `build/src`, `build/decomp`)
   change aux passes (`ask_dic_header_page[1]` → `header.page[1]`).
4. **`sygRtcChangeStatFlag`** disparaît : aucune adresse prouvée pour lui dans l'image.
5. **Renommages B.4** : 9 noms `analysis` → `sdk-reloc` ; le lot 3 doit remesurer `sdk_equiv`.

## Dépassements

- Variantes écrites à la main : au plus ~40 par fonction (`mdm_scif_get_comm_state2` : 36 ; `ssl_read_data` : 31 ;
  `ssl2_send_client_master_key` : 15). Balayages : 72 compilations (prototypes, 24 fichiers), 57 ordres
  (`ssl_read_data`). Aucun dépassement.
- `permute.py` : 15 min au plus par fonction (`ssl_read_data`, `ssl2_send_client_master_key`), 20 min pour
  `ssl_des3_cbc_cipher` (deux passes). Aucun dépassement.

## Auto-contrôle

- `tools/run_proofs.sh` sur les 17 fichiers SHC touchés : 0 échec, **155 fonctions identiques**, comme les mêmes
  fichiers à `HEAD` (155). Aucune `@addr` perdue.
- `near` remesurées après modification : `ssl_read_data` 5, `ssl_des3_cbc_cipher` 14, `des_pc2` 9,
  `ssl2_send_client_master_key` 135, `ssl2_get_server_hello` 4, `mdm_scif_get_comm_state2` 9 ; en-têtes à jour.
- Sens relu : `t` (`ssl_read_data`), `e` et `n` (`ssl_des3_cbc_cipher`) : copies de même valeur et de même type,
  lues aussitôt, aucune lue avant d'être écrite.
- `check_globals.py` : OK ; `check_proofs_symbols.py --check` : 0 contradiction.
- Tirage de 20 lignes de `globals-rows.csv` (graine 2026, `bin/selfcheck.py` : ligne relue dans `globals.csv`,
  nom égal au symbole R10.1 à base + décalage pour `certain`, nom attendu de `litmap.py` pour les renommages,
  structure présente pour `header`) : **20/20**.

## Fichiers modifiés

- `tests/mwshc/shc/dricas_ssl_io.c` (forme `t`), `tests/mwshc/shc/dricas_des.c` (copies `e`, `n`),
  `tests/mwshc/shc/dricas_ssl2.c` et `tests/mwshc/shc/mdm_scif_api.c` (lignes « Phase 132 » seulement),
  et 13 autres fichiers SHC (`ask_code.c`, `dricas_bn_add.c`, `dricas_bn_div.c`, `dricas_bn_dword.c`,
  `dricas_bn_mul.c`, `dricas_bn_shift.c`, `dricas_ssl2_rec.c`, `dricas_ssl3_cipher.c`, `dricas_ssl3_client.c`,
  `dricas_ssl3_kdf.c`, `dricas_x509.c`, `dricas_x509_verify.c`, `ppp_dhc.c` : une ligne « Phase 132 » chacun).
- `symbols/globals.csv`, `symbols/types/globals.h` (`AskDicHeader`).
- `docs/45-codegen-patterns.md` : P9.1560 à P9.1563 et 4 lignes d'index.
- Ce document. Aucun début de fonction nouveau ; pas de ligne pour `proofs.csv` (aucune `near` levée).
