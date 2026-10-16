# 16 — Bibliothèques du Katana SDK : correspondances exactes (phase 4, chantier 1)

_2026-10-16. Tâches T002 à T005 de `specs/003-sdk-classes-sources/tasks.md` (US1, FR-005,
SC-001). Agent `p4-1`._

Les fonctions de la zone SDK (`8C34D000–8C420000`) et des îlots SHC du texte du jeu sont
nommées par **comparaison octet par octet** avec les fonctions des bibliothèques du Katana SDK
R10.1. Seuls les octets couverts par une relocation sont masqués. Une fonction n'est nommée que
si sa place dans l'image est **unique** : chaque nom de `symbols/sdk-matches.csv` est donc
`certain`, avec la provenance `sdk-exact`.

## Résultat

| Mesure | Avant | Après (copie `build/ghidra-p4-1`) |
|---|---|---|
| Fonctions nommées de la zone SDK | 1 272 / 3 501 (36,3 %) | **3 931 / 4 608 (85,3 %)** |
| … dont fonctions qui existaient déjà avant | 1 272 / 3 501 | **2 825 / 3 501 (80,7 %)** |
| Fonctions nommées, tout le programme | 7 791 / 16 956 (45,9 %) | **10 623 / 18 088 (58,7 %)** |
| Fonctions du programme | 16 956 | 18 088 (+1 132, dont 1 129 créées explicitement par le script ; aucune perdue) |

L'objectif SC-001 (au moins 70 % de la zone SDK) est atteint, que l'on compte sur les
fonctions d'origine ou sur les fonctions après création. Toutes les nouvelles entrées sont
`certain`. Les chiffres viennent de `ExportFunctions.java` avant et après application (cf.
« Commandes »). `symbols/functions.csv` n'a pas été réécrit : c'est à l'agent principal de le
faire en reconstruisant.

`symbols/sdk-matches.csv` contient **4 056** correspondances : 3 787 dans la zone SDK et 269
dans le texte du jeu (îlots SHC : libc Hitachi, PPP, modem, DNS, wave, dmcast).

## Provenance des bibliothèques

- Dépôt public `Kochise/dreamcast-docs`, commit `58027aeb669a80aa783a6d2cdcd2d161fd50d359`,
  dossier `SDK/EXES/INSTALL KATANA SDK/INPUT/R10.1_000518/Lib/` (Katana SDK **R10.1**, mai
  2000). La liste vient de l'API GitHub (`git/trees/<commit>?recursive=1`, copie locale
  `build/kochise-tree.json`).
- **207 fichiers, 23 109 534 octets** : `Lib/Mwerks/` (69 fichiers, variante CodeWarrior),
  `Lib/Gnu/` (69 fichiers `.a`/`.obj` ELF) et `Lib/` (69 fichiers Hitachi SYSROF).
