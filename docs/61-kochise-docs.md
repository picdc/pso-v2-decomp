# 61 — Documentation et bibliothèques du dépôt Kochise, îlots SHC (phase 13)

_2026-10-18. Sous-agent de la phase 13. Suite de [16](16-sdk-libraries.md), [48], [50](50-toolchain-search.md)
et [58](58-analysis-names-8.md). Rien n'a été écrit dans `symbols/` ni dans `tools/` : les
propositions sont dans `build/p13-kochise/`, à intégrer par l'agent principal._

## 0. Résumé

| Résultat | Valeur |
|---|---|
| Récupéré hors dépôt (Kochise, commit `58027aeb`) | 177 fichiers, 138 Mo : documentation R10.1 (44 PDF, 89 fichiers de formation), textes racine, exemples réseau `Sample/Net` et `Sample/Sys` |
| Correspondance exacte avec R11b et SEGA Library 2.00J dans les îlots | **0** nouvelle fonction (ni pile ACCESS ni Dricas dans ces SDK) |
| Fonctions des îlots nommées par d'autres méthodes | **91** propositions (`island-names.csv`) : 88 `probable`, 3 `speculative`, 0 `certain` |
| … dont `FUN_` des îlots remplacés | 78 (sur 799 `FUN_` des îlots, soit 9,8 %) ; 7 débuts de fonction absents de `functions.csv` ; 6 noms d'analyse remplacés |
| Variables nommées par relocation | 24 (`island-data-names.csv`) |
| Bonus, zone SDK (R11b, SL 2.00J, exact) | 140 lignes (`sdk-zone-newer-libs.csv`) : 27 `FUN_`, 103 noms CRC confirmés, 10 contradictions |
| Apports à [45](45-codegen-patterns.md) | P1.11 (nouveau, observé), P3.11 (nouveau, documenté), P6.8 (intrinsèques `__fsca`/`__fsrra`, essai) |
| Auto-contrôle (20 tirages, graine 2026) | 18 solides ; 2 faibles, ramenés à `speculative` (§7) |

## 1. Ce qui a été récupéré

### 1.1 Dépôt Kochise

- Source : <https://github.com/Kochise/dreamcast-docs>, commit `58027aeb669a80aa783a6d2cdcd2d161fd50d359`
  (le même que [16](16-sdk-libraries.md) et [50](50-toolchain-search.md)).
- Méthode : `git clone --filter=blob:none --no-checkout --sparse`, puis `git sparse-checkout set --no-cone`
  sur une liste de motifs. Rien n'a été exécuté, et aucun fichier n'est entré dans le dépôt.
- Emplacement : `../misc/kochise-dreamcast-docs/repo/` (304 Mo de `.git` partiel). Les textes
  extraits par `pdftotext` sont dans `../misc/kochise-dreamcast-docs/text/`.
- L'arbre complet compte 60 841 fichiers (`git ls-files`). L'arbre de l'API GitHub
  (`build/kochise-tree.json`) est **tronqué** : il n'en liste que 43 625.

| Partie (`SDK/EXES/INSTALL KATANA SDK/INPUT/R10.1_000518/…`) | Fichiers | Déjà présent hors dépôt ? | Pris |
|---|---:|---|---|
| `Lib/` (Mwerks, Gnu, Hitachi) | 207 | oui : `../misc/katana-sdk-r10.1/` ([16](16-sdk-libraries.md)) | non (identique) |
| `Include/` | 162 | oui : `../misc/katana-sdk-r10.1-include/` ([50](50-toolchain-search.md)) | non |
| `Doc/PDFs/*.pdf` | 44 | **non** | oui |
| `Doc/Training/Slides`, `Doc/Training/Samples` | 89 | non | oui (`.ppt`/`.pps` illisibles ici : pas de convertisseur) |
| `Doc/*.pdf`, `Doc/*.doc` | 3 | non | oui |
| `Buildver.txt` (« Built on Thu May 18 10:38:16 2000 »), `Changes.txt`, `GetStart.txt`, `Readme.txt`, `Legal.txt` | 5 | non | oui |
| `Sample/Net/Stack` (ACCESS `Connect`, `socket` ; PlanetWeb `Connect`), `Sample/Net/Modem`, `Sample/Sys`, `Sample/dc.inc` | 34 | non | oui |
| reste de `Sample/` (Kamui2, km2Demo, Movie…) ; `Utl/` (outils Windows) ; `Submit/` ; `Driver/` ; `Doc/Training/Viewers` (`.exe`) | ≈ 3 600 (≈ 880 Mo) | non | **non** : sans rapport avec les îlots, ou exécutables |
| `SDK/DOCS/` | 219 | — | 2 fichiers racine (`DCDBSysArc990907E.*`) ; `SDK/DOCS/Doc/` a **les mêmes blobs** que `R10.1_000518/Doc` |
| `INSTALL DRAGON SDK` (Windows CE), `INSTALL VISUAL 6 SDK` | — | — | hors sujet |

