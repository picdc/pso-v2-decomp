# Phase 88, lot 1 : access_ppp_tcp, objets pppapi, pk_drv et SCIF du modem

Spec : `specs/087-mix-5/` (US1). Worktree `phase88-1`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single -size` (docs/45 P9.1, P9.41, P9.62). `-macsave=0` pour `ppp_pppapi.c` et
`mdm_scif_api.c`, qui multiplient (`muls.w`, `mul.l`).

## 0. Résumé

- **37 fonctions prouvées à l'octet**, en **4 fichiers** `tests/mwshc/shc/` (`@unit-partial
  access_ppp_tcp`). Les quatre objets sont écrits en entier : 60 fonctions, dont 23 en `// near`,
  chacune avec son écart.
- **docs/45** : P9.260 à P9.268 et 9 lignes d'index (après la ligne P9.247).
- **Non tentés** (usage) : mission 2 (`near` de `ppp_ppp.c` et `mdm_api.c`) et mission 3 (ASK).
- Les objets `pppapi` et `pk_drv` de l'image sont d'autres builds que les membres R10.1
  (§3). Les deux objets SCIF n'ont pas de membre.

## 1. Méthode

- Membres R10.1 `pppapi.obj` et `pk_drv.obj` (`ppp.elf.lib`) lus au brouillon par `sh-elf-objdump
  -dr` (P9.112) : bornes, relocations nommées, `.data`, `.rodata`. Rien de ces sorties n'est versé.