- Rangés **hors dépôt** dans `../misc/katana-sdk-r10.1/{Mwerks,Gnu,Hitachi}/`. Ce sont des
  binaires de SEGA : ils servent à une analyse locale, ne sont ni versionnés ni redistribués. Ce
  sont des données (archives d'objets), rien ne les exécute. Python les lit avec `python3 -I`,
  lancé depuis le dépôt.
- Chaque fichier a été vérifié contre le sha1 de blob git donné par l'API, puis son **sha256**
  a été calculé. La liste complète (sha256, taille, chemin) est dans
  `tools/fetch_katana_libs.py`, qui télécharge et vérifie les fichiers (`--check` vérifie sans
  rien télécharger).

sha256 des bibliothèques qui ont fourni des correspondances (variante `Mwerks`) :

| Fichier | Taille | sha256 |
|---|---:|---|
| `cri_adxs.elf.lib` | 113 680 | `92c0828c3dee951b1ecd800c0668241bbc9aac187cbcd49e648b9a1f0cb3274b` |
| `dmcast.elf.lib` | 10 554 | `2a3025f6d576eb04f10b074907bf2cb23ee97dd73f49c7f86ca29a31d24d0ab8` |
| `dns.elf.lib` | 3 348 | `d2f575e3f95426fcc55c76d957bb6168a9f2184a26052990c02de60da26cc473` |
| `kamui2.elf.lib` | 401 879 | `5dd06ed44df70677f759f075e4f985f590fe08bbaba72ca5f9340952b1683ea5` |
| `mdmapi.elf.lib` | 42 108 | `5fe0fe35598c375894acd3aa00d30404eb4eb3bee5cf0a3198980c80bb10dd55` |
| `modem.elf.lib` | 350 248 | `9ef4e0f1321e396d47eb59d2b04b347edc5025db5aec3cdd87c83e9da8fa9f63` |
| `ninja.elf.lib` | 2 159 596 | `f79192150aaed2898fafe1f2d4969736defe32104f50daca0756002e44d9858c` |
| `ppp.elf.lib` | 80 224 | `add9b5f3d77a7cd3da18c0329f821997cb919479711ef83d57fd9db35859519f` |
| `sg_mw.elf.lib` | 115 148 | `cbc6f6dc909cdb7232087df0ac040c8b57ac8cbd83485a45a8b7c1751ab02c81` |
| `sg_sd.elf.lib` | 288 586 | `e8078fd28dc99a0b2e868a960ed64f4ea6e20c252b2d140e0fcb35274b8ef311` |
| `sh4nlfzn.elf.lib` | 403 794 | `82d31f72918f3ae892cc93106b714aad7774c6ed94de89572d8b7dbf2eeb4973` |
| `shinobi.elf.lib` | 247 259 | `261342bfdc95b764df27fa3ab7c3e25620b3cd6dda9b73564caff5f3d53a878d` |
| `sofdec.elf.lib` | 378 008 | `59285d84618fdfc5f9a09e0aa19b46e5346a60aab77a52081749aacb5258af94` |
| `sofdecfx.elf.lib` | 382 290 | `7f3b3607f69f24ae358af01ed98b31ec7ca7c72136ef73f5060d5a21b419b5c3` |
| `strt2.obj.elf` | 1 812 | `2bb0ae9aecf6aadff1e4786c5d6303b6c7befcc544bf0b152085f82085ea4aa8` |
| `tcp.elf.lib` | 92 374 | `88a01a997de589d04874a621edb5cb66a187866224d5c33c24491bb7377bfbda` |
| `wave.elf.lib` | 9 508 | `8e33f07e2308746ef0d7810195b175b5c03131df990794a83fef7df1dec31939` |

## Méthode (`tools/match_sdk_libs.py`)

1. **Lecture.** Chaque archive `ar` est lue avec le lecteur de `tools/mw_compare.py`
   (`ar_members`). Les noms de membres sont tronqués à 16 caractères et parfois répétés : le
   N-ième doublon s'appelle `nom#N`. Chaque membre ELF est découpé par section exécutable
   (`PSG` pour le code SHC). Une fonction va de son symbole au symbole suivant de la section,
   ou à la fin de la section : code, literal pool et remplissage compris. Les symboles retenus
   sont les `STT_FUNC` et les étiquettes globales `NOTYPE` de l'assembleur écrit à la main
   (Ninja, Shinobi `sycache`, `syintisr`…). Les relocations, toutes `R_SH_DIR32`, masquent
   4 octets chacune. Quand deux symboles partagent un offset (alias, par exemple
   `syExtIntDeleteHandler` et `syExIntDeleteHandler`), le premier de la table des symboles
   donne le nom et les autres sont notés `aliases …`.
2. **Recherche.** La recherche porte sur `8C000000–8C26C140` (zone système et texte du jeu,
   îlots compris) et sur `8C34D000–8C420000` (zone SDK), aux adresses paires. Une aiguille
   (la plus longue plage non masquée, 64 octets au plus) est cherchée avec `bytes.find`, puis
   chaque candidat est vérifié sur toutes les plages non masquées.
3. **Trois façons de placer une fonction**, toutes exactes :
   - `section` (3 714 lignes) : la section entière, fonctions statiques sans symbole comprises,
     se trouve à une seule adresse, avec au moins 16 octets non masqués. Tous ses symboles
     sont alors placés, même les fonctions de 4 octets ;
   - `function` (275) : la fonction seule se trouve à une seule adresse et compte au moins 16
     octets non masqués. En dessous de ce seuil, une fonction courte se retrouverait par
     hasard ;
   - `anchored` (67) : la fonction est identique à `base + offset`, où `base` est la base
     **unique** donnée par les correspondances `function` de la même section.
4. **Fusion.** Une adresse n'est retenue que si toutes les revendications donnent le même nom,
   et si chaque (membre, symbole) n'est placé qu'à une seule adresse. La ligne indique la
   meilleure revendication : `section` d'abord, puis `mwerks` avant `gnu`, puis l'ordre
   alphabétique des bibliothèques. La note liste les autres bibliothèques identiques
   (`identical in …`, 883 lignes : ADX dans `cri_adxs`, `sofdec` et `sofdecfx`, libc dans
   `sh4nlfzn` et `sh4nlfzz`, middleware dans les quatre `sg_mw*`…).
5. **Confrontation aux noms CRC** (`rNN.libXXX.a._sym` de dc-re-ghidra dans
   `symbols/functions.csv`) et aux autres noms (`--stats`).

La sortie est déterministe : deux exécutions donnent un fichier identique (vérifié avec `cmp`).
Elle prend environ 18 s.

### Variantes

Les 3 481 sections exécutables de `Mwerks/` et de `Gnu/` sont **identiques octet pour octet**,
masques compris (même multiensemble). Le code du SDK est donc le même code SHC, livré dans deux
conteneurs ELF. Les deux variantes donnent les mêmes statistiques. La colonne `variant` vaut
toujours `mwerks`, et la note dit `also gnu`. La variante Hitachi `Lib/*.lib` (SYSROF) n'est
pas lue : c'est la même compilation dans un troisième conteneur, et son format n'apporterait
rien de plus.

| Variante | Membres | Fonctions | `section` | `function` | `anchored` | Sections exactes | Sections absentes | Sections multiples | Sections à bases divergentes | Fonctions ambiguës |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| mwerks | 3 586 | 14 369 | 4 742 | 579 | 136 | 915 | 2 374 | 175 | 29 | 128 |
| gnu | 3 586 | 14 369 | 4 742 | 579 | 136 | 915 | 2 374 | 175 | 29 | 128 |

(Ce sont des revendications avant fusion : une même fonction peut compter dans plusieurs
bibliothèques. « Sections absentes » compte surtout les modules **non liés** dans le jeu.)

## Couverture par bibliothèque

`placées` = fonctions de la bibliothèque placées ; `lignes SDK/jeu` = lignes du CSV dont la
meilleure revendication vient de cette bibliothèque ; `revendiquées` = lignes que cette
bibliothèque revendique aussi.

| Bibliothèque | Fonctions | Placées | Lignes SDK | Lignes jeu | Revendiquées |
|---|---:|---:|---:|---:|---:|
| `cri_adxs` | 489 | 289 | 289 | 0 | 289 |
| `dmcast` | 31 | 7 | 2 | 5 | 7 |
| `dns` | 7 | 7 | 0 | 7 | 7 |
| `kamui2` | 452 | 5 | 1 | 0 | 1 |
| `kamui2_d` | 481 | 5 | 0 | 0 | 1 |
| `mdmapi` | 29 | 16 | 0 | 16 | 16 |
| `modem` | 687 | 648 | 648 | 0 | 648 |
| `mp1a_l2` | 27 | 5 | 0 | 0 | 0 |
| `ninja` | 1 797 | 928 | 911 | 0 | 911 |
| `ppp` | 188 | 149 | 0 | 149 | 149 |
| `sg_mw` | 475 | 248 | 243 | 0 | 243 |
| `sg_mwa64` / `sg_mwk2` / `sg_mwk2a` | 476 / 475 / 476 | 161 / 217 / 130 | 0 | 0 | 156 / 212 / 125 |
| `sg_sd` | 265 | 123 | 117 | 0 | 117 |
| `sh4nlfzn` (libc Hitachi) | 725 | 94 | 0 | 86 | 86 |
| `sh4nlfzz` | 725 | 93 | 0 | 0 | 85 |
| `shinobi` | 812 | 602 | 601 | 0 | 601 |
| `sofdec` | 1 426 | 1 018 | 753 | 0 | 1 018 |
| `sofdecfx` | 1 419 | 487 | 3 | 0 | 487 |
| `strt2.obj` | 4 | 3 | 3 | 0 | 3 |
| `tcp` | 253 | 216 | 216 | 0 | 216 |
| `wave` | 51 | 6 | 0 | 6 | 6 |

Aucune correspondance : `audio64`, `cri_fsel`, `cri_fsk2`, `cri_san`, `dclan`, `duck_tm`,
`ginsu`, `kage`, `kage_utd`, `kmutil(_d)`, `netuu`, `nindows`, `nt_utl`, `pwnet(d)`, `socket`,
`sg_mwwav`, `sg_dpldr`, `sg_syDds`, `waveMail` et les objets isolés (`syscalls`, `aip`,
`sg_sec`, `sg_ini`…). Ces modules ne sont pas liés, ou bien ils sont liés dans une autre
version (voir plus bas). Sur les 4 056 lignes, 3 212 sont des fonctions (`STT_FUNC`) et 844
des étiquettes d'assembleur (`NOTYPE`, note `asm label`).

## Confrontation aux noms CRC (phase 1)

Sur les adresses retenues, en comparant aux noms de `symbols/functions.csv` :

| Zone | CRC confirmés | Contradictions | Autres noms | `FUN_` | Thunks | Fonction absente |
|---|---:|---:|---:|---:|---:|---:|
| SDK | 1 051 | 4 | 56 | 1 523 | 30 | 1 123 |
| jeu + système | 90 | 0 | 5 | 145 | 3 | 26 |

- **1 141 noms CRC confirmés** : ils deviennent certains. Le script Ghidra leur ajoute
  seulement le commentaire `[sdk-exact/certain] … (confirme le nom CRC)`.
- **4 contradictions**, que le script **n'applique pas**. Toutes viennent d'une **collision
  CRC** : dans `dc-re-ghidra/sdk-symbols.txt`, deux symboles différents ont le même CRC et la
  même taille, et la signature a pris le mauvais. Le placement par section entière tranche
  sans ambiguïté :

  | Adresse | Nom CRC | Nom exact (méthode) | CRC commun |
  |---|---|---|---|
  | `8C363BBA` | `_mwMvfUngetFreeFrm` | `mwMvfRelDispFrm` (`section`, `sg_mw` `rnv2mvf.obj`) | `0xee4720ce@36` |
  | `8C367E5C` | `_sflib_SetErrSub` | `mpslib_SetErrSub` (`section`, `sofdec` `mps_lib.obj`) | `0xf2a371ca@32` |
  | `8C36880A` | `_sflib_SetErrSub` | `mpverr_SetCodeSub` (`section`, `sofdec` `mpv_err.obj`) | `0xf2a371ca@32` aussi : même nom CRC qu'en `8C367E5C` |
  | `8C3B6B98` | `_njCnkInitSimpleMultiVertex` | `njCnkInitEasyMultiVertex` (`section`, étiquette asm) | `0x75d8825d@46` |

  Recommandation à l'agent principal : remplacer ces 4 noms CRC par les noms exacts.
  `8C367E5C` et `8C36880A` portaient le **même** nom CRC, ce qui suffit à montrer l'erreur.
- Une 5ᵉ contradiction apparente, `8C386E88` (`syExIntDeleteHandler` contre
  `syExtIntDeleteHandler`), est un **alias** : les deux symboles sont au même offset dans
  `syextint_.obj`. Le nom CRC est confirmé.
- Une 6ᵉ, `8C37E9D0`, était un **thunk** : Ghidra affichait le nom de la fonction cible
  (`_mpdrv_hreset`) avec la source DEFAULT. La correspondance exacte en fait la fonction de 4
  octets `mpdrv_set_hreset`. Ce n'est pas un nom CRC propre, le thunk est donc renommé.
- **57 noms `ANALYSIS`** des phases 2 et 3 diffèrent du nom exact (4 autres étaient déjà
  identiques). Ils sont remplacés, et
  l'ancien nom part en commentaire. Ce sont des noms de wrappers (`mwRnaFinish_wrap` devient
  `ADXRNA_Finish`, `gdFsClose_wrap` devient `LSC_FsClose`, `UTY_MemsetDword_wrap` devient
  `sfmpv_InitPicAtr`), des noms structurels de vtables (`vt8C4037CC_v02` devient
  `sftim_Tc2TimeN`, `vt8C2EC9B8_v00` devient `GetTxBuffer`) et des noms voisins
  (`mwSndOpenPort` devient `mwSbOpenPort`). Plusieurs noms `*_wrap` de la phase 3 étaient donc
  inexacts. Ils s'appuyaient sur la cible appelée, alors que la fonction est une fonction SDK
  à part entière.