Les 44 PDF de R10.1, comparés à ceux de R11b (`../misc/katana-sdk-r11b/x/Documentation/PDFs/`) :
38 identiques, 5 différents (`AccessStack`, `Channels2`, `FS_UG`, `KAM2_Gde`, `KAM2_REF`), 1 propre
à R10.1 (`PlanetWebStack.pdf`). R11b ajoute de son côté NexGen (`NG_*.pdf`), GameSpy et `DreamKey`.

Empreintes sha256 des documents utilisés :

| Fichier | sha256 |
|---|---|
| `Doc/PDFs/AccessStack.pdf` (R10.1) | `cecb0ba44ffde6e00d3568ca8e944b8330ef87d089ece99525d982f93dd90c5c` |
| `Doc/PDFs/Targeting Dreamcast.pdf` (révision « 000301 rw ») | `36fab7231386555ad761aa78f5b9d1a667e42ce6c6bce9d307b6b807ea6dbd71` |
| `Doc/PDFs/C Compilers Reference.pdf` (révision 99/01/24) | `bca32d34f59eefdda272dc4bff4816b5fc6a130cbbd9859b30c442c745bd77c1` |
| `Doc/PDFs/PlanetWebStack.pdf` | `ed1e6f7da6d89e503459517cd111c905a14df31aa45ee42b0181d3e247b9e21a` |
| `Buildver.txt` | `ea2ea59c48b322487ca29f219c6769afa89d1288fe8a3657571c7a7ec2e4d17a` |

### 1.2 Autres sources relues (déjà hors dépôt)

- **Katana R11b** (`../misc/katana-sdk-r11b/x/Libraries/{Mwerks,Gnu}/`, [50](50-toolchain-search.md)) :
  jamais passé jusqu'ici par l'appariement des bibliothèques. Il contient `authent` (authentification
  DreamKey européenne `gamesauth.dream-key.com`, **pas** Dricas), `isp_info`, `transport` (GameSpy),
  `nt_UtlSet`, `NexGen` (la pile qui remplace ACCESS dans R11). Il n'a plus `ppp`, `tcp`, `dns`
  ni `socket`.
- **SEGA Library 2.00J** (`../misc/katana-sdk-2.00j/is3/429c5d0/Group6/*.elf.lib`) : Ninja2, Shinobi2,
  sg_sd2, Sofdec2, ADX… Pas de réseau. Seul apport réseau : un exemple `Group139/askdic.c` d'ACCESS
  (« AVE-Front Version 2 ASK Dictionary ROM Interface »), qui définit `ntgDicBuild = "ntDic Ver 1.00"`
  et les cinq fonctions `FAskRom_Open/Close/Read/Write/Seek` (§3.6).

## 2. Ce qui sert à quoi

| Source | Usage dans ce document |
|---|---|
| Bibliothèques R10.1 `Mwerks/*.elf.lib` (réseau : `ppp`, `tcp`, `dns`, `socket`, `mdmapi`, `dmcast`, `nt_utl`, `wave`, `modem`) | appariement des îlots : comparaison sémantique, ordre des membres, relocations (§3) |
| Bibliothèques R11b `Mwerks/` | appariement exact dans tout le texte (§3.1) ; `nt_inf2`, `isp_info`, `vsyncpro` plus récents (§3.2) |
| SEGA Library 2.00J `Group6/` | appariement exact (§3.1, surtout ADX/Sofdec et Shinobi 2.x) |
| `AccessStack.pdf` | liste des API publiques : `ntInf*` (18 fonctions), sockets BSD, commandes TCP/PPP, `ADNS_*`, `Aveppp*` (§4.1) |
| `Targeting Dreamcast.pdf`, `SH4_mwerks.h` | compilateur : niveaux, pragmas, intrinsèques → [45](45-codegen-patterns.md) P3.11 et P6.8 (§4.2) |
| `C Compilers Reference.pdf` | manuel générique de CodeWarrior (1999) : pragmas et options ; ne dit rien de propre au SH |
| `Sample/Net/Stack/Access/*` | aucune de leurs chaînes (`NUConnectTransport`, `AT&F0&D2&C1M1`…) n'est dans l'image : PSO n'a pas repris ces exemples |

