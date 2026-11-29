# Phase 84, lot 1 : access_ppp_tcp, objets restants de la seconde moitié

Spec : `specs/083-mix-1/` (US2). Worktree `phase84-1`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single -size` (docs/45 P9.1, P9.41, P9.62). Aucun objet ne multiplie : pas de `-macsave=0`.

## 0. Résumé

- **38 fonctions prouvées à l'octet**, 2 802 octets (pools compris), en **5 fichiers**
  `tests/mwshc/shc/` (`@unit-partial access_ppp_tcp`). 8 fonctions restent `// near` (même taille,
  registres permutés ou pool réordonné), toutes notées avec leur écart.
- **Objets complets** : `mdm_scif_hw_init` + `mdm_scif_hw_restore` (2/2, 14 relocations sur 14).
- **Objets presque complets** : `pppfsm` 19/21, `ppppap` 13/15, `mdmDDAL_` 3/5, `tcphdr` 1/2.
- **Découverte** (P9.112) : dix membres de `ppp.elf.lib` / `mdmapi.elf.lib` R10.1 ont exactement
  le texte de l'image. Leurs symboles et relocations donnent bornes, noms externes et sections.
- **docs/45** : P9.100 à P9.112 et 13 lignes d'index (après la ligne P9.88).
- Non tentés (taille) : `pk_drv`, `ppp`, `pppapi`, `pppchap`, `pppcon`, `pppipcp`, `ppplcp`,
  `slhc`, `mdmAPI_`, le reste de l'implémentation B (`mdm_scif_*` hors DDAL).

## 1. Membres R10.1 et image

Comparaison au brouillon (`cmplib.py` : `.text` du membre ELF contre l'image, relocations masquées) :

| Membre | Image | Taille | Octets différents |
|---|---|---:|---:|
| `tcphdr.obj` | 8C204014 | 0x2EE | 0 |
| `slhc.obj` | 8C203724 | 0x8F0 | 0 |
| `ppppap.obj` | 8C203174 | 0x5B0 | 0 |
| `ppplcp.obj` | 8C2024F4 | 0xC80 | 0 |
| `pppipcp.obj` | 8C20188C | 0xC68 | 0 |
| `pppfsm.obj` | 8C200F58 | 0x934 | 0 |
| `pppcon.obj` | 8C20032C | 0xC2C | 0 |
| `pppchap.obj` | 8C1FFA98 | 0x860 | 0 |
| `ppp.obj` | 8C1FE510 | 0xCF8 | 0 |
| `mdmDDAL_.obj` | 8C205BA0 | 0x178 | 0 |
| `pppapi.obj` | 8C1FF208 | 0x8A4 | 1 513 |
| `pk_drv.obj` | 8C1FD78C | 0xAD8 | 1 833 |
| `mdmAPI_.obj` | 8C2047FC | 0x84C | 1 130 |

Adresses des sections (valeur du pool − décalage de la relocation) : `ppppap` .bss 8C513FE0,
.rodata 8C2EC6F8 ; `pppfsm` .rodata 8C2EC570 ; `ppplcp` .bss 8C513F60, .data 8C337FE0, .rodata
8C2EC6B8 ; `pppchap` .bss 8C513860, .rodata 8C2EC3E8. Les globales `.bss` de `mdmDDAL_` ont été
rangées par l'éditeur de liens dans un autre ordre que le membre (registres en 8C515360, tampons en
8C515370).

L'implémentation B du modem contient `mdmDDAL_` (8C205BA0-8C205D17). L'objet SCIF qui suit
l'aiguillage commence en 8C206228 (`mdm_scif_hw_init`, `mdm_scif_hw_restore`, pool 8C206350) et
continue hors de l'unité (`scif_set_baud_rate` 8C2063AC et les quatre gestionnaires, unité `scif`).

## 2. Fichiers créés

