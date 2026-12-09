# 235 — Phase 131, lot 5 : données de NETSDK104, bornes, restes de `sdk_text` (US5)

_Worktree `wt/p131-5`, branche `phase131-5`, base `f4d15a37`. 2026-12-09. Brouillon durable :
`../scratch/p131/lot5/` (scripts `bin/`, tableau `data-all.json`,
lignes `globals-rows.csv`, classement `sdk-rest-classes.csv`, relevés `bsrname-pool.txt`,
`sdk-rest-match.txt`)._

## Bilan

| Mesure | Avant | Après |
|---|---:|---:|
| Symboles de données NETSDK104 placés sans ligne de `globals.csv` | 66 | **9** (8 de `roc_k56`, `_header`) |
| Lignes ajoutées à `globals.csv` (`sdk-reloc`, `certain`) | — | **57** NETSDK104 + **7** R10.1 (`roc_k56`) |
| Types réduits à l'étendue du symbole de bibliothèque | — | 8 lignes |
| Notes complétées (`pCallbackTx`, `pCallbackRx`) | — | 2 |
| PPP `.data` (`PPP_LastError`, `PPP_GeneralTimeOut`, `PPP_TcpUped`) | appliqués | **vérifiés**, rien à corriger |
| Bornes 8C3C1400, 8C3C14E0 (`function-bounds.csv`) | `probable` | **`certain`** (entrées `MANUAL`) |
| `sdk_text` : fonctions restantes classées | 160 | 160 (0 preuve nouvelle ; 40 prouvables par une règle à trancher) |
| `check_globals.py` | OK | **OK** |
| `function_bounds.py --check` | OK | **OK** |
| `check_proofs_symbols.py --check` | 0 | **0 contradiction** |
| `netsdk_names.py --check` | OK | OK |

Aucune preuve ajoutée : pas de ligne pour `proofs.csv` (pas de `lot5-rows.csv`). Aucune variante,
aucun `permute.py`. Aucun pattern pour docs/45 (pas de recompilation).

## 1. Les 66 symboles de données NETSDK104

### Méthode

Méthode `sdk-reloc` de la phase 130 (docs/234-near-11-lot5.md § 5). Les fonctions NETSDK104
identiques à l'octet à un début donnent, par leurs relocations vers une section de données, la base
de la section. Le symbole à l'offset v est en base + v. Script `bin/data66.py` (218 symboles de
42 sections ; tableau `data-all.json`). Pour chaque symbole :

- **adresse** : toutes les relocations de la section d'accord sur la base ;
- **contenu** : les sections initialisées (C, D) sont comparées à l'image (`bin/secinit.py`) :
  `autab` C 908/908 octets égaux, `connect_` C 1712/1712, `rmtype` C 256/256, `mib` C 168/168 et
  5 relocations internes justes, `ppp` D 16/16 ;
- **étendue** : jusqu'au symbole suivant de la section (borne haute). Les relocations de tout le
  module qui tombent à l'intérieur (`bin/inner.py`) révèlent les statiques sans symbole
  (`_offsetmap`+0x100, `_break_count`+4 et +8, `_rx_crc16`+2, `_tcp_his_ip_addr`+7) ;
- **usage** : mots de pool de l'image dans l'étendue (`bin/poolrefs.py`) et références des autres
  modules par nom (externes : `_im_state` par `clear_prevwd`, `api_touroku`, `api_khlong`,
  `srch_pword`…).

### Résultat

57 lignes ajoutées (provenance `sdk-reloc`, confiance `certain`, nom = symbole sans `_`). Note :
valeur dans `pso-ram.bin`, rôle tiré des références (« reference par … » ou « aucune reference dans
l image »), symbole, section, module, base et nombre de relocations, étendue.

