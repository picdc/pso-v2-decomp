# 39 — Résidu du SDK : noms par analyse et étiquettes corrigées (phase 9, US4)

_2026-10-17. Tâche T006 de `specs/008-sdk-residue-reading/tasks.md` (US4, SC-004, FR-003).
Copie Ghidra de test : `build/ghidra-p9-5`. Fichiers de travail : `build/p9-us5/`._

La phase 4 avait nommé la zone SDK (`8C34D000–8C420000`) par correspondance exacte avec les
bibliothèques du Katana SDK R10.1 ([16](16-sdk-libraries.md)). Il restait 788 fonctions `FUN_`
dans la zone (677 au moment de la phase 4, avant les créations de fonctions des phases
suivantes). Ce chantier en nomme une partie **sans nouvelle bibliothèque** (FR-003), et corrige
les étiquettes SDK fausses.

## Résultat

| Mesure (export de `build/ghidra-p9-5`) | Avant | Après |
|---|---:|---:|
| Fonctions de la zone SDK | 4 779 | 4 867 (+88 créées) |
| … nommées | 3 991 (83,5 %) | **4 358 (89,5 %)** |
| … `FUN_` (DEFAULT) | 788 | **509** |
| `FUN_` d'avant désormais nommées | — | **279** (261 `sdk-analysis` + 18 `sdk-exact` par la méthode `adjacent`) |
| Programme entier (`coverage.py`, sans `--append`) : `functions` / `named` / `named_pct` | 19 334 / 13 860 / 71,7 % | 19 422 / 14 228 / **73,3 %** |
| `named_bytes_pct` / `semantic` | 67,9 % / 11 430 | 69,1 % / 11 803 |

`symbols/sdk-analysis-names.csv` contient **390 noms** (`sdk-analysis`, `probable`) :

- **261** fonctions `FUN_` de Ghidra (objectif SC-004 : ≥ 250) ;
- **76** fonctions absentes de Ghidra (créées par `ApplyFunctionNames.java`) ;
- **53** fonctions qui portaient un nom `ANALYSIS` : 32 noms faux ou structurels remplacés
  (voir « Étiquettes corrigées ») et 21 noms identiques, dont seule la preuve change.

`tools/match_sdk_libs.py` gagne une méthode exacte (`adjacent`) : **+45 lignes** dans
`symbols/sdk-matches.csv` (4 056 → 4 101), dont 18 anciennes `FUN_` et 6 corrections de noms CRC.

## Sources utilisées (FR-003)

Rien n'a été téléchargé. Seules ces sources ont servi :

- les bibliothèques R10.1 déjà présentes dans `../misc/katana-sdk-r10.1/Mwerks/` : code,
  ordre des membres dans l'archive, ordre des symboles dans une section, relocations ;
- `../misc/dc-re-ghidra/sdk-symbols.txt` : noms, tailles et CRC32 pour r8, r10 et r11. L'ordre
  du fichier suit celui des objets, ce qui donne aussi l'ordre des fonctions de r11 ;
- l'image `build/baserom.bin` : code, literal pools, tables de pointeurs, chaînes de version et
  de debug ;
- l'export `build/decomp/*.c` et le désassembleur `sh-elf-objdump` ;
- la connaissance de l'API publique (ordre de l'interface de périphérique cvFs,
  `ADXT_SetTranspose` qui appelle `mwRnaSetPitch`…). Chaque nom repose en plus sur un indice
  mesuré dans l'image.

## Méthode

### 1. Placement exact par voisinage (`adjacent`, `tools/match_sdk_libs.py`)

Certaines sections R10.1 se retrouvent **à plusieurs adresses**. Soit le même code est lié deux
fois (les chunks Ninja `njCnkSimple*`/`njCnkEasy*`), soit deux noms ont le même code (relocations
masquées). La phase 4 ne les plaçait pas. Or l'éditeur de liens place les membres d'une archive
dans l'ordre de l'archive. Une copie est donc retenue si elle est **la seule** dont les voisins
exacts de la même bibliothèque, à 3 octets près de chaque côté, sont des membres proches dans
l'archive : au plus 16 positions, le voisin d'avant précédant le membre et celui d'après le
suivant. Le calcul se fait sur les lignes des trois premières méthodes (sans itération), et pour
la seule variante Mwerks, car l'ordre des archives Gnu diffère. La sortie reste déterministe
(deux exécutions, `cmp` identique).