## 3. Îlots tiers : appariement

Les îlots sont ceux de `symbols/source-layout.csv` : `access_ppp_tcp` 8C1F30F8–8C206350, `dricas_auth`
8C22F586–8C23A096, `shc_misc` 8C23C698–8C23CA08 et 8C23E330–8C23FC86.

### 3.1 Correspondance exacte avec des bibliothèques plus récentes

Commande, en lecture seule et sans écrire dans `symbols/` :
`python3 -I tools/match_sdk_libs.py --libs <dir> --stats --out build/p13-kochise/matches-<v>.csv`
(pour 2.00J, `<dir>` est un dossier temporaire avec `Mwerks -> Group6` et un `Gnu/` vide).

| Bibliothèques | Lignes | Identiques à `sdk-matches.csv` | Nouvelles (zone SDK) | Dans les îlots |
|---|---:|---:|---:|---:|
| R11b | 4 100 | 3 727 | 373 (31 `FUN_`) | **0** |
| SL 2.00J | 1 258 | 1 045 | 185 (19 `FUN_`) ; 28 contradictions avec R10.1 (noms d'une autre branche : `nu*` pour `nj*`, `syMemCopy*` pour `njMemCopy*`, `gdFs*` décalés d'une fonction) | **0** |

La version des modules réseau de l'image n'existe dans aucun SDK disponible (`--versions`,
`build/p13-kochise/versions-r11b.txt`) : `ntPpp`/`ntTcp` 1.05 du 17 oct. 2000, `ntDhc` 1.09,
`ntDmcn` 1.08, `ntSSL` 1.07, `ntUA` et `ntSSLWave` « 1.07PSO » (nov. 2000), `ntDic` 1.05 du **27 juin
2001** et `ntAsk` 1.07 : absents de R10.1, de R11b et de 2.00J. `ntInf` 4.03 se place entre R10.1
(2.00) et R11b (5.00).

Les nouveautés de la zone SDK sont un bonus, hors du périmètre des îlots :
`build/p13-kochise/sdk-zone-newer-libs.csv` (format `sdk-analysis-names.csv`, `certain` sauf 2 lignes).
On y trouve 103 confirmations de noms CRC (`r11.libshinobi.a._buMount` → `buMount`…), 27 `FUN_`
nommés et 10 contradictions :

| Adresse | Nom actuel | Nom exact (R11b) | Remarque |
|---|---|---|---|
| 8C23FDCC | `boot_sg_dpldr` | `ntLDBrowser` | `nt_utl` R11b, membre `sg_dpldr.obj` (56 o., section entière) |
| 8C363F66 | `mwRnv2LoadTexYuv420` | `mwRnv2LoadTex` | `mwRnv2LoadTexYuv420` est en 8C363EA8 (nom CRC confirmé) |
| 8C36494C | `cvfs_call_err` | `cvFsError` | `sg_mw` R11b |
| 8C379C56 / 8C379C60 / 8C379C6A | `malloc9` ×3 | `syMalloc` / `malloc` / `syMalloc_default_malloc` | `malloc9` est un nom voulu du projet (`map_object.h`) : à trancher |
| 8C379D24 / 8C379D2E / 8C379D38 | `free9` ×3 | `syFree` / `free` / `syMalloc_default_free` | idem |
| 8C3E8198 | `__dt__23CommonMemoryInformationFv_wrap` | `__end_dteapi_cc_f` | `modem` R11b |

Les talons de 4 à 6 octets (`mwGsc*`, `mwPly*` contre `mpa*`) sont écartés : ils sont ambigus, comme
l'avait déjà noté [16](16-sdk-libraries.md). `kmiMemCopy8` et `kmiMemCopy4` (8C38F3F6, 8C38F40E) sont
exacts en R11b, mais le même nom est déjà porté en 8C3C2EA0 et 8C3C2EBE : ces deux lignes sont
laissées en `probable`, à départager.

### 3.2 Comparaison sémantique (instruction par instruction)

L'appariement exact échoue sur les îlots parce que leurs builds sont plus récents. Souvent, une
fonction inchangée ne diffère que par un déplacement PC-relatif ([45](45-codegen-patterns.md) P1.11).
Le script `build/p13-kochise/scripts/semantic.py` compare donc instruction par instruction :

