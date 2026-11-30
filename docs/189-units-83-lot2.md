# Phase 86, lot 2 : îlot SHC ntInf (`shc_misc_8C23E330`) et listes de candidats ASK

Spec : `specs/085-mix-3/`. Worktree `phase86-2`. SHC 5.1r13, `-cpu=sh4 -endian=little -fpu=single
-size -macsave=0` (les versions 5.0r26 à 5.1r11 et l'absence de `-size` ne changent rien ici).
Lot interrompu une fois par la limite d'usage, puis repris.

## 0. Résumé

- **48 fonctions prouvées à l'octet** en 2 fichiers, plus un fichier sans preuve (`ntinf_us.c`).
- `shc_misc_8C23E330` : **43/63** (le module ntInf 4.03 à 43/56, le premier objet à 0/7), plus
  `strnlen_bounded` (8C23FC86, hors des bornes de l'unité mais dans le même objet).
- ASK (`access_ppp_tcp`) : **4** fonctions de listes de candidats.
- `nt_inf.obj` (R10.1, ntInf Ver 2.00) **n'est pas l'objet de l'image** (ntInf Ver 4.03 du 16
  novembre 2000) : 22 fonctions contre 56 et pas de `NetworkInfo2`. Six fonctions ont la même forme
  aux pools près (`wait_done`, `check_valid`, `init_fm`, `ntInfIsNetworkInfo`, `ntInfGetNetworkInfo`,
  `ntInfGetFlag`) ; les autres diffèrent (33 à 61 mots).
- docs/45 : **P9.200 à P9.204** et 5 lignes d'index (après la ligne P9.166).

## 1. Fichiers créés (`tests/mwshc/shc/`)

| Fichier | Objet | Prouvées | near |
|---|---|---:|---:|
| `ntinf_us.c` | netinfus + lecteurs ISP, 8C23E330-8C23E77B | 0 | 7 |
| `ntinf_inf.c` | ntInf 4.03, 8C23E77C-8C23FCDB | 44 | 13 |
| `ask_candlist.c` | listes de candidats ASK, 8C1F420A-8C1F42F7 | 4 | 2 |
| **Total** | | **48** | **22** |

`ntinf_us.c` et `ntinf_inf.c` portent `@unit-partial shc_misc_8C23E330`, `ask_candlist.c`
`@unit-partial access_ppp_tcp`. Noms de `symbols/functions.csv`, sans renommage. Globales de
`globals.csv` (`nt_inf_work`, `ntinf_data`, `ntinf_flags`, `ask_cur_segment_len`). Nom local à la
preuve : `netinfus_magic` (8C345FE8, pointeur vers la chaîne de signature, absent de globals.csv).
`symbols/proofs.csv` n'est pas touché.

Prouvées (ntInf) : `wait_done`, `check_valid`, `ntinf_check_common_info`, `init_fm`,
`_ntInfSetCurrentIspNumber`, `ntInfExit`, `ntInfIsNetworkInfo`, `ntInfGetNetworkInfo`,
`ntinf_get_network_info_ext`, `ntInfGetNetworkAccessInfo`, `ntInfGetFlag`, `ntInfGetLoginId`,
`ntInfGetLoginPasswd`, `ntInfGetAccessPointNumber`, `ntInfGetDnsServerAddress`, `ntInfGetMailAddress`,
`ntInfGetMailServer`, `ntInfGetPopServer`, `ntInfGetPopId`, `ntInfGetPopPasswd`, `ntInfGetProxyServer`,
`ntInfGetProxyPortNum`, `ntInfGetNetworkAccessInfoFlag`, `ntInfGetNetworkAccessInfo2`,
`ntInfGetTCPIPInfo`, `ntInfGetNetworkAccessInfo2Flag`, `ntInfGetIPAddr`, `ntInfGetParentalPasswd`,
`ntInfGetMailAccount`, `ntInfGetTCPIPInfoFlag`, `ntInfGetSubnetMask`, `ntInfGetBroadcast`,
`ntinf_get_gateways`, `ntInfGetHost`, `ntInfGetDomain`, `ntinf_get_socks_server`,
`ntinf_get_socks_port`, `ntInfGetISP`, `ntInfGetURL`, `ntInfGetSummerTimeStart`, `ntInfGetModemInit`,
`ntInfGetCommonFlag`, `ntInfGetNetworkCommonInfo`, `strnlen_bounded`.
Prouvées (ASK) : `ask_candidate_next_b`, `ask_candidate_next`, `ask_list_last`, `ask_candidate_count`.

## 2. Faits établis

- **Deux objets** dans l'unité. Le premier (8C23E330-8C23E77B) : pools partagés 8C23E45C,
  8C23E560, 8C23E618, 8C23E704 et `bsr` internes ; il appelle ntInf par `jsr`. Le second commence
  en 8C23E77C (`wait_done`) et finit au pool 8C23FCC6-8C23FCDB, après `strnlen_bounded` et
  `strnchr` (8C23FCA0). `str_split_comma_space` (8C23FCDC) appelle ces deux fonctions par `bsr` :
  elle est sans doute du même fichier source mais après le pool ; non tentée.
- **8C23EAA6** : fonction de 4 octets (`bra ntInfInit ; nop`) absente de `functions.csv`, entre
  `_ntInfSetCurrentAccountNumber` et `ntInfInit`. Sans doute `ntInfInit2` du SDK (même prototype).
  Écrite sans `@addr` (`FUN_8C23EAA6`).
- **Bloc d'informations** de 0xAC8 octets (`malloc9(0xAC8)` ou tampon de l'appelant) : `NetworkInfo2`
  du SDK R10.1 jusqu'à 0xA14, puis début d'heure d'été (4 octets, 0xA14), fin (0xA18), écart (u32,
  0xA1C), chaîne d'init du modem (48 octets, 0xA20) et 5 identifiants de communication de 24 octets
  (0xA50). Bit 0x80000000 de `comm_info.flag` : extension présente ; bits 1/2 : heure d'été / modem
  externe ; bits 0x100..0x1000 de `ext_info1.flag` : identifiant n présent.
