# 239 — Phase 135, lot 2 (US2) : sources C des restes `sdk_text` (hors `dl_*`)

_Chantier de la phase 135 (US2). Worktree `phase135-2`. 2026-12-11. Brouillon durable :
`pso/scratch/p135/lot2/` (cadre, `targets.csv`, scripts `bin/`, `autocontrole.txt`, têtes de travail)._

## Bilan

- **50 cibles** : les 81 restes de docs/238-artifices-1-lot4.md §4, moins les 30 `dl_*` (lot 1) et
  `njTexMemCopy` (lot 4).
- **19 cibles passent** (`@addr` identiques à l'image). **11 restent `near`** (écart mesuré). **20 non tentées**
  (objets trop grands ou partagés avec le lot 1).
- **25 fonctions de plus**, hors cibles, sont recompilées à l'identique dans les mêmes objets (voisines
  nécessaires au pool ou aux déplacements). Total des fichiers du lot : 44 fonctions identiques.
- **8 fichiers** neufs dans `tests/mwshc/sdksrc/`, un par module. Aucun ne commence par `dl`.
- **Contrôles** : `tools/run_proofs.sh tests/mwshc/sdksrc/*.c` : 8/8, 44 fonctions identiques, 127 relocations
  sur 128 vérifiées. Aucune `@addr` existante ne tombe (aucun fichier existant touché).
  `check_proofs_symbols.py -v` : 0 contradiction.
- **Patterns de docs/45** : P9.1640 à P9.1649, avec dix lignes d'index rapide.
- **Outil de vérification** : `tools/mw_compare.py` pendant le travail, `tools/run_proofs.sh` sur chaque fichier
  à la fin. `coverage.py` n'a pas été lancé.

## Compilateur et options par module

| Fichier | Module (objet de l'image) | Versions qui passent | Gardé | Options |
|---|---|---|---|---|
| `sydds.c` | `sg_syDds` (8C3FFEC8-8C3FFFB7) | 5.0r31 à 5.1r13 | 5.1r13 | `-fpu=single` |
| `pd_ftp.c` | `pd_ftp` (8C3D5930-…) | 5.1r03 à 5.1r13 | 5.1r13 | `-fpu=single` |
| `syg2.c` | `sy_g2` (quatre objets) | 5.1r03 à 5.1r13 | 5.1r13 | `-fpu=single -macsave=0` |
| `mwsfd.c` | `mwsfd`, `mwsfdifx`, `mwMng` (trois sections) | 5.0r31 à 5.1r13 | 5.1r13 | `-fpu=single` |
| `mwsfdsub.c` | `mwsfdsub` (8C34F580-8C34FCCF) | 5.1r03 à 5.1r13 | 5.1r13 | `-fpu=single -macsave=0` |
| `sg_exck.c` | `sg_exck` (8C386F54-8C38732B) | aucune (`near`) | 5.1r13 | `-fpu=single` |
| `sg_syrtc.c` | `sg_syRtc` (8C37A2A8-8C37A8B7) | 5.1r03 à 5.1r13 | 5.1r13 | `-fpu=single -macsave=0` |
| `tcp_disp.c` | `tcp_disp` (8C3D7474-…) | 5.1r13 | 5.1r13 | `-fpu=single` |

`-macsave=0` : l'image fait `mul.l` sans sauvegarder `macl` (P9.40). Les autres options (`-speed`, `-size`,
`-debug`, `-loop`, `-rtnext`, `-division=*`, `-case=*`, `-inline`) ne changent rien ou cassent l'objet.
Les objets qui ne commencent pas au début du fichier sont isolés par `#pragma section` (P9.1640).

## Tableau par fonction

Cause 134 : classement de docs/238-artifices-1-lot4.md §4. Écart : octets faux mesurés par `mw_compare.py`
(0 = identique). Gardé : fichier de `tests/mwshc/sdksrc/`, `@addr` ou `near`.