Résultat : 45 lignes. Les copies `njCnkSetSimpleMultiLight*` (8C3A6750…) et
`njCnkSetEasyMultiLight*` (8C3D0EFC…) sont départagées, de même que `njCnkSimpleBumpLight`
(8C3A65D4) et `njCnkEasyBumpLight` (8C3D0D80), `LSC_LockCrs`/`LSC_UnlockCrs`, les
`sdShot*`/`sdMidi*` et `sdMemBlkSet*Prm` de `sg_sd`, les talons `MPVMDEC_*`/`MPVMMC_*`, ainsi
que `memcmp`/`_umemcmp` dans la libc du texte du jeu.

### 2. Alignement ordonné sur R10.1 (`build/p9-us5/align2.py`)

Dans chaque trou entre deux ancres (noms exacts, `IMPORTED` ou noms CRC), la liste de référence
est formée des fonctions R10.1 situées entre les deux ancres dans l'ordre plat de la
bibliothèque. Les candidats sont les débuts Ghidra du trou et les débuts plausibles qu'aucun
corps Ghidra ne couvre (`Code.plausible_start` de `name_functions.py`). Chaque couple
(référence, début) reçoit un score `difflib` sur des mots de 16 bits, calculé sur une fenêtre de
la taille de la fonction R10.1. Les mots relogés de R10.1 sont des jokers qui ne correspondent
jamais. Une programmation dynamique garde l'appariement ordonné de score total maximal (couples
≥ 0,6).

Chaque appariement est ensuite **vérifié par les cibles des relocations**. Pour chaque symbole
qu'une relocation R10.1 de la fonction vise et dont l'adresse dans l'image est connue, on
cherche cette adresse parmi les mots alignés de la fenêtre. La note rapporte « cibles des
relocations retrouvées dans l'image k/n ». Acceptation automatique : similarité ≥ 0,75 sur au
moins 10 octets, ou ≥ 0,9 sur au moins 6, et pas plus d'une cible manquante pour deux
retrouvées. Tout le reste a été relu à la main.

### 3. CRC de dc-re-ghidra à chaque début (`build/p9-us5/crcscan.py`)

`DreamcastRE.java` ne calcule le CRC32 qu'aux débuts de fonction de Ghidra, seulement au-delà
de 30 octets, et ne garde qu'un nom par CRC. Le CRC porte sur les octets bruts du code, sans le
pool. Ici, il est essayé à chaque début candidat de la zone (20 722), pour toutes les
longueurs. 87 correspondances, dont `ADXERR_Init/Finish/EntryErrFunc`, `ADXSTM_OpenFileRange`,
`ADXT_GetNumSmpl…GetFmtBps`, `ADXT_SetTimeMode`, `gdCiReqRd`, `gdCiChangeDir`, `cvFsExecServer`,
`njTexture*kmMode` et `njStartVertexTexSpriteOpaque`. Un CRC partagé par plusieurs noms n'est
jamais pris seul.

### 4. Lecture (`build/p9-us5/manual.tsv`, 212 noms et 24 rejets motivés)

Ont été relus à la main tous les talons (≤ 12 octets), tous les nouveaux débuts, tous les cas
sous les seuils et tous les noms absents de R10.1. Indices utilisés :

- **cibles de saut des talons** : un talon `mov.l/jmp/nop` vers `X` (sdk-exact) placé juste
  après `X` est `XMw` en R10.1 (`sdPstm*Mw`, `sdMemBlkServerMw`). Les cinq sauts `mwply.obj`
  visent dans l'ordre `mwMngStartFrame/EntryErrFn/ExecServer/Init/Finish`, ce qui donne
  `mwPlyStartFrame…mwPlyExitSystem`. Les huit sauts placés après `ADXT_Pause` visent
  `mwRnaSetDrctLvl…mwRnaGetPitch`, ce qui donne `ADXT_SetDrctLvl…ADXT_GetTranspose`. Les
  cibles de `njSetFogDensity`/`njSetFogTable` sont `kmSetFog*` ;