| Bibliothèque | Ajoutées | Exemples |
|---|---:|---|
| ASK | 39 | `cur_kh`, `entry2code` (`u8 *`), `ntgAskBuild` (`u8[60]`), `dic_name` (`char[128]`), `utobyte` (`u16[95]`), `cntab`, `offsetmap`, `mainindex` (`u8[4096]`), `kouho_rest`, `mem` (`u8[20000]`), pointeurs de `roman` |
| DMCAST | 3 | `framing_count`, `parity_count`, `break_count` |
| MODEM | 2 | `rx_crc16` (u16), `PCRWER_SHADDOW` (u8) |
| PPP | 6 | `tcp_his_ip_addr` (`u8[7]`, adresse impaire), `store_login_script1/2`, `argstr`, `argnum`, `cont_ipcp_s` |
| TCP | 7 | `mcb_page_size`, `mcb_struct_size`, `icmp_mib` (`u32[26]`), `udp_mib` (`u32[4]`), `const_ip_addr_tab`, `const_mib_addrs`, `pktdrv_send_buffer` (`u8[1514]`) |

13 des 57 n'ont aucune référence dans l'image (`cur_kh`, `ektable`, `ud_hchar`, `ud_inpc_buf`…) :
l'adresse reste un fait (base commune de la section), le type suit la taille.

Écarts de version vus dans le contenu (adresse inchangée) :

- `ntgAskBuild` : l'image porte « ntAsk Ver 1.07 Build:Jun 16 2000 », la bibliothèque « Ver 1.00
  Build:Oct 28 1999 » ; pointeur et « Dummy » identiques. L'ASK lié est plus récent que NETSDK104,
  avec le même code pour les fonctions identiques.
- `mcb_page_size` : valeur initiale 0x2000 dans l'image, 0x111C dans la bibliothèque.

### Types réduits (8 lignes existantes)

Ces lignes débordaient sur un symbole de bibliothèque. Le type passe à l'étendue du symbole ; la
valeur citée de `pso-ram.bin` suit la largeur du premier élément ; la note dit l'ancien type.

| Adresse | Nom | Avant | Après | Raison |
|---|---|---|---|---|
| 8C4F4094 | kouho_head | u32[13] | u8[4] | `_kouho_rest` en +4 (accès +0 et +2 par `inc_gun`) |
| 8C4F4148 | yomi_buf | char[84] | char[80] | `_ektable` en +0x50 |
| 8C4F419C | undo_cur_pos | u32[4] | u32 | `_undo_im_state` en +4 |
| 8C294CE2 | ask_symbol_jis_table | u16[9] | u16[8] | statique de `autab` C+0x20A ; `_utobyte` en +0x10 |
| 8C4FCD00 | mainupper | u32[3] | u32 | `_mainlower` en +4 |
| 8C4F45C8 | outbuf | u8[256] | u8[152] | `_ud_inpc_buf` en +0x98 |
| 8C51D910 | overrun_count | u32[4] | u32 | `_framing_count` en +4 |
| 8C4055BC | const_tcp_mib | u32[19] | u32[12] | `_const_ip_addr_tab` en +0x30 |

Les « accès regroupés en bloc » des anciennes notes visaient en fait les symboles voisins.

### Non ajoutés (9)

- **8 de `roc_k56`** (`_k56flags`, `_MaxK56ReceiveSpeed`, `_AgressivityLevel`, `_K56_training_cnt`,
  `_rate_mask`, `_v8bis_*`, `_tst_initial_ASYN`) : la disposition de BSG de NETSDK104 n'est pas
  celle de l'image (§ 2).
- **`_header`** (`dic_page` B+0, 8C4FC900, 1 024 octets, « ASK Copy… » dans `pso-ram.bin`) : quatre
  lignes d'analyse nomment déjà des champs de cet en-tête (`ask_dic_header_page` +0x30,
  `ask_dic_header_lo/hi` +0x34/+0x35, `ask_dic_header_buffer` +0x4E). Ajouter `header` chevauche.
  Il faudrait une structure dans `globals.h`. Point à trancher.

## 2. `pCallbackTx` et la section BSG de `roc_k56`

### `pCallbackTx` (8C5D4A2C) : nom R10.1 gardé