- `mov.l`/`mov.w @(disp,pc)` : la **valeur du littéral** doit être égale ; si le littéral de la
  bibliothèque porte une relocation, la valeur de l'image est notée pour le contrôle de cohérence ;
- `bra`/`bsr`/`bt`/`bf`/`mova` : une cible interne à la fonction doit avoir le même décalage ; une
  cible externe est notée ;
- tous les autres mots doivent être égaux, sauf les octets sous relocation.

On compare à chaque début de `functions.csv` des îlots, puis à **chaque adresse paire** (pour trouver
les fonctions qui manquent à `functions.csv`). Bibliothèques : R10.1 et R11b `Mwerks`, sauf les
grosses bibliothèques graphiques.

- Validation : les **180** correspondances exactes déjà connues des îlots sont retrouvées, sans
  aucun désaccord.
- Nouvelles places uniques : 42 fonctions. Il faut une seule place et un seul nom (le code identique
  sous plusieurs noms est rejeté : `AvetcpClose`/`tcp_close`/`udp_close` en 8C1FAA96,
  `vsGetTickCount` parmi 8 talons). Quand le membre a déjà des voisins placés, la place doit être
  encadrée par eux, dans l'ordre du membre. Sans voisins placés, il faut au moins 24 octets de code.
- Deux noms de plus, par ordre serré : `AvepppTerminate` (6 octets, entre `AvepppInitialize` et
  `AvepppSetDisconnectScript`) et `wait_done` (R10.1 `nt_inf.obj`, que R11b renomme `_ntInfWaitDone`).

### 3.3 Ordre des membres : trous et alignement

- **Trous** (`gapfill.py`) : entre deux fonctions placées d'un même membre, si l'image a autant de
  fonctions que la bibliothèque, on les apparie dans l'ordre. On ne garde un couple que si son
  squelette d'opcodes est similaire à au moins 0,8 et que le rapport des tailles est entre 0,7 et 1,4.
  Résultat : 6 noms (`mdmRead`, `mdmSetCommState`, `mdmSetCommState2`, `mdmPurgeRxBuffer`, `AvepppOpen`,
  `DPD_reset_interface`).
- **Alignement global** (`align.py`, Needleman-Wunsch sur le squelette) pour chacun des 35 membres
  qui ont une ancre dans les îlots : 227 ancres déjà nommées retrouvées, **0 désaccord**. On en tire
  11 noms de score ≥ 0,8 (`AvepppInitialize2` 0,97, `waveMail_atotime_substring` 0,99,
  `ntInfGetNetworkInfo` 1,00, `mdmRx/TxAvail/FreeSize`…) et 5 noms par ordre seul (talons de 8 octets
  de `vsyncpro.obj`, paire `waveMail_euc_first/second_byte`).
- **Statiques de `md5c.c`** : la section `MD5Final` de R10.1 (3 034 octets) est exacte en 8C1FCA1C.
  Elle contient, sans symboles, les statiques du source RFC 1321 dans leur ordre : `MD5Transform`
  (8C1FCA84, avec le pool des 64 constantes), `Encode`, `Decode`, `MD5_memcpy` (boucle `mov.b @r5`),
  `MD5_memset` (boucle `mov.b r5,@r4`).
- L'alignement sur `nt_inf2.obj` de R11b ne donne presque rien de sûr (4 couples ≥ 0,75 sur 32) :
  l'`ntInf` 4.03 de l'image est trop éloigné de 5.00.

### 3.4 Noms tirés des relocations