| Adresse | Nom | Cause 134 | Écart | Gardé |
|---|---|---|---:|---|
| 8C34DBF0 | `mwPlyCreateSofdec` | réécrite dès le prologue | — | non tentée |
| 8C34E03C | `mw_sfd_start_ex` | code inséré ou déplacé | — | non tentée |
| 8C34EBC0 | `mwSfdExecDecServer` | réécrite dès le prologue | — | non tentée |
| 8C34EC78 | `mwlSfdSleepDecSvr` | registres ou pile | — | non tentée |
| 8C34ED2E | `mwSfdExecTexSvrHndl` | code inséré ou déplacé | — | non tentée |
| 8C34EF86 | `mwPlyExecTexSvr` | réécrite dès le prologue | — | non tentée |
| 8C34F0F0 | `mwSfdPause` | code inséré ou déplacé | — | non tentée |
| 8C34F320 | `mwPlyGetBright` | courte, ancrage contraire | 0 | `mwsfd.c` `@addr` |
| 8C34F326 | `mwPlyGetBrightOfst` | courte, ancrage contraire | 0 | `mwsfd.c` `@addr` |
| 8C34F77E | `mwPlySfdInit` | code inséré ou déplacé | 92 | `mwsfdsub.c` `near` |
| 8C34F826 | `mwPlySfdCreate` | code inséré ou déplacé | 456 | `mwsfdsub.c` `near` |
| 8C34FA8C | `mwsfdsub_set_default_cond` | sans membre | 2 | `mwsfdsub.c` `near` |
| 8C34FCE6 | `mwPlyInitSfdFx` | constantes | 0 | `mwsfd.c` `@addr` |
| 8C34FE76 | `mwPlyFinishSfdFx` | code inséré ou déplacé | 0 | `mwsfd.c` `@addr` |
| 8C36B654 | `mwMngPreInit_wrap` | sans membre | 0 | `mwsfd.c` `@addr` |
| 8C375476 | `gdfs_is_iso9660_pvd` | sans membre | — | non tentée |
| 8C3754A2 | `gdFsGetStatG` | code inséré ou déplacé | — | non tentée |
| 8C3757CE | `gdfs_mount_disc` | sans membre | — | non tentée |
| 8C375B06 | `gdFsInitG` | appel de statique refusé | — | non tentée |
| 8C375C1A | `gdFsReinitG` | appel de statique refusé | — | non tentée |
| 8C37A66C | `syRtcGetCountForce` | taille | 0 | `sg_syrtc.c` `@addr` |
| 8C37A6F8 | `syRtcAicaGetCount` | registres ou pile | 0 | `sg_syrtc.c` `@addr` |
| 8C37A7F2 | `syRtcMakeAgeOfMoon` | code inséré ou déplacé | 0 | `sg_syrtc.c` `@addr` |
| 8C37AA28 | `syG2DmaOpen` | registres ou pile | 0 | `syg2.c` `@addr` |
| 8C37AC9C | `syG2DmaSetPrm` | constantes | 13 | `syg2.c` `near` |
| 8C37AF50 | `syG2Read` | constantes | 0 | `syg2.c` `@addr` |
| 8C37B2C4 | `syG2Write` | constantes | 45 | `syg2.c` `near` |
| 8C386F54 | `syExtChkInit` | taille | 5 | `sg_exck.c` `near` |
| 8C387068 | `syExtChkExit` | taille | 3 | `sg_exck.c` `near` |
| 8C3870E4 | `syextchk_get_device_stat` | sans membre | 6 | `sg_exck.c` `near` |
| 8C3D5930 | `pd_ftp_init` | disposition de `_pd_disp` | 0 | `pd_ftp.c` `@addr` |
| 8C3D59C2 | `pd_ftp_send` | disposition de `_pd_disp` | 0 | `pd_ftp.c` `@addr` |
| 8C3D59E8 | `pd_ftp_open` | disposition de `_pd_disp` | 0 | `pd_ftp.c` `@addr` |
| 8C3D5A54 | `pd_ftp_close` | disposition de `_pd_disp` | 0 | `pd_ftp.c` `@addr` |
| 8C3D5A70 | `pd_ftp_getaddr` | disposition de `_pd_disp` | 0 | `pd_ftp.c` `@addr` |
| 8C3D5BB4 | `FUN_8c3d5bb4` | sans membre | 0 | `pd_ftp.c` `@addr` |
| 8C3D6320 | `TCP_Rawsend` | code inséré ou déplacé | — | non tentée |
| 8C3D74CC | `INI_AllocateBuffer` | constantes | 0 | `tcp_disp.c` `@addr` |
| 8C3D7504 | `TcpIntervalTimerTaskFunc` | plusieurs causes | 244 | `tcp_disp.c` `near` |
| 8C3D7696 | `AT_init` | constantes | 1 | `tcp_disp.c` `near` |
| 8C3D76F2 | `AT_disp` | réécrite dès le prologue | 48 | `tcp_disp.c` `near` |
| 8C3DD064 | `ETD_MadisonInit` | taille | — | non tentée |
| 8C3DD16C | `ETD_DriverInit` | R11b `libNexGen` | — | non tentée |
| 8C3DD292 | `ETD_CardInit` | taille | — | non tentée |
| 8C3DD43A | `ETD_IsCardEnable` | taille | — | non tentée |
| 8C3DD554 | `ETD_G2Write8` | R11b `libNexGen` | — | non tentée |
| 8C3DD578 | `ETD_G2Write16` | R11b `libNexGen` | — | non tentée |
| 8C3DD59C | `ETD_G2Write32` | R11b `libNexGen` | — | non tentée |
| 8C3FFF4E | `mainana_launch` | sans membre | 0 | `sydds.c` `@addr` |
| 8C3FFF84 | `FUN_8c3fff84` | sans membre | 0 | `sydds.c` `@addr` |