- Il reste **97 noms CRC sans correspondance exacte** : 24 symboles absents de R10.1 (ajouts
  postérieurs : `ADXSTMF_*`, `ADXF_LoadPartitionNw`, `cvFs*`, `gdCiGetGdfsWork`,
  `targetGetRealTimeClock`…) et 73 symboles présents mais non retenus. Pour 17 de ces
  derniers, aucun octet ne diffère à l'adresse du nom CRC. Le code y est identique, mais la
  place ou le nom n'est pas unique : code **présent deux fois** dans l'image (`memcmp` en
  `8C12BB2C` et en `8C12FB00`, `njCnkSimpleBumpLight` en `8C3A65D4` et en `8C3D0D80`,
  `sdSysHostCmdBufIsLock`, `syCacheSetForm_P2_` et `syCachePurgeAll` recopiés vers
  `8C008490`/`8C008C40`), ou code identique sous deux noms (`_stx`/`_stf`,
  `sdSndMemWriteUint8`/`Sint8`). Les 56 autres diffèrent réellement (cf. `--stats`).

## Non-correspondances expliquées

### Versions postérieures à R10.1

Le jeu est lié avec des modules **plus récents** que R10.1 (`--versions` compare les chaînes
`<module> Ver x Build:<date>` de l'image à celles des bibliothèques) : sur 65 modules signés
dans l'image, 52 existent dans R10.1, et seuls **25 ont le même build**. Exemples :

| Module | Image | R10.1 |
|---|---|---|
| Shinobi | 1.757, 31 oct. 2000 | 1.68, 2 mars 2000 |
| Ninja | 01100114, 3 juil. 2000 | 01100111, 23 févr. 2000 |
| ADXT / SFA | 5.88, 23 juin 2000 | 5.78, 7 mars 2000 |
| ADXF | 5.77, 20 juin 2000 | 5.55, 8 sept. 1999 |
| sd for DC | 2.02.08, 5 juil. 2000 | 2.02.02, 16 févr. 2000 |
| mwSfd | 2.28PSO2B, 16 avr. 2001 (build propre à PSO) | 2.28, 25 févr. 2000 |
| modem | 1.0311, 3 oct. 2000 | 1.0306, 1ᵉʳ févr. 2000 |
| ntTcp / ntPpp | 1.05, 17 oct. 2000 | 1.05, déc. 1999 / janv. 2000 |
| gdFs, syG2, syHw, syRtc, syMalloc, syDds, bu, syBt | 2000 | 1999 – début 2000 |

Absents de R10.1 : `cvFs`, `gdCi`, `dl`, `syExtChk`, `mwSfdSub`, `ntAsk`, `ntDhc`, `ntDic`,
`ntDmcn`, `ntLD`, `ntSSL`, `ntSSLWave`, `ntUA`. Les modules au même build (`syCache`,
`syInt`, `syFbr`, `pdVib`, `fmMng`, `CRI SFD`, `mwRna`, `mwSb`, `SJ`…) correspondent presque
entièrement. Les modules plus récents ne correspondent que pour leurs fonctions inchangées.
C'est le cas des 73 symboles CRC « présents mais différents » : `ADXSTM_Seek` diffère de 59
octets, `gdFsCreateHnG` de 82, `ADXF_Init` de 22 (tailles différentes).

### Autres causes

- **Code présent deux fois** (256 revendications ambiguës, non écrites) : chunk Ninja
  (`njCnkSimpleMultiLight*`, `njCnkEasyBumpLight*`), `njRoundOff`/`njRoundUp`,
  `LSC_LockCrs`, une quinzaine de fonctions `sd*` de `sg_sd`, `memcmp`, `sqrt`… Le code est
  identique aux deux adresses : la place n'est pas unique, donc pas de nom `certain`.
- **Code identique sous deux noms** (23 adresses, non écrites) : `sqrt`/`sqrtf`,
  `frexp`/`frexpf`, `modf`/`modff`, `_stf`/`_stx` (libc),
  `sdMidiSetPan`/`sdShotSetPan`, `sdMidiSetPitch`/`sdShotSetPitch`,
  `sdSndMemWriteSint8`/`Uint8`, `kmiMemCopyN`/`njTexMemCopyN`/`memcpyN`,
  `njMemCopy4`/`ufMemCopy4`, `njSetFadeColor`/`njSetFogColor`,
  `njFadeEnable`/`njFogEnable`, `njFadeDisable`/`njFogDisable`,
  `njCnkEasyVlist`/`njCnkEasyVlist2p`, ainsi que 5 talons de 6 octets (`mpaInitOvl` contre
  `mwPlyStartFrame`…). Les octets ne permettent pas de trancher. Il faudrait regarder les
  appelants, ce qui n'est pas une correspondance exacte.
- **Étiquette de données en section exécutable** : `_kmiGlobalWork` (Kamui2) est une zone de
  travail remplie de zéros, avec 35 881 places. Elle est correctement écartée.
- **Kamui2** : 5 fonctions seulement. La bibliothèque R10.1 (`kamui2 Ver 16,3,4,0`, oct. 1999)
  n'a pas de chaîne de version dans l'image. Les zones non nommées `8C3C0272–8C3C2540` qui
  entourent les fonctions Kamui reconnues sont probablement une version plus récente.
- **Mots variables** : les 49 petites plages `sdk_text_varN` de `symbols/memory-map.csv`
  changent d'un dump à l'autre (données dans le texte). Une fonction qui en recouvre une ne
  peut pas correspondre si la valeur du dump diffère de celle de la bibliothèque.

### Ce qui reste non nommé

Dans la zone SDK, après application, 677 fonctions sur 4 608 restent `FUN_`. Elles forment
surtout des blocs qui ont un nom de module : ADX/LSC en `8C35D2B2–8C35F966` (ADXT 5.88),
Shinobi `gdFs`/`bu`/`syHw` en `8C3751EA–8C375B06` et `8C3838CC–8C384408`, Kamui2 en
`8C3C0272–8C3C2540`, TCP/réseau en `8C3DCB88–8C3DF7DA` (modules `nt*` absents de R10.1),
modem en `8C3FA01A–8C3FAF3C` et `8C407AF6–8C408E08`. Un SDK plus récent (R11, ou les
bibliothèques livrées avec Shinobi 1.757) les nommerait sans doute. Aucune copie n'en a été
trouvée dans `Kochise/dreamcast-docs`, qui ne contient que R10.1 (cf. research R1).

## Application dans Ghidra (`tools/ghidra/ApplySdkMatches.java`)

Ce script est nouveau. `ApplyFunctionNames.java` ne convenait pas pour trois raisons : son
format de CSV est différent, il ignore les adresses situées dans le corps d'une autre fonction
(1 123 cas ici), et il écrit des noms `ANALYSIS`.

Règles :

1. Un nom `USER_DEFINED` ou `IMPORTED` n'est **jamais** écrasé. Si c'est un nom CRC
   confirmé (directement ou par alias), on ajoute seulement le commentaire. Si c'est un nom CRC
   contredit, rien n'est renommé : une ligne `CONTRADICTION …` est affichée et un commentaire
   `(CONTRADICTION : …)` est posé.
2. Un nom `DEFAULT` (y compris un thunk) ou `ANALYSIS` est remplacé. Le nouveau nom est écrit
   en **`IMPORTED`** : il vient de la table des symboles des bibliothèques, et la règle 1 le
   protège ensuite de toute heuristique. Un ancien nom `ANALYSIS` est conservé en
   commentaire.
3. Commentaire de plateau : `[sdk-exact/certain] R10.1 mwerks <bibliothèque> <membre>;
   <note>` (idempotent).
4. Une fonction absente est créée. Si l'adresse est dans le corps d'une autre fonction, la
   fonction englobante est d'abord coupée. Si elle commence avant l'adresse, elle perd tout ce
   qui suit l'adresse (fusion par fall-through). Si elle commence après (queue partagée
   atteinte par un branchement), elle perd l'étendue prouvée `[adresse, adresse + taille)`.
   Une étiquette d'assembleur située dans une autre fonction reçoit seulement une étiquette :
   c'est un point d'entrée interne de l'assembleur Ninja (`_njCnkSimpleTextureEnv`…).

