# 240 — Phase 136, lot 2 (US2) : Shinobi en source C

_Chantier de `specs/135-sdksrc-2/` (US2). Worktree `phase136-2`. 2026-12-11. Brouillon durable :
`pso/scratch/p136/lot2/` (scripts `bin/`, notes, objet gdfs dans `gdfs/`). L'objet gdfs a été écrit par une
fourche de l'agent du lot (même cadre, même worktree, fichier disjoint)._

## Bilan

- **Cibles** : 27 fonctions (gdfs 14, syExtChk 7, syDds 1, syG2 2, plus `syExtChkExit` et les deux
  `near` de `sg_exck.c` comptées dans syExtChk).
- **9 fonctions passent** (`@addr`, compilation à l'octet) : 4 dans `sg_exck` (`syExtChkExit`,
  `syExtChkClearG2TimeOut`, `syExtChkDisableInterrupt`, `syExtChkDisableSyncDev`) et 5 dans gdfs
  (`gdfs_is_iso9660_pvd`, `gdFsSetGlobalErrG`, `gdFsReadWG`, `gdfs_dma_end_handler`, `gdfs_dirrec_set_current`).
  `sdk_src` attendu : **+9** ; six d'entre elles quittent `sdk_equiv` (`.equiv` à régénérer), trois n'étaient
  dans aucun indicateur (`syExtChkExit`, `gdfs_is_iso9660_pvd`, `gdfs_dma_end_handler`).
- **15 restent `near`** (écart mesuré) : gdfs 9 (verrou : `gdfs_mount_disc` fait 794 octets contre 818, et tous
  les `bsr`/`bra` qui le traversent sont décalés), `sg_exck` 3 (registres), `syDds` 1, `syG2` 2.
- **Fichiers** : `sg_exck.c`, `sydds.c`, `syg2.c` modifiés ; `gdfs.c` neuf (objet gdfs entier, 8C375450-8C3767BB).
- **Contrôles** : `tools/run_proofs.sh` sur les quatre fichiers : 0 échec ; tout le dépôt : 1 426 fichiers, 0 échec ;
  `check_proofs_symbols.py --check` : 0 contradiction.
- **Patterns de docs/45** : P9.1700 à P9.1705 (six lignes d'index rapide).

## Objets, fichiers, compilateur et options

| Fichier | Objet de l'image | Compilateur | Options | Remarque |
|---|---|---|---|---|
| `sg_exck.c` | `sg_exck` 8C386F54-8C38732B | SHC 5.1r13 | `-fpu=single` | 5.0r31 à 5.1r13 identiques ; `G2_STAT` sans `volatile` (P9.1701) |
| `sydds.c` | `sg_syDds` 8C3FFEC8-8C3FFFB7 | SHC 5.1r13 | `-fpu=single` | inchangé |
| `syg2.c` | `sy_g2` (quatre sections) | SHC 5.1r13 | `-fpu=single -macsave=0` | inchangé |
| `gdfs.c` | `gdfs` 8C375450-8C3767BB (0x136C octets) | SHC 5.1r13 | `-fpu=single -macsave=0` | neuf ; 5.0r26 à 5.1r13 sans différence utile |

- `gdfs` : 8C3750E8-8C375436 est l'objet gdctl, pas gdfs (bornes relues dans l'image). La version de l'image est
  plus récente que le membre r11b `gdfs_` (chaîne « gdFs Ver 1.12 Sep 06 2000 » ; `gdFsGetStatG` plus long de 0x18
  octets) : le membre n'a guidé que les noms et l'ordre.
- `-macsave=0` dans `gdfs.c` : `mul.l` sans sauvegarde de `macl` (P9.40).
- Options balayées sur `sg_exck.c` : `-speed`, `-size`, `-loop`, `-debug`, `-pic=1`, `-align16`, `-double=float`,
  `-division=peripheral`, `-optimize=0`, `-inline`, `-noinline`, `-rtnext`, `-cpu=sh3`, `-fpu=double`,
  `-lang=cpp` : aucune ne gagne (`-size` : 3/3/9 au lieu de 5/3/6 sur les `near`, sans passage).