- Base de `dte_vxd` BSG : 8C5D3FF0 dans les deux versions (14 relocations NETSDK104, et R10.1).
- R10.1 (`Hitachi/modem.lib`) : `_pCallbackTx` +0xA3C, `_pCallbackRx` +0xA40, section de 0xA44.
  NETSDK104 : un seul `_pCallback` +0xA3C, section de 0xA40.
- `_dteGetStatus` de R10.1 est identique à l'octet en 8C3E7CF4 : il reloge +0xA3C en 8C5D4A2C et
  **+0xA40 en 8C5D4A30**. NETSDK104 n'a rien en +0xA40 (fin de section). La section suivante
  (`dteapi`, `glbScc_Pc`) commence en 8C5D4A38 : 8C5D3FF0 + 0xA44 arrondi à 8.
- Le module lié est donc celui de R10.1. `pCallbackTx` et `pCallbackRx` restent ; leur note le dit.

### `roc_k56` BSG : version R10.1

- NETSDK104 : BSG de 0xA4 octets ; ses 15 relocations placées donnent 4 bases (8C5D6338 ×11,
  8C5D6340, 8C5D633A ×2, 8C5D6339).
- R10.1 : BSG de 0xAC octets (`_k56flags` en +9 et non +8, etc.). **211 relocations de 51 fonctions
  identiques**, toutes d'accord sur 8C5D6338 (`bin/rocbsg.py` avec `NETSDK104_DIR` pointé sur
  `Hitachi/modem.lib`).
- Les noms `sdk-reloc` de R10.1 déjà posés sont justes. Le soupçon de décalage d'un octet de la
  phase 130 (`handshake_status` contre `_volume_state`) venait de la disposition NETSDK104.