Test sur `build/ghidra-p4-1`, état final du pipeline de la phase 3. Premier passage :

```text
ApplySdkMatches: 2876 appliqués, 13 ignorés (13 coupe impossible de la fonction englobante);
4 déjà nommés, 1140 noms CRC confirmés, 5 contradictions CRC (non appliquées), 1116 fonctions
créées (23 fonctions englobantes coupées, 4 donnees undefined effacees), 18 etiquettes asm,
57 noms ANALYSIS remplacés, 4043 commentaires ajoutés
```

Les 13 cas ignorés étaient des queues partagées : la fonction englobante commence après
l'adresse. La règle de coupe a été corrigée, puis la gestion des alias a été ajoutée, et un
second passage a donné :

```text
ApplySdkMatches: 13 appliqués, 0 ignorés (); 2880 déjà nommés, 1141 noms CRC confirmés,
4 contradictions CRC (non appliquées), 13 fonctions créées (13 fonctions englobantes coupées,
0 donnees undefined effacees), 18 etiquettes asm, 0 noms ANALYSIS remplacés, 19 commentaires
ajoutés
```

Le second passage montre aussi que le script est idempotent. Bilan après les deux passages :
2 893 lignes portent le nom exact, 1 145 gardent leur nom `USER_DEFINED` (1 141 confirmés et
4 contradictions), et 18 étiquettes d'assembleur restent de simples étiquettes. Aucune
fonction n'est perdue.