## Tableau par fonction

Indicateur avant : état en fin de phase 135 (`sdk_equiv`, `near` de `sdksrc/`, ou rien : non tentée). Écart :
octets faux mesurés par `tools/mw_compare.py` (`near` étiquetée le temps de la mesure), avant → après.

| Adresse | Nom | Indicateur avant | Écart | Gardé |
|---|---|---|---:|---|
| 8C375476 | `gdfs_is_iso9660_pvd` | non tentée | — → 0 | `gdfs.c` `@addr` |
| 8C375498 | `gdFsSetGlobalErrG` | `sdk_equiv` | — → 0 | `gdfs.c` `@addr` |
| 8C3754A2 | `gdFsGetStatG` | non tentée | — → 180 | `gdfs.c` `near` |
| 8C375740 | `gdFsReadWG` | `sdk_equiv` [0x0:0x3E] | — → 0 | `gdfs.c` `@addr` |
| 8C37577E | `gdfs_dma_end_handler` | rien (hors liste) | — → 0 | `gdfs.c` `@addr` |
| 8C375798 | `gdfs_server_handler` | rien (hors liste) | — → 1 | `gdfs.c` `near` |
| 8C3757B8 | `gdfs_dirrec_set_current` | `sdk_equiv` (`@static`) | — → 0 | `gdfs.c` `@addr` |
| 8C3757CE | `gdfs_mount_disc` | non tentée | — → 760 | `gdfs.c` `near` |
| 8C375B06 | `gdFsInitG` | non tentée (contre-épreuve `sdk_equiv`) | — → 26 | `gdfs.c` `near` |
| 8C375C1A | `gdFsReinitG` | non tentée (contre-épreuve `sdk_equiv`) | — → 18 | `gdfs.c` `near` |
| 8C375D74 | `gdFsLoadDirG` | `sdk_equiv` | — → 75 | `gdfs.c` `near` |
| 8C375FA2 | `gdFsOpenG` | `sdk_equiv` | — → 10 | `gdfs.c` `near` |
| 8C376030 | `gdFsOpenRangeG` | `sdk_equiv` | — → 10 | `gdfs.c` `near` |
| 8C37608E | `gdFsExecServerG` | `sdk_equiv` | — → 2 | `gdfs.c` `near` |
| 8C386F54 | `syExtChkInit` | `near` | 5 → 2 | `sg_exck.c` `near` |
| 8C387068 | `syExtChkExit` | `near` | 3 → 0 | `sg_exck.c` `@addr` |
| 8C3870E4 | `syextchk_get_device_stat` | `near` | 6 → 6 | `sg_exck.c` `near` |
| 8C387192 | `syExtChkClearG2TimeOut` | `sdk_equiv` | 25 → 0 | `sg_exck.c` `@addr` |
| 8C3871C6 | `syExtChkConnectSyncDev` | `sdk_equiv` | 33 → 25 | `sg_exck.c` `near` |
| 8C387268 | `syExtChkDisableInterrupt` | `sdk_equiv` [0x0:0x56] | 32 → 0 | `sg_exck.c` `@addr` |
| 8C3872BE | `syExtChkDisableSyncDev` | `sdk_equiv` [0x0:0x6E] | 46 → 0 | `sg_exck.c` `@addr` |
| 8C3FFEC8 | `syDdsSetAppDir` | `near` (`sdk_equiv`) | 6 → 6 | `sydds.c` `near` |
| 8C37AC9C | `syG2DmaSetPrm` | `near` | 13 → 13 | `syg2.c` `near` |
| 8C37B2C4 | `syG2Write` | `near` | 45 → 45 | `syg2.c` `near` |