- Image désassemblée au brouillon, pools annotés par les noms de `functions.csv` et `globals.csv`.
- Outils du brouillon (aucun dans le dépôt) : `ann.py` (pools annotés), `dd.py` (diff aligné de
  `mw_compare.py --diff`, registres masqués au besoin), `v.py` (variantes d'une fonction), `ml.py`
  (listing SHC aux adresses de l'image).
- `tools/permute.py` : quatre fois 2 à 3 minutes (`ppp_is_abort`, `PP_pkd_lcp_open`,
  `DPD_get_rcv_mode`, `PP_ip_route`), sans gain.

## 2. Fichiers créés

| Fichier | Objet | Prouvées | near (code identique, pool ou `bsr` décalé) | near (écart réel) |
|---|---|---:|---|---|
| `ppp_pppapi.c` | `pppapi` 8C1FF208-8C1FFA97 | 3/10 | `pppcall`, `ppp_call_close`, `ppp_close_sub`, `ppp_call_get_status`, `ppp_call_get_statistics` | `ppp_is_abort`, `ppp_open_sub` |
| `ppp_pk_drv.c` | `pk_drv` 8C1FD78C-8C1FE193 | 23/27 | — | `PP_pkd_lcp_open`, `DPD_get_rcv_mode`, `PP_GetPPPStatus`, `PP_ip_route` |
| `mdm_scif_api.c` | SCIF (mdmAPI B) 8C205030-8C205B9F | 11/21 | `mdm_scif_set_comm_state`, `mdm_scif_set_comm_state2`, `mdm_scif_set_baud`, `mdm_scif_purge_tx_buffer`, `mdm_scif_purge_rx_buffer`, `mdm_scif_close`, `mdm_scif_hangup` | `mdm_scif_open`, `mdm_scif_get_comm_state2`, `mdm_scif_get_comm_state` |
| `mdm_scif_ddal.c` | SCIF (DDAL B) 8C205D18-8C205E4B | 0/2 (+2 vides) | — | `mdm_scif_get_tx_buffer`, `mdm_scif_set_rx_buffer` |
| **Total** | | **37/60** | 12 | 11 |

Prouvées :
- `ppp_pppapi.c` : `ppp_call_open`, `AvepppSetDns`, `AvepppGetDns`.
- `ppp_pk_drv.c` : `PP_pkd_ppp_up`, `PP_pkd_pap_open`, `PP_pkd_chap_open`, `PP_pkd_ipcp_standby`,
  `PP_pkd_ipcp_open`, `PP_pkd_ppp_close`, `DPD_driver_info`, `DPD_access_type`, `DPD_release_type`,
  `DPD_send_pkt`, `DPD_terminate`, `DPD_get_address`, `DPD_reset_interface`, `Pd_get_parameter`,
  `DPD_as_send_pkt`, `pd_check_handle`, `DPD_set_rcv_mode`, `_quick_odd_mvn_wrap`, `pd_ppp_send`,
  `pd_com_open`, `PP_direct_pk_send`, `PP_direct_pk_recv`, `PP_direct_pk_stat`.
- `mdm_scif_api.c` : `mdm_scif_delay_ms`, `mdm_scif_drop_dtr`, `mdm_scif_enable_dtr`,
  `mdm_scif_rx_avail_size`, `mdm_scif_rx_free_size`, `mdm_scif_tx_avail_size`,
  `mdm_scif_tx_free_size`, `mdm_scif_init`, `mdm_scif_read`, `mdm_scif_write`, `mdm_scif_finish`.

Noms : ceux de `symbols/functions.csv`, sans renommage (préfixes `r10.libppp.a._` et
`r11.libsh…` retirés par le comparateur). Les statiques (`ppp_call_*`, `pd_*`) sont `static` dans le C.
`mdm_scif_ddal.c` n'a aucune preuve ; ses deux fonctions vides (8C205E22, 8C205E26) sont absentes de
`functions.csv` et écrites sans `@addr` (`FUN_8C205E22`, `FUN_8C205E26`). `symbols/proofs.csv` n'est
pas touché.

Noms locaux aux preuves (`@sym`, absents de `globals.csv`) :
- `pppapi` : `pppapi_dbg_fmt` (8C2EC3C8), `pppapi_dbg_file` (8C2EC3D8), `tcp_his_ip_addr`
  (8C512EC5, nom du membre), `ppp_call_param0/1/2` (8C512ECC, 8C512EE0, 8C512F38),
  `ppp_call_param1_name` (8C512EF8), `store_login_script1/2` (8C512F84, 8C513184, noms du membre),
  `ppp_call_str5`, `ppp_call_user`, `ppp_call_pass` (8C513784, 8C5137C4, 8C513804).
- `pk_drv` : `pk_drv_dbg_fmt`, `pk_drv_dbg_file` (8C2EC320, 8C2EC330), `dpd_if_class` (8C337EFA),
  `dpd_if_type` (EFC), `dpd_if_number` (EFE), `dpd_functionality` (F00), `dpd_driver_name` (F02),
  `dpd_my_address` (8C337F10), `dpd_his_address` (8C337F16), `dpd_statistics` (8C50B248).
- SCIF : `mdm_scif_dtr_state` (8C51532C), `mdm_scif_baud_code` (8C515420).

## 3. Faits de source

- **pppapi** (`pppcon\pppapi.c`, traces `dbPrint(1, "DEBUG: %s(%d)\n", fichier, ligne)`) :
  - Le `.data` de l'image (8C337F48) n'a pas `PPP_rcvIntProcessEnable`, premier mot du membre : huit
    mots, `PPP_ConnectionStatus` +0 … `PPP_TcpUped` +0x1C. Le reste du code a la forme du membre, aux
    registres près.
  - `pppcall(cmd, arg, out)` : 0 ouverture, 1 fermeture, 2 état, 3 statistiques (sous
    `PP_OS_CriticalLock`), -99 sinon.
  - `ppp_call_open` recopie la configuration (huit pointeurs : trois structures de 20, 24 et
    32 octets, cinq chaînes) dans le `.bss` et pose `PPP_ConnectionStatus = PPP_OpenRequest = 1`.
  - `ppp_open_sub` : `PP_pkd_ppp_up`, deux scripts `PP_GoScript`, attente de la porteuse
    (`PP_ComLineSence`, délai `p1->timeout` secondes), LCP, IPCP en attente, puis PAP (`auth & 0x7F`
    = 0), CHAP (= 2), rien (= 1) ou selon la négociation (= 4 : 0x80 PAP, 0x82 CHAP). Codes d'échec
    dans `ppp_ctx_state` (`PPP_LastError` du membre) : 1 numérotation, script, 3 porteuse, 5 LCP ou
    authentification, 6 refus (-18), 7 IPCP, 8 interface ; `PPP_ConnectionStatus` vaut alors 8.
  - `ppp_is_abort` : état 5, demande de fermeture, ou délai `p1->timeout * 1000` ms dépassé.
- **pk_drv** (`custom\pk_drv.c`) : interface de pilote de paquets (DPD) sur PPP.
  - Sept premières fonctions : code du membre. `DPD_driver_info` n'enregistre plus le rappel série ;
    `DPD_get_statistics` devient la copie de 28 octets `_quick_odd_mvn_wrap` ; `DPD_RcvInt` manque.
  - Huit types d'accès de 20 octets : en usage +0, classe +1, numéro +4, type +5 (8 octets),
    longueur +14, récepteur +16. `PP_ip_route` fabrique une trame Ethernet (deux adresses de
    `.data`, type 0x0800) et la remet au récepteur du type 0 (`receiver(0, 0, len, 0)` alloue,
    `receiver(0, 1, len, p)` remet).
  - `pd_com_open` traduit cinq codes en champs de configuration de `PP_ComOpen` (chaînes de ternaires,
    P9.262).
- **SCIF, mdmAPI B** : même interface et même ordre que `mdmAPI_`, sur le port SCIF. DCB de 12 octets
  `char` (`mdm_scif_dtr`). Parité, longueur et bits d'arrêt vont dans SCSMR2 ; vitesse par code
  (1..54 → 300..460800 bauds, float). Une baisse de DTR raccroche par commandes AT (`AT`, `+++`,
  `ATH`) et attend `OK` ou `ER` dans une fenêtre de 4 octets. Deux sorties de `mdm_scif_hangup` ne
  restaurent pas le masque d'interruptions (forme de l'image).
- **SCIF, DDAL B** : pendant de `mdmDDAL_` pour les gestionnaires d'interruption SCIF ; le reste
  passe par un pointeur et le nombre copié par la valeur rendue.

## 4. Impasses et formes essayées

- **`ppp_open_sub`** (P9.266) : l'image garde dbPrint, le format, Lock et UnLock dans r8..r11 et
  recharge le nom de fichier. SHC garde le nom de fichier et une seule des deux fonctions, celle
  déclarée la première. 1006 octets contre 1012 ; les pools de la fin de l'objet en sont décalés,
  d'où cinq fonctions `near` à code identique.
  - Essais : format et fichier `extern` (adresses vérifiées), `static const char[]`, `static char[]`,
    littéraux, `__FILE__`, ordre des déclarations.
  - Acquis (structure identique hors registres) : `goto dialed` après le premier script, boucle de
    porteuse en `for (;;)` avec `break`, tests PAP/CHAP en deux groupes avec `goto auth_check`,
    `auth` en `int16`, bloc d'erreur placé dans le dernier `if`, `ip <<= 8; ip |= …`.
- **`ppp_is_abort`** : r1/r2 permutés. Essais : tests séparés, conditions inversées, locale, cast
  `unsigned`, types des globales, retour `int16`, `permute.py`.
- **`PP_pkd_lcp_open`**, **`DPD_get_rcv_mode`** : un registre (4 octets). Essais au fichier (notes `near`).
- **`PP_GetPPPStatus`** : l'image recopie le pointeur IPCP (`mov r6,r7`). Une copie `side_p =
  &ipcp_p->local` la fait apparaître (79 octets au lieu de 243), l'ordre des registres reste faux.
- **`PP_ip_route`** : l'image n'a pas de cadre et garde la longueur étendue dans r11.
- **`mdm_scif_get_comm_state*`** : l'image range l'octet de SCSMR2 en pile sans le relire et garde
  0 dans r14. Essais : `volatile char`, `char[1]`, union, `int` étendu, pointeur sur la locale.
- **`mdm_scif_open`**, **`mdm_scif_get_tx_buffer`**, **`mdm_scif_set_rx_buffer`** : registres (notes
  `near`) ; dans les deux derniers, SHC fusionne le compteur et la valeur rendue.

## 5. Points à vérifier par l'agent principal

- `globals.csv` :
  - 8C337F58 `ppp_ctx_state` est `PPP_LastError` du membre (code d'échec 1..8) ; 8C337F60
    `ppp_open_start_time` est `PPP_GeneralTimeOut`, 8C337F64 `ppp_open_active` est `PPP_TcpUped`.
  - 8C512F58 `ppp_call_config` est une structure de huit pointeurs : 8C512F5C `ppp_open_params`,
    8C512F60 `ppp_call_params`… en sont les champs +4, +8…, pas des globales séparées.
  - 8C513A2C `ppp_info_block` est `_ppp_info` du membre (nom utilisé par `ppp_pppcon.c`).
  - 8C50B1A8 `dpd_types` : 8 × 20 octets (pas u8[1][20]). 8C50B24C/8C50B254 sont les champs +4 et
    +12 des statistiques de 28 octets en 8C50B248.
  - 8C337EF8 `dpd_driver_data` (u8[40]) recouvre sept variables séparées (une entrée de pool chacune).
  - 8C51532C (état DTR) et 8C515420 (code de vitesse SCIF) n'ont pas de nom.
- `functions.csv` : 8C205E22 et 8C205E26 (deux fonctions vides du DDAL SCIF) n'ont pas de ligne.
- Signatures :
  - `pppcall`, `ppp_open_sub` rendent int ; `ppp_close_sub` rend int16 (`mov #0,r0` sans réutiliser
    le zéro d'un registre).
  - `PP_pkd_*` rendent int16 ; `PP_pkd_ppp_up(int inutilisé, int16 ×5)`.
  - `PP_ifconfigdown` est appelée avec deux arguments (adresse, masque) par `ppp_close_sub`, alors
    que `ppp_tcp_call.c` la déclare sans paramètre.
- `mdm_scif_ddal.c` n'a aucune preuve : à garder pour la forme de l'objet ou à retirer (comme
  `ntinf_us.c`).

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree et `python3 tools/check_proofs_symbols.py -v` :
  résultats au §8.

## 7. Auto-contrôle (graine 2026)

On tire 20 éléments parmi les 179 `@addr` et `@sym` des quatre fichiers (`random.seed(2026)`,
`random.sample`). Chacun est relu contre `functions.csv` et `globals.csv`.

Résultat : **20/20 conformes**.
- 18 noms sont identiques aux csv, avec ou sans préfixe de bibliothèque.
- `mdm_scif_baud_code` (8C515420) et `dpd_statistics` (8C50B248) sont absents des csv (noms locaux,
  §2) ; leurs adresses se relisent dans les pools de l'image (`mdm_scif_set_baud`,
  `_quick_odd_mvn_wrap`).
- Le tirage a relevé `_ppp_info` (8C513A2C), nommé `ppp_info_block` dans `globals.csv` : corrigé
  avant le contrôle final.

## 8. Résultats des contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1309 as expected: 1309 failed: 0
  errors: 0` ; `recompiled 13863` ; 30 contre-épreuves ; relocations 63 013 / 64 457.
- `python3 tools/check_proofs_symbols.py -v` : 13 822 fonctions prouvées, **0 contradiction**,
  0 exception périmée.
- Aucun processus laissé en cours (`permute.py` sous `timeout`, terminé).

## 9. Usage

Environ 1,3 M jetons (estimation). L'essentiel : lecture des désassemblages annotés et essais de
formes (quelques variantes par fonction, `permute.py` quatre fois).