Le premier passage a été fait avec une version qui traitait le thunk `8C37E9D0` comme un nom
DEFAULT. Le résultat est le même que celui de la version finale, qui l'assume explicitement.

**Intégration** (à faire par l'agent principal, `tools/rebuild.sh` n'a pas été modifié) :
ajouter `-postScript ApplySdkMatches.java "$ROOT/symbols/sdk-matches.csv"` juste après
`DreamcastRE.java` (noms CRC). Ainsi les scripts suivants (`ApplyHierarchy`,
`ApplyMethodNames`, `ApplyFunctionNames`) voient des noms `IMPORTED` et les respectent. Le
test ci-dessus a été fait en fin de pipeline. En début de pipeline, on attend les mêmes
noms, mais pas forcément les mêmes compteurs.

## Impasses

- **Variante Hitachi (SYSROF)** : non lue. Elle n'est pas nécessaire, puisque `Mwerks` et
  `Gnu` contiennent le même code à l'octet près.
- **Correspondance par fonction seule, sans seuil** : une fonction de 4 à 14 octets
  (`rts`/`mov #0,r0`…) se retrouve souvent une seule fois **par hasard**. Le seuil de
  16 octets non masqués et les placements `section`/`anchored` évitent ces faux positifs. Le
  même seuil s'applique aux sections entières. Il a retiré 2 conflits de nom produits par de
  minuscules sections uniques, `abs`/`labs` et `atoi`/`atol` (25 conflits avant, 23 après) :
  ces fonctions trop courtes ne sont plus placées du tout. Les 5 talons de 6 octets
  `mpaInitOvl`/`mwPlyStartFrame`… restent des conflits : `mp1a_l2` et `sg_mw` les revendiquent
  tous deux, et ils ne sont pas écrits.