Pour gdfs, « — » : objet non écrit avant la phase 136 (premières formes de la fourche : `gdfs_is_iso9660_pvd` 7,
`gdFsGetStatG` 325, `gdFsReadWG` 2, `gdfs_mount_disc` 802, `gdFsInitG` 238, `gdFsReinitG` 134, `gdFsLoadDirG` 164,
`gdFsOpenG` 17, `gdFsOpenRangeG` 15). Pour les statiques de `sg_exck`, l'écart « avant » est celui de la source
de la phase 135 (non étiquetées alors). `syDdsSetAppDir` est à la fois `near` et `sdk_equiv`.

Fonctions déjà prouvées par les bibliothèques (r10.1, r11b), compilées dans `gdfs.c` sans étiquette : plusieurs
sont identiques en octets à leur place (`gdFsGetLE4`, `gdFsCreateHnG`, `gdFsOpenFastG`, `gdFsGetGlobalErrG`,
`gdFsGetWorkHnG`, `gdFsGetSysHnG`, `gdFsGetTocG`, `gdFsGetDrvStatG`, `gdFsReqDrvStatG`, `gdFsEntryErrFuncAllG`,
`gdFsDaPlayG`, `gdFsDaPlaySctG`, `gdFsDaGetInfoG`) ; les autres non (`gdFsSetDirG` 42, `gdFsGetDirInfoG` 22,
`gdFsDaReleaseG` 180, `gdFsIsTrayOpenG` 19). Les getters `syextchk_get_modem_kind` et
`syextchk_get_modem_region` (`sg_exck.c`) restent sans étiquette (pas de début dans `functions.csv`).

## Par objet

- **`sg_exck`** : deux formes lèvent quatre fonctions.
  - `if (ret != 0) return 0; return 1;` au lieu de `return ret == 0;` dans `syExtChkDisableInterrupt` et
    `syExtChkDisableSyncDev` : SHC dépile les arguments juste après le `jsr` (P9.1700). Les deux statiques
    reprennent leur taille, et `syExtChkExit`, qui les appelle par `bsr`, passe.
  - `st = G2_STAT; G2_STAT = st | G2_TIMEOUT;` sans `volatile` dans `syExtChkClearG2TimeOut` (P9.1701) : 22 → 0.
    Avec `volatile` sur `G2_STAT`, l'écart revient (22). Le registre G2 est donc écrit sans `volatile`, comme
    l'image l'impose ; le commentaire du `#define` le dit.
  - Restent : `syExtChkConnectSyncDev` (25 : `dev` rechargé après les arguments, registres r1/r2/r3),
    `syExtChkInit` (2 : r3 au lieu de r2), `syextchk_get_device_stat` (6 : r2/r3). Toutes trois sont du choix de
    registres (P9.1662). `syExtChkConnectSyncDev` est identique au membre r11b (`sdk_equiv`) : le compilateur du
    kit le sort tel quel, SHC 5.x non.