Fonctions hors cibles recompilées à l'identique (étiquetées) : `mwSfdTrapLscError`, `mwPlyResetSfdFx`
(`mwsfd.c`) ; `syDdsSetAppTno` (`sydds.c`) ; `pd_receiver1`, `pd_receiver2`,
`pd_receiver_1st`, `pd_receiver_2nd` (`pd_ftp.c`) ; `mwPlySfdStandby`, `mwPlySfdStart`, `mwPlySfdStop`,
`mwPlySfdGetWritePtr`, `mwPlySfdAddWritePtr`, `mwPlySfdIsEndDec`, `mwPlySfdErrFunc`, `mwPlySfdCreateSj`,
`mwPlySjCopyToSfd` (`mwsfdsub.c`) ; `syRtcGetDate`, `syRtcSetDate`, `syRtcGetAndCheckCount`,
`syRtcAicaSetWriteFlag`, `syRtcAicaSetDateLo`, `syRtcAicaSetDateHi`, `syRtcMakeDayOfWeek`,
`syRtcDbgSetLogAddr`, `syRtcDbgWriteLog` (`sg_syrtc.c`).

## Par module

- **`sg_syRtc`** (3 cibles, objet entier en C, 20 fonctions identiques). Les huit fonctions déjà prouvées par
  `tests/mwshc/sdk/katana_libshinobi.c` ne sont pas étiquetées (même règle que `mwsfdsub.c`). Formes :
  `volatile` sur `sygRtcCount` et `sygRtcStat` (variables d'interruption, P9.1645), `if` imbriqués
  (P9.1649), `ok = 0; retry = 0;` (P9.1644), `age %= …` (P9.1642), copie `n = count` (P9.1641).
- **`sy_g2`** : quatre objets, un `#pragma section` chacun (P9.1640). `syG2DmaSetPrm` : registres de la fin,
  aucune version ni option. `syG2Write` : `permute.py` 12 minutes, 55 → 45 octets (ordre des affectations du
  cas 4, comparaison `0x700000 <= a`, même sens) ; les cases de pile de `g2_adr` et `data_width` restent
  permutées.
- **`mwsfdsub`** : la tête `mwPlySfdCalcWorkStmBuf` (non étiquetée, prouvée par la bibliothèque) garde dans
  l'image `bps/8` dans r14 à travers `__divls` ; SHC le laisse dans r5. Six octets de moins : tout ce qui suit
  dans la première section est décalé (`mwPlySfdInit`, `mwPlySfdCreate`). Aucune version, option, ordre ni
  `register` n'y change rien. La seconde section (`MwSfdSubB`) passe sauf `mwsfdsub_set_default_cond`
  (rotation r2/r3, P9.100).
- **`sg_exck`** : rotation r2/r3 (P9.100) dans tout l'objet ; les quatre statiques (non étiquetées, absentes de
  `functions.csv`) ont 25 à 46 octets faux, autour de `set_imask`.
- **`tcp_disp`** : `TcpIntervalTimerTaskFunc` (244 octets) : registres sauvés r8-r14. `AT_init` et `AT_disp`
  suivent sa taille et l'ordre de son pool.