- **tables de pointeurs** : l'interface cvFs du périphérique GD (`8C40BFAC`). Les cinq entrées
  déjà connues par CRC (ExecServer, EntryErrFunc, GetFileSize, Open, ReqRd, ChangeDir) calent
  l'ordre de l'interface, d'où `gdCiClose`, `gdCiSeek` (message « gdCiSeek »), `gdCiTell`,
  `gdCiStopTr`, `gdCiGetSctLen` (rend 0x800), `gdCiGetNumTr` et `gdCiIsExistFile` ;
- **inscriptions de rappels** : `mwPlyInitSfdFx` inscrit puis `mwPlyFinishSfdFx` retire
  `mwSfdExecDecServer`, `mwSfdExecServer`, `mwSfdVsync` et `mwSfdStartFrame`. Ces deux fonctions
  appellent aussi `mwGscInit` et `mwGscFinish` ;
- **chaîne de version** : le pointeur de `syExtChk Ver 2.03` (8C40CAE0) précède immédiatement
  les variables (8C40CAE4…8C40CB00) d'un bloc de fonctions qui sondent le modem et les cartes
  réseau (signature `GAPS`). C'est le module `syExtChk`, absent de R10.1 ;
- **ordre r11** (sdk-symbols.txt) pour les fonctions postérieures à R10.1 : `ADXF_*Partition*`,
  `adxf_SetFileInfoEx`, `ADXSTMF_*`, `ADXT_GetTime`, `gdCi*`…
- **sémantique** : `syRtcMakeAgeOfMoon` (période de 0x26EE7F s, soit 29,53 jours),
  `syRtcAicaGetCount` (lecture du registre G2 0xA0710000), `ADXERR_ItoA`, `njSetFogColor`
  (appelée par `TFogCtrl_EOR` avec `njSetFogDensity` et `njSetFogTable`)…

Garde-fous : un début dans le créneau de délai d'un branchement, ou dans un literal pool, est
rejeté. Ce défaut de la DP a été trouvé 5 fois, avec par exemple un décalage de 2 octets à
8C36314E et 8C3B6056. Un nom déjà placé ailleurs est rejeté. Deux candidats pour un même nom
ou pour une même place donnent un conflit, et rien n'est nommé.

### 5. Noms descriptifs de module

Les fonctions statiques n'ont pas de symbole dans les objets R10.1 (la table de
`gdfsdir_.obj.o` ne compte que 5 fonctions globales). Un module absent de R10.1 (`syExtChk`, les
auxiliaires internes de `gdCi` et `cvFs`) n'a pas non plus de nom public connu. Ces fonctions
reçoivent un nom de forme `<module>_<rôle>` (`gdfsdir_parse_dir_record`, `cvfs_split_fname`,
`syextchk_get_device_stat`…, 30 noms), justifié par le code. Aucun nom d'API n'a été deviné.

### 6. Fusion (`tools/name_functions.py`)

`symbols/sdk-analysis-names.csv` est lu juste après `analysis-names.csv`, par la même fonction
(`source_analysis`) et avec les mêmes règles. S'y ajoutent les règles suivantes :

- une adresse de `sdk-matches.csv` (`sdk-exact`) ou déjà nommée par `analysis-names.csv` n'est
  jamais touchée ;
- un nom `USER_DEFINED` ou `IMPORTED` reste protégé (`Code.candidate`) ;
- la règle « enveloppe certaine d'une cible SDK » ne s'applique pas : un talon SDK qui saute vers
  sa cible reçoit son nom d'API, à la place du nom structurel `X_wrap` ;
- un nom structurel de case de vtable (`vt8C40BFA4_v00`…) peut être remplacé ;
- `--no-sdk-analysis` ignore le fichier, et `--sample N --per-source` échantillonne aussi
  `sdk-analysis`.