- **`sg_syDds`** : `syDdsSetAppDir` reste à 6. L'image fusionne le rangement de `i` en tête du test de la
  première boucle puis le relit ; avec `&i;`, SHC fait la même fusion mais transmet la valeur (`mov r3,r2`).
  `volatile int i` passe mais reste refusé (ni registre matériel ni variable d'interruption).
- **`sy_g2`** : `syG2DmaSetPrm` (13) : l'image avance `mov.w 0xFF0F` et `stc sr` du `set_imask` final avant le
  dernier rangement ; aucune place de `h->f48 = 0` ni forme de `ret` n'y change rien. `syG2Write` (45) : cases de
  pile de `g2_adr`/`unit` échangées avec `i`/`d` ; récrire les boucles en `for (i = 0; …)` donne 393.
- **`gdfs`** (fichier neuf, objet entier 8C375450-8C3767BB) :
  - Passent : `gdfs_is_iso9660_pvd` (ordre `*id++ != *p++`, P9.1703), `gdFsSetGlobalErrG`, `gdFsReadWG`
    (`ret = gdFsRead(...); return ret;`, pas d'appel terminal, P9.1702), `gdfs_dma_end_handler`,
    `gdfs_dirrec_set_current`. Les quatre premières précèdent `gdfs_mount_disc` ; leur pool commun
    (`gdFsReadWG`, `gdfs_dma_end_handler`, `gdfs_server_handler`) exige la taille exacte de `gdFsGetStatG` (670).
  - `gdFsGetStatG` (180) : taille juste (670) depuis que `gdfs_wk->now_work = 0;` suit `gdfs->stat = stat;` ; sans
    cela SHC garde `gdfs_wk` dans r8 (672). Restent `hn = 0` (image : `mov #0`), r2/r3, fentes de `bra`.
  - `gdfs_mount_disc` (760 ; 794 octets contre 818) : verrou de l'objet (P9.1704). Erreurs écrites sur place
    (`ret = -N; goto end;`) comme les sorties fusionnées de l'image. L'image calcule à l'entrée `&drv[1]`,
    `&info[12]`, `&info[14]`, `&info[15]` et 0 dans r13 ; SHC ne le fait qu'avec une boucle à `break` couvrant la
    fonction, et sort alors aussi constantes et adresses globales (844 octets) (P9.1705). Aucun saut arrière dans
    l'image hors la copie du nom : pas de boucle de reprise.
  - `gdFsInitG` (26) et `gdFsReinitG` (18) : taille juste ; restent le `bra` vers `gdfs_mount_disc` et la place du
    pool ou de `i = 0`. `gdFsLoadDirG` (75) : `e = ent; e += n - 1;` rend le calcul de l'image ; `size` passe par r6
    puis r7 (262 octets contre 260). `gdFsOpenG`, `gdFsOpenRangeG` (10) : `bsr gdFsSetGlobalErrG` décalé, r2/r3.
    `gdFsExecServerG` (2) et `gdfs_server_handler` (1) : déplacements seuls.
  - Les contre-épreuves `gdFsInitG`/`gdFsReinitG` de `equiv_contre.equiv` restent valides : elles ne passent pas
    en C non plus.

## Impasses et plafonds

- Variantes écrites à la main ou par script : `syExtChkConnectSyncDev` 38, `syextchk_get_device_stat` 35,
  `syExtChkInit` 17, `syExtChkClearG2TimeOut` 12, `syExtChkDisableInterrupt` 6, `syDdsSetAppDir` 30,
  `syG2DmaSetPrm` 17, `syG2Write` 1. gdfs : voir plus bas. Aucun dépassement de 100.
- `permute.py` (phase 136) : `syExtChkConnectSyncDev` 10 min (10 561 essais), `syExtChkInit` 10 min,
  `syextchk_get_device_stat` 3 min (mutations épuisées), `syDdsSetAppDir` 10 min, `syG2DmaSetPrm` 10 min,
  `syG2Write` 15 min (21 022 essais ; avec les 12 min de la phase 135 : 27 min), `syExtChkClearG2TimeOut` 4 min
  (arrêté, forme trouvée à la main), `gdFsGetStatG` environ 25 min, `gdfs_mount_disc` 25 min (675 octets
  faux au mieux, forme non relue, non reprise). Aucun gain retenu de `permute.py`. Aucun dépassement de 30 minutes.
- gdfs, trois passes : `gdfs_mount_disc` environ 75 formes, `gdFsGetStatG` environ 32, `gdFsLoadDirG` environ 30.
- Écart de procédure : `pgrep -f` (lecture seule, sur des motifs propres au lot) a servi à attendre la fin des
  `permute.py` ; aucun processus n'a été tué autrement que par PID.
- Balayages de script : versions × options sur `sg_exck.c` (10 versions, 16 options) ; moins de 300.

## Points à trancher

1. **`G2_STAT` sans `volatile`** (`sg_exck.c`) : registre matériel écrit sans `volatile` ; c'est la seule forme
   qui rend l'ordonnancement de l'image (P9.1701). À confirmer.
2. **`volatile` de `now_work` et `f_svr`** (`gdfs.c`) : champs lus par `gdfs_server_handler`, rappel de vsync
   (variable d'interruption, admis par la règle) ; aussi `gdchn_wait`. À confirmer.
3. **Plus d'artifice dans `gdfs.c`** : la lecture `gdfs->wk->dcf` (passe 1) est retirée ; la taille 670 de
   `gdFsGetStatG`, dont dépend `gdFsReadWG`, vient d'un ordre ordinaire des écritures (`gdfs->stat = stat;` puis
   `gdfs_wk->now_work = 0;`, l'image range les deux dans l'autre ordre). À relire.
4. **`syDdsSetAppDir`** : seule `volatile int i` passe ; reste `near` 6.
5. **Statiques étiquetées** : `syExtChkClearG2TimeOut`, `syExtChkDisableInterrupt`, `syExtChkDisableSyncDev`,
   `gdfs_is_iso9660_pvd`, `gdfs_dma_end_handler`, `gdfs_dirrec_set_current` sont `static` dans les sources ;
   `mw_compare.py` les compare par leur étiquette. Elles sortent de `sdk_equiv` (quatre d'entre elles) : `.equiv`
   à régénérer.
6. **Noms de travail absents de `symbols/globals.csv`** : `gdfs_wk` 8C40C8D0, `gdfs_gdc_info` 8C576770,
   `gdfs_dds` 8C576790 (structure : drapeau `s16`, `tno` `s16`, `fad`, `name[16]`), `gdfs_dds_ptr` 8C5767A8,
   `gdfs_subq_a`/`b`/`c` 8C5767AC/B0/B4, `gdfs_da_play_end` 8C5767C0, `gdfs_da_play_rep` 8C5767C4,
   `gdfs_da_sub1` 8C5767C8, `gdfs_da_sub2` 8C5767CC, `gdfs_vsync_chain_handle` 8C40C8D4, `gdfs_chain_handle`
   8C40C8D8 (à vérifier contre le csv). Conflits : `gdfs_app_dir_byte_d` 8C576792 est le champ `tno` de
   `gdfs_dds` ; `gdfs_mount_flag` 8C576794 est son champ `fad` ; `gdfs_da_play_args` `u32[3]` 8C5767BC : le code
   lit trois globales distinctes. Toujours absents (phase 135) : `syextchk_get_modem_kind`,
   `syextchk_get_modem_region`.
7. **Débuts absents de `symbols/functions.csv`** : aucun nouveau. Restent ceux de la phase 135 (8C387186,
   8C38718C dans `sg_exck.c` ; 8C3FFF36, 8C3FFF42 dans `sydds.c`).

## Fichiers modifiés

- Neuf : `tests/mwshc/sdksrc/gdfs.c`, `docs/240-sdksrc-2-lot2.md`.
- Modifiés : `tests/mwshc/sdksrc/sg_exck.c`, `tests/mwshc/sdksrc/sydds.c` (commentaire), `tests/mwshc/sdksrc/syg2.c`
  (commentaires), `docs/45-codegen-patterns.md` (P9.1700 à P9.1705, six lignes d'index).
- Rien dans `tools/`, `symbols/`, `tests/mwshc/sdk/`.

## Auto-contrôle

20 lignes du tableau tirées au hasard (graine 2026, `random.sample` sur les 24 lignes), remesurées par
`mw_compare.py` sur les fichiers finaux (`near` étiquetées le temps de la mesure) : **20/20 conformes** (écart
égal au tableau, `@addr` si et seulement si 0). Liste dans `pso/scratch/p136/lot2/autocontrole.txt`.