| Fichier | Objet | Prouvées | Octets | Relocations | near |
|---|---|---:|---:|---:|---|
| `ppp_tcphdr.c` | `tcphdr` 8C204014-8C204303 | 1/2 | 388 | 5/5 | `PP_ntohtcp` |
| `ppp_ppppap.c` | `ppppap` 8C203174-8C203723 | 13/15 | 798 | 11/14 | `pp_pap_recv_request`, `pp_pap_recv_reply` |
| `ppp_pppfsm.c` | `pppfsm` 8C200F58-8C20188B | 19/21 | 1 180 | 12/31 | `PP_fsm_send`, `PP_fsm_proc` |
| `mdm_scif_hw.c` | SCIF 8C206228-8C20634F | 2/2 | 388 | 14/14 | — |
| `mdm_ddal.c` | `mdmDDAL_` 8C205BA0-8C205D17 | 3/5 | 48 | 4/4 | `GetTxBuffer`, `SetRxBuffer` |
| **Total** | | **38** | **2 802** | | 8 |

Les relocations non vérifiées sont des chaînes littérales (section C, masquées). Noms : ceux de
`symbols/functions.csv` (préfixe `r10.libppp.a._` retiré par le comparateur). `symbols/proofs.csv`
n'est pas touché.

Noms locaux aux preuves (`@sym`, absents de `globals.csv`) : `pp_pap_data` (8C513FE8, pap_s),
`pp_pap_user_buf` (8C513FF4), `pp_pap_pass_buf` (8C514015), `pppfsm_dbg_fmt` (8C2EC650, chaîne
« DEBUG: ppp/lcp: recv %s on %s\n », déclarée extern à cause du `\n`, docs/186 §6),
`mdm_tx_buffer_rest` (8C51539C), `mdm_rx_buffer_rest` (8C5153A4).

## 3. Faits de source

- **pppfsm** : `pppfsm.c` de KA9Q NOS (états 0..6 CLOSED..TERM_Sent, codes 1..12). ACCESS a retiré
  les `free_p`, ajouté un mbuf local de 0x118 octets si `fsm_send` reçoit NULL (P9.106), un compteur
  u16 par protocole en +0xE4 de `ppp_s` (indice `pdc->fsmi`), `ppp_output(0, 0, proto, bp)`, un
  code d'abandon en +8 de `fsm_s` (1 au délai dépassé) et une trace `dbPrint(4, …)` à chaque paquet.
- **fsm_s** (52 octets) : état +0, lastid +1, drapeaux +2 (0x80 actif, 0x40 passif, 0x10/0x20 PAP
  local/distant), essais +3..+7, abandon +8 (int16), ppp_p +12, minuteur +16 (28 octets), pdc +44,
  pdv +48. `ppp_s` : phase +0, id +1, drapeaux +2, `fsm[]` en +4 (Lcp 0, Pap 1), nom du pair +0xD8.
- **fsm_constant_s** (0x3C octets) : nom, protocole, recv, fsmi, try_req, try_nak, try_terminate,
  timeout, puis free, reset, starting, opening, closing, stopping, makereq, request, ack, nak,
  reject. PAP : « Pap », 0xC023, 20 essais, 5 refus, 3000 ms (.rodata+0 de `ppppap`).
- **ppppap** : `ppppap.c` de KA9Q (Katie Stevens), tampons statiques au lieu de `mallocw`,
  `pp_pap_check_user` rend toujours 0, `PP_pap_monitor` attend l'état OPENED (rend -1 si refus, -2
  si abandon).
- **tcphdr** : `tcphdr.c` de KA9Q ; en-tête composé dans une locale puis copié par memcpy ; les
  options brutes sont copiées en +22 de l'en-tête (et non +20) ; `PP_ntohtcp` range les drapeaux
  masqués (32, 16…).
- **mdmDDAL_** : tampons circulaires d'émission et de réception, deux mots de résultat statiques
  séparés (P9.108), registre d'état de 4 octets non aligné (P9.109).

## 4. Impasses et formes essayées

- **`PP_ntohtcp`** (near) : l'image a une boucle non tournée **et** la constante 1 sortie de la
  boucle. Étiquette `opt:` : boucle non tournée mais constante dans la boucle ; sans étiquette :
  boucle tournée. Essais : `for`, `while`, `i` int/int16, `return` ou `break`, `one = 1`, `-loop`,
  `-speed`, sans `-size` (P9.102).
- **`pp_pap_recv_request`** (near, même taille) : registres sauvés permutés (image : nom r13, cp r12,
  0 r11, mot de passe r10, i r9). Essais : ordre des déclarations, blocs locaux, 31 combinaisons de
  `register` (P9.105), types de `i`, `result`, des longueurs.