Deux exécutions donnent le même fichier : md5 `3aee5238…` deux fois avec l'`analysis-names.csv` de 2063f66, puis `56c33b77…` deux fois avec celui de c10e10c (lecteurs E et F). Les 390 noms sont retenus, sans aucun conflit avec les 3 352 noms des lecteurs. Le seul effet hors de la
zone SDK est une nouvelle enveloppe de jeu, `syCalloc_wrap` (8C011EB4).

**Point fixe** : sur la copie, passage 1 (application, export), passage 2 (seules 3 notes de
propagation changent, `sdShotSetVol`/`sdMidiSetVol` étant désormais nommées), passage 3
identique au passage 2 (`cmp`). Le point fixe est atteint en 3 passages (SC-005).

## Application dans Ghidra (`build/ghidra-p9-5`)

```text
ApplySdkMatches: 32 appliqués, 0 ignorés (); 2669 déjà nommés, 1385 noms CRC confirmés,
0 contradictions CRC (non appliquées), 12 fonctions créées ...; 6 noms CRC remplaces par
decision (sdk-crc-overrides)
ApplyFunctionNames: 370 appliqués, 27 ignorés (4 adresse dans le corps d'une autre fonction,
23 confiance speculative (commentaire seul)); 3879 déjà nommés, 76 fonctions créées,
32 noms ANALYSIS remplacés
```

Les 4 débuts situés dans le corps d'une autre fonction Ghidra ont ensuite été retirés du CSV.
Ce sont `ADXT_SetSvrFreq` 8C35D756, `ADXT_ExecErrChk` 8C35E8C8, `gdCiTell` 8C35F9B6 (atteint
par le saut final de `gdCiSeek`) et `mwRnv2GetSrf` 8C3632CC. `ApplyFunctionNames` ne coupe pas
une fonction : ces débuts relèvent de `symbols/function-bounds.csv` (hors de mon périmètre). Le
second passage n'applique plus rien (`0 appliqués`).

## Familles

Noms de `sdk-analysis-names.csv` (FUN_ / créées / anciens noms ANALYSIS) :

| Famille | FUN_ | Créées | ANALYSIS | Exemples |
|---|---:|---:|---:|---|
| ADX / LSC (ADXT 5.88, ADXF 5.77, `mwGsc`) | 71 | 28 | 13 | `ADXT_Create`, `ADXT_Destroy`, `ADXT_Stop`, `ADXT_SetOutVol`, `ADXF_LoadPartition`, `ADXF_AddPartition`, `LSC_Start`, `lsc_StatRead`, `mwGscSeekSct` |
| Sofdec (`mwSfd`/`mwPly`, build PSO2B) | 34 | 16 | 8 | `mwPlyCreateSofdec`, `mwSfdExecDecServer`, `mwPlyInitSfdFx`, `mwPlyFinishSfdFx` |
| Shinobi (`gdFs`, `syRtc`, `syG2`, `syHw`, `syMalloc`, `syCbl`, `syExtChk`, `gdfsdir`) | 52 | 12 | 0 | `syRtcGetDate`, `syRtcAicaGetCount`, `syG2Read`, `syG2Write`, `gdFsOpenRangeG` |
| cvFs / gdCi (absents de R10.1) | 23 | 6 | 14 | `gdCiClose`, `gdCiSeek`, `cvFsExecServer`, `cvfs_split_fname` |
| sg_mw (`mwRnv2`) | 20 | 5 | 3 | `mwRnv2Create`, `mwRnv2Draw`, `mwRnv2SetWndPos` |
| Son `sg_sd` | 7 | 0 | 11 | `sdPstmOpenPort(Mw)`, `sdMultiUnitDownload`, `sdPstm*Mw` |
| Réseau (`tcp`) | 24 | 1 | 0 | `OS_Vmemcpy`, `OS_ChksumBuffs`, `TCP_Rawsend`, `TCP_TimerExpire`, `pd_ftp_*` |
| Modem | 17 | 1 | 2 | `_maintain__FUc`, `_BL_Checking__FPUc`, `_target*` |
| Ninja / Kamui | 13 | 7 | 2 | `njMemCopy4`, `njSin`, `njSetFogColor`, `njCnkEasyVlist`, `kmiMemCopy8/4` |
| **Total** | **261** | **76** | **53** | |