- **Comparaison des membres Mwerks/Gnu dans l'ordre des archives** : l'ordre des membres
  diffère (`gddec_` contre `gdDec_`). Seule la comparaison par multiensemble de sections est
  valable.
- **Noms C++ (modem)** : les symboles mutilés (`_off_line_maintain__Fv`,
  `__dt__23CommonMemoryInformationFv`) sont gardés tels quels, sans le `_` de tête. Ils ne
  sont pas démanglés.

## Commandes

```sh
python3 tools/fetch_katana_libs.py            # télécharge et vérifie (sha256) dans ../misc/katana-sdk-r10.1
python3 tools/fetch_katana_libs.py --check    # vérifie seulement
python3 -I tools/match_sdk_libs.py            # -> symbols/sdk-matches.csv
python3 -I tools/match_sdk_libs.py --stats    # stats par variante/bibliothèque, CRC, ambiguïtés
python3 -I tools/match_sdk_libs.py --versions # chaînes de version image / R10.1
# application et mesure, sur une copie du projet (jamais build/ghidra en parallèle) :
/opt/ghidra/support/analyzeHeadless build/ghidra-p4-1 psov2 -process baserom.bin -noanalysis \
  -readOnly -scriptPath tools/ghidra -postScript ExportFunctions.java /tmp/before.csv
/opt/ghidra/support/analyzeHeadless build/ghidra-p4-1 psov2 -process baserom.bin -noanalysis \
  -scriptPath tools/ghidra -postScript ApplySdkMatches.java symbols/sdk-matches.csv \
  -postScript ExportFunctions.java /tmp/after.csv
```