- **Non tentées** : objet `mwsfd` de tête (8C34DBF0, sept cibles, plus de 2 Ko) ; objet `gdfs_` (de 8C3750E8
  à plus de 8C376400, cinq cibles, en grande partie prouvé par la bibliothèque, à écrire entier) ;
  `TCP_Rawsend` (1 652 octets) ; `ETD_*` (objet 8C3DCFC0-8C3DD5D4 partagé avec les `dl_*` du lot 1).

## Plafonds

- Variantes écrites : au plus une trentaine par fonction (`syRtcCountToDate` et `syG2Write` les plus
  essayées). Aucun dépassement du plafond de 100.
- `permute.py` : `syG2Write` 12 minutes (16 872 essais) ; `TcpIntervalTimerTaskFunc` 3 000 essais. Sous les
  30 minutes.
- Balayages de script : moins de 300 par fonction (versions × options).

## Points à trancher

1. **`syDdsSetAppDir`** (`sydds.c`, hors cibles) : passait avec `volatile int i` (l'image range `i` puis le
   relit avant le test de la boucle ; le membre de bibliothèque fait de même). Relecture `volatile`
   artificielle refusée par CLAUDE.md : la fonction reste `near` (6 octets) avec `&i;` signalé (P8.2762).
   Les trois autres fonctions du fichier passent toujours.
2. **`volatile`** sur `mwg_vcnt` (`mwsfd.c`), `sygRtcCount` et `sygRtcStat` (`sg_syrtc.c`) : variables
   d'interruption, admis selon les règles ; à confirmer.
3. **Noms de travail** absents de `symbols/globals.csv` : `payload_mainana` (8C407A58), `mwsfd_wk`
   (8C5328A0), `tcp_disp_api_table`, `tcp_disp_dbg_fmt`, `tcp_disp_file`, `mwply_sfd_work_size1..9`
   (8C5386E0-8C538700), `mwsfdsub_err_nowork` (8C40063C), `syextchk_get_modem_kind`,
   `syextchk_get_modem_region`. `mwply_sfd_work_sizes` est `u32[10]` dans le csv ; le code y lit dix
   globales distinctes (une entrée de pool chacune).
4. **Débuts absents de `symbols/functions.csv`** (fonctions compilées non étiquetées) : 8C3FFF36, 8C3FFF42
   (`sydds.c`), 8C34F32C (`mwPlyGetDispZ`, `mwsfd.c`), 8C387186, 8C38718C (getters de `sg_exck.c`), et les
   quatre statiques de `sg_exck`.
5. **`translation-units.csv`** : `mwsfdsub`, `sg_syRtc` et `sg_exck` sont des objets entiers, mais en
   `@unit-partial` faute de ligne (P9.1646). Le coordinateur peut ajouter les lignes et passer en `@unit`.
6. **`syRtcCountToDate`** : la bibliothèque n'en prouve que [0x0:0x14E] ; le C la donne entière (non étiquetée
   ici, pour ne pas doubler une `@addr`). À étiqueter si la règle le permet.
7. **`mwsfdsub_set_default_cond`** : le membre l'appelle `mwPlySfdSetCond`. Nom à reprendre dans
   `symbols/functions.csv` ?
8. **`ETD_*`** : même objet que les `dl_*` du lot 1 ; à traiter avec lui.
9. **`pd_ftp_init`** : le tableau local `cfg[3]` n'est pas lu (même forme que l'image ; signalé).

## Fichiers modifiés

- Neufs : `tests/mwshc/sdksrc/{sydds,pd_ftp,syg2,mwsfd,mwsfdsub,sg_exck,sg_syrtc,tcp_disp}.c`,
  `docs/239-sdksrc-1-lot2.md`.
- Modifié : `docs/45-codegen-patterns.md` (P9.1640 à P9.1649 et dix lignes d'index).
- Rien dans `tools/` ni `symbols/`.

## Auto-contrôle

20 cibles tirées au hasard (graine 2026, `random.sample` sur les 50 lignes de `targets.csv`), remesurées par
`mw_compare.py` après toutes les modifications (`near` étiquetées le temps de la mesure) : **20/20
conformes** (écart du tableau égal à la mesure ; 7 non tentées sans ligne, comme au tableau). Liste dans
`pso/scratch/p135/lot2/autocontrole.txt`.