- `ntinf_flags` : bit 1 tampon de travail fourni, bit 2 bloc fourni, bit 4 initialisé (version 4 :
  LAN et blocs 0xC0..0xED lus ; sinon 0xC0..0xCB). Tampon fmMng de 0x4000 octets.
- Les plafonds de copie de `lan_info` ne suivent pas toujours la taille du champ : adresse de
  courrier plafonnée à 0x90 alors que le champ du SDK fait 140 octets.
- `check_valid_ext` est appelée par `jsr` depuis `ntInfGetSummerTimeEnd` et au-delà : la distance
  dépasse la portée d'un `bsr` (SHC choisit seul).
- ASK : candidats chaînés par +16, bit 0 de l'octet +0 = candidat composé qui continue, texte à +1,
  longueur à +6.

## 3. Impasses et formes essayées

- **`netinfus_load`** (10 octets de moins) : l'image calcule la borne 5 comme `mov #4 ; add #1`
  avec une garde `cmp/pl`, garde 4 dans r8, 60 dans r9 et 0x80 = 60 + 68 dans r10. Essais : `i < 5`,
  `i <= 4`, variable `n` (4, 4 + 1, 265 / 60 + 1, `sizeof`), boucle sur le bloc 0x80..0x84 (`int`,
  `Uint32`, `<` et `<=`), boucle sur le reste à copier, `while`, `register`, versions 5.0r26 à
  5.1r11, sans `-size`, `-speed`. Toutes repliées. Le premier pool commun est donc décalé, et les six
  autres fonctions de l'objet restent `near` (registres ou pools).
- **`ntInfUSGetNetInfUS`** : l'image range le résultat de `netinfus_load` en pile sans le relire
  (cadre de 8). Essais : `return ret`, `||`, `if` séparés, locale `len`.
- **`copyPhoneNumber`** : l'image garde 0 dans r9. Essai : `len = 0` en tête (éliminé).
- **`ntinf_get_dial_info`** : SHC garde l'adresse du tampon local dans r12 (un registre sauvé de
  plus) ; essai : tampon dans une structure.