- **`pp_pap_recv_reply`** (near) : r3 au lieu de r2 pour `PP_pullup` (P9.100). Essais : comparaison
  des id inversée, pointeur `bpp` local.
- **`PP_fsm_send`**, **`PP_fsm_proc`** (near, même taille) : r2/r3 (P9.100). Essais : options
  `-macsave=0 -loop -noinline -nospeed -goptimize -case=ifthen -rtnext -debug`, `lcp_p` de bloc ou
  de fonction, écritures du mbuf local.
- **`GetTxBuffer`** (near) : registre sauvé r13 et adresses dans r6/r7 dans l'image, r14 ici ; pool
  commun réordonné, donc **`SetRxBuffer`** (code identique) ne correspond plus (P9.111). Essais :
  ordre des affectations, condition retournée, `register`, versions 5.0r26 à 5.1r13, ordre des
  `extern`.
- `ppplcp`, `pppipcp`, `pppchap` regardés : formes connues (`pullchar` P9.103, macro PULLCHAR de
  `ppppap`, `_slow_strcpy` P9.3), mais `pp_lcp_check` (690 octets), `pp_ipcp_check` (848) et les
  deux fonctions de réception de CHAP (524 et 514 octets, cadres de 0x1D4) sont longues : non
  versés. Un objet doit être écrit en entier (bsr et pools partagés).

## 5. Points à vérifier par l'agent principal

- Signatures : `PP_fsm_send` et les fonctions appelées en test rendent `int16` (P9.107) ;
  `ppp_output` aussi. `pp_pap_recv_request`/`reply` rendent `int16`.
- `globals.csv` : `scif_brr_shadow` (8C51544C) sert de puits de lecture de SCFCR2/SCSCR2 dans
  `mdm_scif_hw_init`, pas seulement de copie de SCBRR2. `mdm_tx_buffer_desc`/`mdm_rx_buffer_desc`
  sont deux mots séparés {copiés, reste} (u32 et non u32[2] d'une structure). `str_q_q_q`
  (8C2EC604) est bien partagée par les deux fonctions de noms.
- `PP_pap_local` ne rend rien (r0 non écrit) ; `PP_pap_remote` rend 0.
- Les gestionnaires `scif_*_handler` et `scif_set_baud_rate` appartiennent au même objet SHC que
  `mdm_scif_hw_*` (pool 8C206350 commun) : l'unité `scif` est la suite de cet objet.
- P9.112 ouvre une voie pour `slhc`, `ppplcp`, `pppipcp`, `pppcon`, `pppchap`, `ppp` : désassembler
  le membre (bornes, relocations nommées) avant d'écrire le C.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : voir §8.
- `python3 tools/check_proofs_symbols.py -v` : voir §8.

## 7. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 38 prouvées (`random.seed(2026)`, `random.sample`), relues contre
`symbols/functions.csv` (adresse, nom ou suffixe `._nom`) et recomparées (`MATCH`) : **20/20**
conformes (`PP_pap_proc`, `PP_fsm_sendreq`, `PP_fsm_free`, `SetModemStatusRegister`, `pp_pap_done`,
`PP_htoncnf`, `pp_fsm_state_name`, `pp_fsm_code_name`, `PP_fsm_no_check`, `PP_fsm_no_action`,
`PP_fsm_init`, `PP_fsm_reset`, `pp_fsm_opened`, `PP_fsm_close`, `PP_ntohcnf`, `PP_fsm_down`,
`mdm_scif_hw_restore`, `SetEventMask`, `PP_htontcp`, `PP_pap_monitor`).

## 8. Résultats des contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1278 as expected: 1278 failed: 0
  errors: 0` ; `recompiled 13551` ; 30 contre-épreuves ; relocations 60 746 / 62 148.
- `python3 tools/check_proofs_symbols.py -v` : 13 516 fonctions prouvées, **0 contradiction**,
  0 exception périmée (les 77 « À RELIRE » sont antérieures et hors de ce lot).

## 9. Usage

Environ 0,9 M jetons (estimation), dominés par la lecture des désassemblages et les essais de formes
(`var.py`, `sd.py` du brouillon : quelques variantes par fonction, pas de balayage massif).