Une fonction placée (exacte, ou sémantique à l'instruction près) a des littéraux `R_SH_DIR32` vers
des symboles nommés. La valeur de l'image donne donc **l'adresse liée** de ces symboles
(`relocnames.py`, `build/p13-kochise/reloc-targets.csv`). Résultat : 94 cibles confirment un nom
existant, 55 en donnent un nouveau, et 3 désignent une **autre copie** que celle déjà nommée.

- **Aiguillage `mdm*`** : la pile PPP appelle `_mdmInit` = 8C205F4C, `_mdmOpen` = 8C205F72,
  `_mdmClose` = 8C20618E, etc. Ces fonctions de 8C205E94..8C2061B2 choisissent entre **deux
  implémentations** par une table de littéraux (8C206034..8C206080) :
  - A, en 8C2047FC.., est le code R10.1 `mdmAPI_` (`mdmInit` 8C20486C est déjà nommé exactement) ;
  - B, en 8C205074.., n'est pas nommée (modem externe ? LAN ?).

  Les noms exacts de `sdk-matches.csv` sur A sont justes pour le **code**, mais dans ce build les
  **symboles** liés sous ces noms sont ceux de l'aiguillage. Pour ne pas créer de doublons, les
  propositions gardent le nom nu sur A et suffixent l'aiguillage par son adresse quand il y a conflit
  (`mdmInit_8C205F4C`, `mdmOpen_8C205F72`, `mdmRead_8C205FA8`, `mdmGetCommState2_8C2060F6`,
  `mdmClose_8C20618E`, `mdmRxAvailSize_8C205E94`, `mdmTxFreeSize_8C205F1E`). **À décider** :
  inverser (noms nus sur l'aiguillage, suffixe `_A` ou `_int` sur A) serait plus fidèle au lien.
- **PPP** : `ppp_open_sub` 8C1FF410, `ppp_close_sub` 8C1FF82C, `PP_timerproc` 8C204660 (statiques,
  absents des tables de symboles exportés) ; `PP_ComTerminate` confirmé par `PP_OS_Terminate`.
- **dmcast** : `vsWaitVSync` 8C23C8CE, `vsStartPppDaemon` 8C23C90A, `vsPausePppDaemon` 8C23C95E,
  `vsGetTickCount` 8C23C9EE.
- **Hors îlots** : `scif_init`/`scif_open`/`scif_putq` (8C23C08C, 8C23C114, 8C23C208, appelés par
  `dbInit`/`dbPrint` exacts de `dmcast`) remplacent `db_serial_*` ; `free` 8C379D2E (`free9`).
  `scif_*` est le membre `sh4scif_.obj` de `dmcast` (non exact : autre build). **Piste** : l'îlot
  `shc_misc` devrait commencer avant 8C23C08C.
- **Variables** (24, `build/p13-kochise/island-data-names.csv`) : `PP_ppp_str` 8C50B088 (13 renvois),
  `PP_TaskCount`, `PPP_OpenRequest`/`CloseRequest`/`Executing` (8C337EA8..8C337F54),
  `PP_MdmExt{Tx,Rx}Buf{Ptr,Size}` 8C515260..8C51526C, `mdmDTE*` et `mdmDdal*` 8C515360..8C515394,
  `dbDebug` 8C345EC0, `store_login_script3`. Écartés : `mdmDTEDEV_SETEVENT(_MASK)`, qui ont deux
  valeurs (accès par octet à symbole+3).

### 3.5 Bilan par îlot

| Îlot | Fonctions (`functions.csv`) | `FUN_` avant | Proposées | dont `FUN_` remplacés | Méthodes |
|---|---:|---:|---:|---:|---|
| PPP/TCP d'ACCESS 8C1F30F8–8C206350 | 639 | 444 | 54 | 48 + 4 nouveaux débuts (+ 2 noms d'analyse) | sémantique 25, relocation 12, trou/alignement 12, `md5c.c` 5 |
| Dricas 8C22F586–8C23A096 | 291 | 282 | 15 | 14 + 1 nouveau début | sémantique 9, alignement/ordre 6 (`waveMail_*`) |
| `shc_misc` 8C23C698–8C23CA08 | 16 | 11 | 10 | 8 + 2 talons nouveaux | sémantique 3, relocation 4, ordre 3 |
| `shc_misc` 8C23E330–8C23FC86 | 62 | 62 | 8 | 8 | sémantique 7 (`nt_inf`, `isp_info`), alignement 1 |
| hors îlots | — | — | 4 | 0 (4 noms d'analyse) | relocation (`scif_*`, `free`) |
| **Total** | | **799** | **91** | **78** | |

Confiance : **aucune ligne `certain`**. La règle (« à l'octet, relocations cohérentes ») n'est tenue
que par 3 fonctions de moins de 16 octets (`AvepppInitialize`, `waveMail_iswhite`, `mdmRxAvailSize`),
trop courtes pour être uniques. Tout le reste est `probable`, avec la méthode dans la note ; 3 lignes
sont `speculative` (§7).

### 3.6 Ce qui reste et pourquoi

- **8C1F30F8–8C1F6FC8** (≈ 16 Ko, environ 200 `FUN_`) : conversion kana-kanji `ntAsk` 1.07 et
  dictionnaire `ntDic` 1.05 (juin 2001). C'est le moteur « AVE-Front ASK » d'ACCESS. Aucune
  bibliothèque n'existe dans les SDK disponibles. Les 30 octets × ~20 enveloppes de 8C1F5820..8C1F5AF6
  appelées par `ime_*` ([58](58-analysis-names-8.md)) sont l'API publique de ce moteur. L'exemple
  2.00J `askdic.c` nomme seulement l'interface ROM : `FAskRom_Open` (renvoie 1), `FAskRom_Close`
  (renvoie 0), `FAskRom_Read` (copie depuis `gAskRom.offset`), `FAskRom_Write` (renvoie −1) et
  `FAskRom_Seek` (`switch` SEEK_SET/CUR/END). On peut les chercher par leur forme, mais elles sont
  compilées par SHC, donc sans preuve possible avec mwshc.
- **Reste de PPP/TCP** : modules `ntPpp`/`ntTcp` d'octobre 2000 réécrits (LCP/IPCP/PAP/CHAP, gestion
  du modem `ntDmcn`, DHCP `ntDhc`). Le code de R10.1 n'y ressemble plus assez (squelette < 0,8).
- **Dricas** (8C22F586–8C23A096) : `ntSSL` 1.07, `ntSSLWave` et `ntUA` « 1.07PSO ». Seuls les
  utilitaires `waveMail_*` (copie de `wave.elf.lib`) et une seconde copie de l'API `Avetcp*`
  (8C2380EE..8C238138, `AvetcpAbort`/`AvetcpStat` reconnus) s'y apparient. Le reste (SSL, MD5 de
  `ngMD5Init` ressemblant, UA) n'a pas de bibliothèque de référence.

## 4. Documentation

### 4.1 `AccessStack.pdf` (API réseau)

Le PDF regroupe plusieurs manuels d'ACCESS. Ce qui sert à nommer :

- **Network Information** (`ntInf*`) : `ntInfInit`, `ntInfExit`, `ntInfGetNetworkInfo`,
  `ntInfIsNetworkInfo`, `ntInfGetNetworkAccessInfo`, `ntInfGetFlag`, `ntInfGetLoginId`,
  `ntInfGetLoginPasswd`, `ntInfGetAccessPointNumber`, `ntInfGetDnsServerAddress`,
  `ntInfGetMailAddress`, `ntInfGetMailServer`, `ntInfGetPopServer`, `ntInfGetPopId`,
  `ntInfGetPopPasswd`, `ntInfGetProxyServer`, `ntInfGetProxyPortNum`. Les structures sont
  `NetworkInfo { flag; isp_info1; isp_info2; reserve }` et `NetworkAccessInfo { magic, loginId,
  loginPasswd, accessPointNumber, dnsServerAddress1/2, mailAddress, mailServer, popServer, popId,
  popPasswd, proxyServer, proxyPortNum, reserve }`, plus les bits de `flag` (`ISP_USE1/2`,
  `DIAL_TONE/PULSE`, `PULSE_US_10`…, `SPEAKER_VOL_L0..3`). `isp_config_load*` (8C23E580..8C23F3E4,
  [58](58-analysis-names-8.md)) les lit. Les champs déjà proposés dans `symbols/` ne sont pas
  modifiés ici.
- **Pile TCP/IP** : sockets BSD (`socket`, `bind`, `connect`, `listen`, `accept`, `send`, `recv`,
  `sendto`, `recvfrom`, `select`, `shutdown`, `getsockopt`/`setsockopt`, `getpeername`/`getsockname`,
  `sock_close`/`sock_read`/`sock_write`, `htonl`…), commandes du dispatcher (`TCP_OPEN`, `TCP_POPEN`,
  `TCP_SEND(_F)`, `TCP_RECEIVE`, `TCP_CLOSE`, `TCP_ABORT`, `TCP_SHUTDOWN`, `TCP_STAT`, `TCP_CANCEL`,
  `TCP_GETADDR`, `UDP_*`, `ROUTE_*`, `IFCONFIG`, `IFDOWN`, `SETASR`, `PPP_*`) → les `DSP_Call*` de
  `tcp.elf.lib` ; `ADNS_Initialize`/`Finalize`/`GetTicket`/`ReleaseTicket`/`LookUp`/`GetTicketInfo`
  (exacts en 8C1FBEEC..) ; `AvepppOpen`, `AvepppGetStatus`, `AvepppSetDns`/`GetDns`, structures
  `AvepppOpenParam`/`SerialParam`/`TelephoneParam`/`ConnectionParam`, états `AvepppConnect*` et
  erreurs `AvepppError*`.
- `PlanetWebStack.pdf` : `InitializeNetwork`, `ConnectToNetwork`, `DisconnectFromNetwork`,
  `NetworkIdle`, `NetworkAdmState`/`ActualState`, `net_close`/`net_fcntl`. Rien de PlanetWeb n'est
  lié dans PSO (aucune correspondance, [16](16-sdk-libraries.md)).

Les manuels Ninja, Shinobi, son, GD et BUP couvrent des API déjà nommées par la correspondance
exacte de la zone SDK ([16](16-sdk-libraries.md)) et par les prototypes ([56](56-proof-feedback-2.md)).
Ils n'apportent rien de neuf aux îlots. Aucun manuel Dricas n'existe dans ces SDK (`DreamKey.pdf`
de R11b décrit le navigateur européen).

### 4.2 Compilateur (vers [45](45-codegen-patterns.md))

- `Targeting Dreamcast.pdf` (Metrowerks, rév. 000301). Les faits courts sont reportés en P3.11 :
  - contenu des niveaux 1 à 4 ;
  - déroulage par 2 aux niveaux 3 et 4 (`opt_unroll_loops`) ;
  - pragmas **refusés** pour Dreamcast, dont `peephole` et `scheduling` : cela explique l'absence
    d'effet notée au §9 ;
  - `double` = `float` ;
  - option « Make Strings Read Only » ;
  - ABI Hitachi ;
  - assembleur en ligne et intrinsèques ;
  - ligne `mwccshx … -O4,p`.
- `SH4_mwerks.h` (R10.1) : `fsca` et `fsrra` sont des macros vers les intrinsèques `__fsca` et
  `__fsrra`. Un essai avec `tools/mwshc.sh` (`-O4`) reproduit la forme
  `lds r4,fpul ; fsca fpul,dr0 ; fmov.s fr0/fr1` vue en 8C0C3A7C (P6.8 complété).
- `C Compilers Reference.pdf` est le manuel générique de CodeWarrior. Ses rubriques « Pool Strings »,
  « Reusing Strings », « Inlining » et « Pragmas » recoupent ce que [45] tient déjà de `mwshc -help all` ;
  aucun fait nouveau n'y est propre au SH.
- Transparents `Metrowerks.pps` et `SH-CProgTech.pps` : format PowerPoint 97, non lus (pas de
  convertisseur installé ; aucun exécutable lancé).

## 5. Propositions à intégrer (agent principal)

1. `build/p13-kochise/island-names.csv` (91 lignes, format `sdk-analysis-names.csv`, provenance
   `sdk-analysis`) vers `symbols/sdk-analysis-names.csv`, après une passe `tools/function_bounds.py`
   pour les 7 débuts absents de `functions.csv` : 8C1FDCD2, 8C2043DE, 8C20474E, 8C20475C,
   8C238FDA, 8C23C912, 8C23C922.
2. Décider le sens des noms `mdm*` (aiguillage contre implémentation A, §3.4), puis renommer en
   conséquence les 9 lignes exactes de `sdk-matches.csv` sur A, si on inverse.
3. `build/p13-kochise/sdk-zone-newer-libs.csv` (140 lignes) : les confirmations CRC et les 27 `FUN_`
   sont sûrs. Les 10 contradictions sont à relire, en particulier `malloc9`/`free9` (nom voulu du
   projet) et `boot_sg_dpldr` → `ntLDBrowser`.
4. `build/p13-kochise/island-data-names.csv` (24 variables) vers `symbols/globals.csv`.
5. `symbols/source-layout.csv` : étendre `shc_misc_8C23C698` vers le bas pour inclure `sh4scif_`
   (8C23C08C..) après vérification des indices SHC ([45] P1.1). L'aiguillage `mdm*` et les deux
   implémentations sont bien dans `access_ppp_tcp` : rien à changer.
6. Commentaires : `AccessStack.pdf` donne les structures `NetworkInfo`/`NetworkAccessInfo`, à
   confronter aux champs de `isp_config_*`.

## 6. Impasses

- **Aucune bibliothèque ACCESS ni Dricas** plus récente que R10.1 n'est disponible (Kochise : R10.1
  seulement ; R11b : NexGen à la place d'ACCESS ; 2.00J : pas de réseau). Les `FUN_` restants des
  îlots ne seront nommés que par lecture (SHC : pas de recompilation possible avec mwshc).
- `authent.lib` de R11b est l'authentification DreamKey européenne : aucun rapport avec Dricas.
- `ngMD5Init` (NexGen) se rapproche de 8C233550 (Dricas) : c'est l'initialisation MD5 standard,
  commune à toutes les implémentations, donc pas un nom sûr. Écarté.
- `ntInfGetNetworkInfo` a le même code en 8C23EBBA et en 8C23EBF8. Le premier est retenu par l'ordre ;
  le second est une fonction plus récente, sans nom.
- Transparents `.ppt`/`.pps` et manuels `.doc` non lus.
- Les exemples réseau du SDK (`netUtl.c`…) ne sont pas dans PSO.

## 7. Auto-contrôle (20 tirages, graine 2026)

`random.Random(2026).sample(island-names.csv, 20)`, script `build/p13-kochise/scripts/selfcheck.py`,
sortie `build/p13-kochise/selfcheck-2026.txt`. Pour chaque tirage, on recompare la fonction de la
bibliothèque à l'image : mots différents, squelette d'opcodes, comparaison sémantique. Pour un nom
tiré d'une relocation, on recherche le littéral dans les fonctions qui y renvoient.

| Adresse | Nom | Méthode | Contrôle |
|---|---|---|---|
| 8C1FCA84 | `MD5Transform` | ordre du source | statique sans symbole ; section `MD5Final` exacte |
| 8C1FDC68 | `DPD_reset_interface` | trou | 35/44 mots différents, squelette 0,80 : **faible** |
| 8C1FDD62 | `DPD_get_rcv_mode` | sémantique | 1/22 mot différent, sémantique OK |
| 8C1FE4A0 | `PP_ComLineSence` | sémantique | 3/27, OK |
| 8C204660 | `PP_timerproc` | relocation | littéral trouvé dans 3 des 4 fonctions qui y renvoient (le 4ᵉ est hors de la fenêtre du contrôle) |
| 8C20473A | `PP_TimerDriverInitialize` | sémantique | 3/10, OK |
| 8C2048D4 | `mdmOpen` (implémentation A) | sémantique | 1/140, OK |
| 8C2061B2 | `mdmFinish` | relocation | littéral dans `PP_ComTerminate` |
| 8C238938 | `waveMail_isxdigit` | sémantique | 2/27, OK |
| 8C238FAA | `waveMail_euc_first_byte` | ordre | 2/11, OK (même code que `second`) |
| 8C238FDA | `waveMail_kanji_first_byte` | sémantique | 1/8, OK |
| 8C2397FC | `waveMail_strcmp_nocase` | alignement | 31/44, squelette 0,77 : **faible** |
| 8C23C114 | `scif_open` | relocation | littéral dans `dbInit` |
| 8C23C208 | `scif_putq` | relocation | littéral dans `dbPrint` |
| 8C23C8BC | `vsFinishVSyncProc` | sémantique | 4/9, OK |
| 8C23C90A | `vsStartPppDaemon` | relocation | littéral dans `PP_OS_Initialize` |
| 8C23C912 | `vsStopPppDaemon` | ordre (+8) | 1/4, OK |
| 8C23C922 | `vsStopTcpipDaemon` | ordre (+24) | 1/4, OK |
| 8C23C95E | `vsPausePppDaemon` | relocation | littéraux dans `PP_OS_WaitMs` et `PP_OS_Yield` |
| 8C23E3CC | `ntInfUSGetNetInfUS` | sémantique | 4/28, OK |

Verdict : **18/20 solides**. Les 2 faibles viennent du rapprochement par trou ou par alignement avec
un squelette inférieur à 0,85 : ils sont ramenés à `speculative`, de même que `waveMail_format_int`
(0,82). Les méthodes sémantique et relocation ne présentent aucun écart.

## 8. Reproduction

Les scripts sont copiés dans `build/p13-kochise/scripts/` (hors `tools/`, qu'il ne fallait pas
toucher). Ils lisent `../misc/katana-sdk-r10.1`, `../misc/katana-sdk-r11b` et `build/baserom.bin`.
Lancer avec `python3 -I`, depuis le dépôt, dans cet ordre :

1. `semantic.py`, avec `ALLPOS=1` pour balayer toutes les adresses paires ;
2. `final.py` ;
3. `gapfill.py` et `pairratio.py` ;
4. `align.py` (un membre à la fois) ;
5. `relocnames.py` ;
6. `selfcheck.py`.

Certaines étapes d'intégration (ajouts ciblés, renommages en `_ADDR`) ont été faites par de courts
scripts en ligne. Elles sont décrites aux §3.3 et §3.4.