- **`ntInfSummerTime`, `ntInfExternalModem`** (P9.204) : l'image recharge `mov.w 0x9DC` ; 2 octets
  de moins chacune, ce qui décale le pool et les relocations internes de `ntInfGetSummerTimeEnd`,
  `ntInfGetSummerTimeDiff`, `ntInfGetCIDStruct`, `ntInfGetCommunicationID` et `strnchr` (code
  identique pour les cinq).
- Registres seuls (même taille) : `load_net_info` (buf en r9 dans l'image ; sans `register`, buf part
  en pile), `ntinf_check_valid_ext` (r0/r3), `ntinf_check_access_info2` (r2/r3), `_ntInfSetCurrentIspNumber2`,
  `_ntInfSetCurrentAccountNumber`, `ntInfInit` (r2/r3 autour de `malloc9`).
- ASK `ask_candidate_width`, `ask_candidate_nth` : code identique, pool vidé au milieu de
  `ask_candidate_nth` dans l'image. Il faudrait l'objet entier, qui commence avant 8C1F418C
  (`ask_candidate_seen` lit le pool 8C1F41A0 partagé). `ask_candidate_seen` écrit en essai : 55
  octets différents, non gardé.
- Non tentés faute d'usage : scores (8C1F30F8..8C1F3833), construction des candidats
  (8C1F3A84..8C1F4189), pages et formats (8C1F42F8..), lecture, romaji (8C1F50B0..), connexions
  (8C1F560C..), `caseD_*` (8C1F5C28..).

## 4. Points à vérifier par l'agent principal

- **translation-units.csv** : l'objet ntInf finit en 8C23FCDB ; `strnlen_bounded` (8C23FC86) et
  `strnchr` (8C23FCA0) sont dans l'objet mais hors de `shc_misc_8C23E330` (8C23E330-8C23FC86) ;
  `strnchr` ouvre `gap_8C23FCA0`. Étendre l'unité jusqu'à 8C23FCDC est à décider.
- **functions.csv** : fonction de 4 octets en 8C23EAA6 (saut vers `ntInfInit`), sans ligne.
  `ntinf_check_access_info2` (taille 112) va en réalité jusqu'à 8C23E983 (le code reprend après le
  pool 8C23E908).
- **globals.csv** : 8C345FE8 (pointeur vers la signature des réglages US) n'a pas de nom ; nom local
  `netinfus_magic`. La taille de `ntinf_data` pointé est 0xAC8.
- `ntinf_us.c` n'a aucune preuve : à garder pour la forme de l'objet ou à retirer selon la convention
  (comme `ask_cmd.c`).

## 5. Résultats et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1294 as expected: 1294 failed: 0
  errors: 0` ; `recompiled 13745` ; 30 contre-épreuves ; relocations 61 914 / 63 336.
- `python3 tools/check_proofs_symbols.py -v` : 13 710 fonctions prouvées, **0 contradiction**,
  0 exception périmée.
- Auto-contrôle : 20 fonctions tirées parmi les 48 (`random.seed(2026)`, `random.sample`), relues
  contre `symbols/functions.csv` (adresse et nom) et recomparées : **20/20** conformes
  (`ntInfGetNetworkInfo`, `ntInfGetProxyServer`, `ntinf_get_gateways`, `ask_candidate_next`,
  `ntInfGetCommonFlag`, `ntInfIsNetworkInfo`, `ntInfGetDnsServerAddress`, `ntInfGetURL`,
  `ntInfGetSummerTimeStart`, `ntinf_get_socks_server`, `ntInfGetIPAddr`, `ntinf_get_socks_port`,
  `ntInfGetModemInit`, `ntInfGetBroadcast`, `ntInfGetMailAccount`, `ntInfGetMailAddress`,
  `wait_done`, `ntInfGetPopPasswd`, `ntinf_check_common_info`, `init_fm`).

## 6. Usage

Environ 1 M jetons (estimation), en deux séances (limite d'usage atteinte une fois). Dominé par les
essais de formes de `netinfus_load` et les diffs du module ntInf.