Par méthode : 114 FUN_ et 21 créées par la DP seule, 5 et 13 par le CRC seul, 142 et 42 par la
lecture, ainsi que 53 anciens noms ANALYSIS (dont 26 relus).

Fonctions SDK signalées par les lecteurs ([29](29-analysis-names-2.md), [32](32-analysis-names-3.md)) :
`syRtcGetDate` (8C37A30A), `ADXT_Stop` (8C35D3DC), `ADXT_Destroy` (8C35D092), `ADXT_Create`
(8C35CEC0), `ADXT_SetOutVol` (8C35D73E), la famille `njCnkSetSimpleMultiLight*` (8C3A67AA…,
désormais `sdk-exact`), `njMemCopy4` (8C3958C4), `ADXERR_EntryErrFunc` (8C3592E4, que le
lecteur A soupçonnait d'être `ADXT_EntryErrFunc`) et `ADXF_LoadPartition` (8C359986) sont
confirmées et nommées. La paire 8C39EBD4/8C39EC04 reste un conflit (voir plus bas).

## Étiquettes corrigées

### Noms CRC faux (`symbols/sdk-crc-overrides.txt`, appliqués par `ApplySdkMatches.java`)

| Adresse | Nom CRC | Nom exact | Preuve |
|---|---|---|---|
| 8C3D0EFC | `njCnkSetSimpleMultiLight` | `njCnkSetEasyMultiLight` | section `njcnkeasymultili` placée par `adjacent` : suivie de `njCnkEasyMultiPolygon` (sdk-exact 8C3D1094) ; l'autre copie (8C3A6750) précède `njCnkSimpleMultiPolygon` |
| 8C3D0F1E | `njCnkSetSimpleMultiLightSwitch` | `njCnkSetEasyMultiLightSwitch` | idem |
| 8C3D0FB4 | `njCnkSetSimpleMultiLightPoint` | `njCnkSetEasyMultiLightPoint` | idem |
| 8C3D0D80 | `njCnkSimpleBumpLight` | `njCnkEasyBumpLight` | section `njcnkeasybumplig` : 2 membres après son voisin exact ; l'autre copie (8C3A65D4) est la Simple |
| 8C350AE4 | `sdSysHostCmdBufIsLock` | `sdPstmPlayMw` | appelle `sdPstmPlay` (décompilé), placée entre `sd_pstm_play` et `sd_pstm_reset_prm` |
| 8C12FB00 | `memcmp` | `_umemcmp` | 2ᵉ copie du code de `memcmp`, encadrée par les membres `_u*` de `sh4nlfzn` |

Même cause que les 4 collisions de la phase 4. Dans `dc-re-ghidra/sdk-symbols.txt`, Simple et
Easy ont le même CRC (`0x144a3a67@34`, `0x55753704@56`, `0xc960d48@50`).
`DreamcastRE.java` ne garde qu'un nom par CRC, et le CRC ne couvre pas le pool, où se trouve la
seule différence entre `sdPstmPlayMw` et `sdSysHostCmdBufIsLock`. Les 3 étiquettes soupçonnées
par les lecteurs (8C3D0EFC/0F1E/0FB4) étaient bien fausses.

### Noms ANALYSIS faux remplacés (32)

- **Noms par chaîne** (message partagé) : `mwPlyStartXX` devient `mw_sfd_start_ex` ;
  `mwPlyStartFname` devient `mwSfdStartFname` ; `mwSfdStop` (8C34E290) devient `mwSfdStopDec`,
  le vrai `mwSfdStop` étant en 8C34E300 ; `mwPlyInitSofdec_8C34FCE6` devient `mwPlyInitSfdFx` ;
  `ADXF_Open_8C35A1C2` devient `adxf_SetFileInfoEx`. Les noms spéculatifs `ADXF_Open`
  (8C3592B0/CA) sont en réalité `ADXERR_Init/Finish`, `ADXF_LoadPartition_8C359F32` est
  `ADXF_AddPartition`, et `gdCiOpen*` correspond aux auxiliaires `gdci_*`.
- **Enveloppes `*_wrap`** : `sdPstm*_wrap` devient `sdPstm*Mw` (11), `ADXSTM_*_wrap` devient
  `mwGsc*` (4), `mwMngStartFrame_wrap`/`mwMngExecServer_wrap` deviennent
  `mwPlyStartFrame`/`mwPlyExecServer`, `kmSetFog*_wrap` devient `njSetFog*`,
  `cvFsFinish_wrap` devient `ADXSTM_Finish`, `memset_wrap_8C356642` devient `ADXSTMF_Destroy`,
  `SFD_Finish_wrap` devient `mwPlySfdFinish`, et les 2 enveloppes modem deviennent
  `_target_send_dp_version__Fv`/`_target_test_dp__Fv`.
- **Noms structurels** : `vt8C40BFA4_v00..v02` deviennent `gdCiExecServer`,
  `gdCiEntryErrFunc` et `gdCiGetFileSize`. `vt8C4033F4_v00/v01` deviennent
  `MPVMMC_PpicSkipped`/`MPVMMC_BpicSkipped` (sdk-exact `adjacent`).

## Conflits (rien n'est nommé)

| Adresse(s) | Candidats | Raison |
|---|---|---|
| 8C39EBD4 / 8C39EC04 | `njFadeDisable`/`njFadeEnable` ou `njFogDisable`/`njFogEnable` | code identique sous les deux noms. Seules 2 des 4 fonctions consécutives de l'archive sont liées, et l'ordre ne dit pas lesquelles |
| 8C352C6C | `sdSndMemReadPtr` / `sdSndMemReadSint32` | même taille (80 o.), même code, même rang |
| 8C352DCC, 8C352E24 | `sdSndMemWritePtr` / `WriteSint32` / `WriteUint32` | trois candidats pour deux places |
| 8C40B4A8, 8C40B4BA | `syCblCheckCable(Type)` | 2ᵉ copie du code. La copie qui suit `syCblCheck` (8C37ED78/8A) est nommée |
| 8C37300C | `MPSLIB_InitErrInf` | nom déjà placé exactement en 8C367DF8 |
| 8C396B98 | `njCnkInterpolatesSF3` | nom déjà placé exactement ailleurs |
| 8C396190 / 8C3CB480… | `njLightLinearMotionF(1)`, `njGetCMotionIntTarget`… | code présent dans deux modules, ordre incohérent |
| 8C35ABCC–D4 | `mwGscInit/InitStatic/Finish/FinishStatic` | 3 places pour 4 noms. Résolu par les appels (`mwPlyInitSfdFx` appelle 8C35ABCC, `mwPlyFinishSfdFx` appelle 8C35ABD4) : 8C35ABD0 reçoit `mwGscInitStatic` d'après l'ordre |

## Impasses

- **Fonctions statiques sans symbole** : sur les 509 `FUN_` restantes, **295** se trouvent dans
  la plage R10.1 d'un symbole placé exactement. Leurs octets existent dans R10.1, mais les objets
  n'exportent pas de symbole pour les fonctions statiques (vérifié avec `sh-elf-readelf` sur
  `gdfsdir_.obj.o`). Aucune bibliothèque ne peut donc les nommer. Seules les 7 de `gdfsdir` ont
  reçu un nom descriptif.