- 7 symboles R10.1 sans ligne ajoutés (aucune référence dans l'image) : `MaxK56TransmitSpeed`
  8C5D634A, `MaxK56ReceiveSpeed` 8C5D634C, `e_seq` 8C5D6358, `rate_mask` 8C5D6366,
  `v8bis_dual_detected` 8C5D636B, `v8bis_signal_detected` 8C5D636C, `tst_initial_ASYN` 8C5D636D.

## 3. PPP `.data`

- NETSDK104 `pppapi` D : `_PPP_ConnectionStatus` +0 … `_PPP_LastError` +0x10, `_PPP_ComUsing`
  +0x14, `_PPP_GeneralTimeOut` +0x18, `_PPP_TcpUped` +0x1C. Base 8C337F48 (6 relocations de
  `ppp_is_abort`, 2 octets d'écart de code ; 5 de `ppp_open_sub`).
- R10.1 `pppapi` D a `_PPP_rcvIntProcessEnable` en +0 et tout décalé de 4 : base 8C337F44
  (8 relocations de `ppp_open_sub` d'accord). **Les deux versions donnent les mêmes adresses** pour
  `PPP_ConnectionStatus` à `PPP_TcpUped`.
- 8C337F44 tranche : le D de `ppp` (0x18 octets dans les deux versions, base 8C337F30 par
  relocations, 16/16 octets égaux) va jusqu'à 8C337F48. 8C337F44 est sa statique
  (`ppp_recv_escape`, écrite par `ppp_recv` du même module). La disposition R10.1 chevaucherait :
  `pppapi` lié est celui de NETSDK104.
- `PPP_LastError` 8C337F58, `PPP_GeneralTimeOut` 8C337F60, `PPP_TcpUped` 8C337F64 : justes.
  Rien à corriger.

## 4. Bornes 8C3C1400 et 8C3C14E0

- Entrées `MANUAL` ajoutées à `tools/function_bounds.py` (note « entree SDK statique: libninja
  fballoc_kamui_lib_.obj.elf PSG+0x2460 / +0x2540 … »).
- Lignes de `symbols/function-bounds.csv` : `bounds-fix`, `certain`, note de l'entrée `MANUAL`
  (les lignes existantes sont collantes : `MANUAL` ne les remplace pas seul).
- Preuve relue sur l'image : 8C3C13C4 `rts ; nop`, `nop` jusqu'au pool 8C3C13E0, `nop` jusqu'à
  8C3C1400, prologue `r14…r8`, `sts.l pr`. 8C3C14A6 `rts` (slot `mov.l @r15+,r14`), `nop`, pool
  8C3C14C0, `nop`, 8C3C14E0 prologue `r14…r10`, `sts.l pr`. Octets prouvés par les tranches
  `_kmiFBGarbageCollect[0x1792:0x1872]` et `[0x1872:0x18F0]` de `tests/mwshc/sdk/katana_libninja.c`.
- `function_bounds.py --check` : OK.

## 5. Restes de `sdk_text` (160)

Liste : `sdk-rest.txt` ; classement : `sdk-rest-classes.csv`. Rejets de
`sdk_library_proofs.py --report` (R10.1 et r11b) : 7 seulement ont un candidat de même nom
(2 `relocation`, 2 `trop-court`, 2 `nom-different`, 1 `borne`) ; 153 n'en ont aucun d'identique.
Comparaison aux membres SYSROF de même nom (NETSDK104, R10.1 `Hitachi/*.lib`) : `bin/rest.py`,
`bin/diffat.py`, `bin/bsrname.py`.

| Cause | Nombre | Blocs |
|---|---:|---|
| Même code ; seuls diffèrent des `bsr`/`bra` vers des fonctions de même nom, des littéraux de pool partagé de même valeur ou relogés vers le même nom, des pointeurs internes vers la fonction de même nom | **40** | mwSfd 27, syRtc 7, ntTcp 4 (`pd_receiver1/2`, `TCP_TcbDelete`, `TCP_Drop`), syDds 2 |
| Autre version (écarts réels : constantes, pools, code) | 60 | mwSfd 28, ntTcp 14, gdFs 9, syRtc 5, syG2 4 |
| Pilote Ethernet `dl`/`ETD` absent des kits (le `dl` de NETSDK104 est un autre pilote) | 41 | dl |
| `syExtChk` : aucun membre SYSROF ; R11b 2.02 contre 2.03 | 7 | syExtChk |
| Statique sans symbole d'aucun kit | 6 | `mwsfdsub_set_default_cond`, `gdfs_is_iso9660_pvd`, `gdfs_dirrec_set_current`, `gdfs_mount_disc`, `tcp_update_rto`, `FUN_8c3d5bb4` |
| Moins de 8 octets, ancrage contraire (voisins d'une autre disposition) | 2 | `mwPlyGetBright`, `mwPlyGetBrightOfst` |
| Code du lanceur (jeu) | 2 | `mainana_launch`, `FUN_8c3fff84` |
| Coïncidence d'octets (6 o.) | 1 | `mwMngPreInit_wrap` |
| Borne | 1 | `njTexMemCopy` (26 octets dans `functions.csv` : la suite par continuité jusqu'à `njTexMemCopy32` ; membre de 10 octets) |

### Ce qui sépare les 40 d'une preuve

Les écarts sont tous de la même nature (`bin/diffat.py`) : déplacements PC-relatifs vers l'extérieur
de la fonction. Exemples : `TCP_TcbDelete` +0x54 `bsr` (B509 contre B52E) ; `mwSfdSetOutVol` +0x12
`mov.l @(disp,PC)` (D337 contre D339 : pool partagé à une autre place) ; `syRtcAicaSetDateLo` +0xE
et +0x12. SHC partage les pools entre fonctions d'un module et appelle par `bsr` sans relocation :
une autre disposition du module (autres fonctions de taille différente) change ces mots. Le code
lui-même est le même.

`bin/bsrname.py --pool` (relevé seulement, aucune preuve écrite) admet un mot différent si :

- `bsr`/`bra` : la cible du membre est le début d'un symbole S ; celle de l'image est le début de
  la fonction nommée S dans `functions.csv` ;
- `mov.l @(disp,PC)` : le littéral visé dans l'image vaut ce que vaut celui du membre (constante
  égale, externe relogé vers une fonction ou une globale de ce nom, pointeur interne vers la
  fonction de ce nom) ;
- relocations internes (`@rel`) : la cible a le nom de la fonction pointée dans l'image ;
- étendue : le membre couvre au moins la taille de `functions.csv`, sans dépasser le début suivant.

`mw_compare.py` et `sdk_library_proofs.py` ne vérifient pas ces mots par nom : ils sont hors de
mes fichiers. Les 40 restent non prouvées. Point à trancher 1.

Autres impasses relues :

- `mwSfdExecDecSvrHndl`, `mwPlySetCompoMode` (rejet `relocation`) : les deux `@rel` visent des
  fonctions du même module ; dans l'image, ces mots pointent bien sur les fonctions de ce nom
  (8C34D86C, 8C34D884…), mais à un autre décalage. Ils sont dans les 40.
- `mwPlySfdFinish` : `nom-different` (`_SFMPS_Finish`, mêmes 14 octets). Le membre de même nom ne
  diffère que par son littéral partagé, relogé vers `_SFD_Finish` (vérifié) : dans les 40.
- `njTexMemCopy` : `functions.csv` vient de Ghidra (corps qui suit la chute dans
  `njTexMemCopy32`). Les entrées secondaires sont déjà en `MANUAL` (phase 123). Rien à faire ici.

## Auto-contrôle (graine 2026)

20 lignes de `globals-rows.csv` tirées au hasard (`bin/selfcheck.py` : base recalculée depuis les
relocations brutes des fonctions placées du module, symbole en base + offset, références de pool
dans l'étendue du type, cohérentes avec la note) : **20/20**. Un premier passage donnait 14/20 :
le script cherchait des références sur 4 octets pour des variables d'un ou deux octets (il voyait
les voisines). Corrigé dans le script ; les lignes n'ont pas changé.

## Points à trancher

1. **Règle « appels et littéraux vérifiés par nom »** pour `sdk_library_proofs.py` (ou
   `mw_compare.py`) : 40 fonctions de `sdk_text` (liste `OK` de `bsrname-pool.txt`). C'est
   l'analogue des `@sym` pour les mots PC-relatifs que SHC ne reloge pas. Gain possible :
   4 752 → 4 792 sur 4 912.
2. **`_header`** (8C4FC900) : structure d'en-tête du dictionnaire qui engloberait les 4 lignes
   d'analyse, ou statu quo.
3. **Confiance des noms R10.1 de `roc_k56` et `dte_vxd`** : 211 relocations d'accord pour
   `roc_k56`, `_dteGetStatus` identique pour `pCallbackTx/Rx`. Les lignes `sdk-reloc` de la
   phase 25 sont `probable` ; `certain` serait fondé. Non changé.
4. **Intégration** : `globals.csv` change d'abord les en-têtes et l'export aux passes (`globals.h`,
   `build/src`) ; 8 types réduits (tableaux → scalaires pour `undo_cur_pos`, `mainupper`,
   `overrun_count`) peuvent changer quelques lignes de `build/decomp`.

## Écarts

- Aucun dépassement de plafond (aucune variante, aucun `permute.py`, balayages de script sous 300).
- Aucun processus tué.
- `symbols/globals.csv` réécrit par `bin/rows66.py --apply` (ordre par adresse, identique à
  l'existant : diff de 74 ajouts et 10 remplacements).

## Fichiers modifiés

- `symbols/globals.csv` : 64 lignes ajoutées, 8 types réduits, 2 notes complétées (lignes
  d'actions : `scratch/p131/lot5/globals-rows.csv`).
- `symbols/function-bounds.csv` : 2 lignes (8C3C1400, 8C3C14E0 → `certain`).
- `tools/function_bounds.py` : 2 entrées `MANUAL`.
- Ce document.
- Pas touché : `proofs.csv`, `sdk-analysis-names.csv`, `tools/netsdk_names.py`,
  `tests/mwshc/sdk/`, `tests/mwshc/netsdk/`, docs/45.