- **Modules absents de R10.1 ou plus récents** : réseau NexGen/`nt*` (8C3DBA34–8C3DD59C, une
  seule correspondance CRC `ETD_DlcWait`, aucun voisin cohérent), ajouts du modem 1.0311
  (`atcom`, `v25ter`, `roc_k56`, `line_est`), Kamui 2 récent (`texsubs`, `kmtex`, `fballoc`) et
  primitives 2D de Ninja 01100114 (`njdraw`, `njdrawline3d`, `njdrawtexture3`). Résiduel par
  bibliothèque : modem 131, ninja 122, shinobi 101, tcp 91, sofdec 23, dmcast 21, kamui2 13,
  sg_sd 5, cri_adxs 2.
- **Thunks de l'allocateur** : 8C379C56, 8C379C60, 8C379D24 et 8C379D2E sont `syMalloc`,
  `malloc`, `syFree` et `free` de R10.1 (sauts par l'interface 8C578208). Ils ne sont **pas
  renommés**, car ils portent le nom `malloc9`/`free9` des étiquettes newserv. Les renommer
  changerait la détection des allocations de `name_functions.py` (`ALLOC_NAMES`) et les
  `malloc9` visibles dans tout le jeu. Les cibles 8C379C6A et 8C379D38 (`USER_DEFINED`) sont
  `syMalloc_default_malloc`/`syMalloc_default_free` (taille r11 identique), noms laissés tels
  quels.
- **Erreurs de la programmation dynamique** sur les suites de talons identiques. Décalages
  d'un rang : `ADXT_SetFx` au lieu de `ADXT_SetDrctLvl`, `mwPlyInitSystem` au lieu de
  `mwPlyExecServer`, `sdPstmSetFxLevMw` au lieu de `sdPstmSetFxChMw`. Débuts placés dans un
  créneau de délai ou dans un pool (5). Tous les talons et tous les nouveaux débuts ont donc été
  relus.
- **`gdFsReadWG`** : la plage R10.1 de 922 octets correspond ici à trois fonctions
  (8C375740, 8C3757B8, 8C3757CE). Seule la première, le point d'entrée, est nommée. Les deux
  autres restent anonymes.
- **Indices côté jeu** : `OS_Wait`, `OS_CriticalLock` et `OS_Yield` sautent vers des fonctions
  du jeu (8C23C9D2, 8C23C92A, 8C23C8CE…). R10.1 les appelle `vsWaitVSync`,
  `vsEnterCriticalSection`… Ce sont des pistes pour les lecteurs, non appliquées : ces adresses
  sont hors de la zone SDK.

## Reproduction

Les scripts d'aide sont dans `build/p9-us5/` (non versionnés : ils produisent des propositions,
et le résultat versionné est le CSV, comme pour `analysis-names.csv`) :

```sh
python3 -I tools/match_sdk_libs.py                  # + méthode adjacent -> symbols/sdk-matches.csv
python3 -I build/p9-us5/layout.py                   # ordre R10.1 (r10-members.tsv)
python3 -I build/p9-us5/simil.py                    # meilleure similarité par fonction
python3 -I build/p9-us5/align2.py                   # DP ordonnée + cibles de relocation
python3 -I build/p9-us5/crcscan.py                  # CRC dc-re-ghidra à chaque début
python3 -I build/p9-us5/decide.py                   # + manual.tsv -> symbols/sdk-analysis-names.csv
python3 tools/name_functions.py                     # -> symbols/function-names.csv (deux fois : même md5)
/opt/ghidra/support/analyzeHeadless build/ghidra-p9-5 psov2 -process baserom.bin -noanalysis \
  -scriptPath tools/ghidra -postScript ApplySdkMatches.java symbols/sdk-matches.csv \
  symbols/sdk-crc-overrides.txt -postScript ApplyFunctionNames.java symbols/function-names.csv \
  -postScript ExportFunctions.java build/p9-us5/functions-after.csv
```

Les mesures sont celles de `ExportFunctions.java` avant et après (`build/p9-us5/functions-before.csv`,
`functions-after2.csv`), et de `tools/coverage.py --no-append` lancé sur une copie de `symbols/`
où seul `functions.csv` est remplacé (`build/p9-us5/covroot`).

## Fichiers

- `symbols/sdk-analysis-names.csv` (nouveau, 390 lignes) ;
- `tools/name_functions.py` (lecture de `sdk-analysis-names.csv`, option `--no-sdk-analysis`) ;
- `symbols/function-names.csv` (régénéré) ;
- `tools/match_sdk_libs.py` (méthode `adjacent`) et `symbols/sdk-matches.csv` (+45) ;
- `symbols/sdk-crc-overrides.txt` (+6 décisions) ;
- ce document.
