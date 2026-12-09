# 236 — Phase 132, lot 3 : indicateur `sdk_equiv` pour `sdk_text` (US3)

_Worktree `wt/p132-3`, branche `phase132-3`. 2026-12-09. Brouillon durable :
`../scratch/p132/lot3/` (rapport `sdk-equiv-report.csv`, revue
`version-review.csv`, auto-contrôle `bin/selfcheck.py`)._

## Bilan

| Mesure | Avant | Après |
|---|---:|---:|
| `sdk_matched` (identique à l'octet) | 4 752/4 912 (96,77 %) | **inchangé** |
| `sdk_equiv` (nouvel indicateur, à part) | — | **59/4 912** (0,64 % des octets, 4 094 octets) |
| dont les 40 « appels par nom » de docs/235 lot 5 | — | 40/40 |
| dont « autre version » (58 lignes du classement) | — | 13 |
| dont `syExtChk` (« aucun membre SYSROF ») | — | 3 (membres ELF R11b) |
| dont pilote `dl`/`ETD` (« absent des kits ») | — | 3 (`ETD_G2Read8/16/32`, R11b `libNexGen.a`) |
| Contre-épreuves réelles refusées | — | 5/5 |
| Mutations synthétiques refusées | — | 3/3 |
| `sdk_equiv.py --check` | — | OK |
| `check_proofs_symbols.py --check` | 0 | 0 contradiction |
| Auto-contrôle (graine 2026) | — | 20/20 (et 59/59 en relecture complète) |

`sdk_matched` n'a pas bougé : ni sa définition, ni `tools/mw_compare.py`, ni
`tools/sdk_library_proofs.py`. Aucune recompilation, aucun pattern pour docs/45.

## 1. La règle exacte

Outil : `tools/sdk_equiv.py`. Candidats : fonctions de `sdk_text` (`functions.csv`,
8C34D000–8C418C84, MAINANA exclu) non prouvées par `tests/mwshc` (`match_units.passing_tags`).
Membres : fonctions de même nom (« _ » de tête et préfixe `rNN.libX.a.` ignorés, casse gardée) des
sections de code de :

- R10.1 `Hitachi/*.lib` et `*.obj` (SYSROF, `tools/sysrof.py`) ;
- NETSDK104 `SHINOBI/LIB/*.LIB` (SYSROF) ;
- R10.1 et R11b `Gnu/*.a` (ELF ; lecteur dans l'outil, relocations `R_SH_DIR32` seulement).

La fonction du membre va de son symbole au suivant de sa section (pool et bourrage compris).

Acceptée si :

1. **Taille** : 8 octets au moins ; au moins la taille de `functions.csv`. Si le membre dépasse le
   début suivant de `functions.csv`, on compare la tranche `[0:début suivant]` (étiquette
   `sym[0x0:0xE]`) ; sinon refus `borne`.
2. **Mots égaux** : tout mot égal est admis, sauf une instruction PC-relative (`bsr`, `bra`,
   `bt`/`bf`(`/s`), `mov.l`/`mov.w @(disp,PC)`, `mova`) dont la cible sort de la partie comparée :
   elle est vérifiée comme un mot différent (ci-dessous). Les mots de pool de la fonction se
   comparent à l'octet.
3. **Mots différents**, seuls admis :
   - (a) `bsr`/`bra` des deux côtés : la cible du membre est le début d'un symbole S de la même
     section ; celle de l'image est le début de la fonction nommée S dans `functions.csv` ;
     `bt`/`bf` vers l'extérieur : même règle ;
   - (b) `mov.l @(disp,PC),Rn` des deux côtés, même Rn : le littéral lu dans l'image vaut celui
     du membre. Constante non relogée : même valeur. Relogé vers un externe : adresse de ce nom
     (`functions.csv` si une seule adresse, sinon `globals.csv`) plus l'addende. Relogé vers la
     section de code : début de la fonction de ce nom. Relogé vers une section de données :
     symbole nommé de cette section, retrouvé dans `globals.csv` (décalage dans le symbole
     gardé, noté `nom+0xOFF`) ;
   - (c) `mov.w @(disp,PC),Rn` des deux côtés, même Rn : même constante de 16 bits ;
   - (d) `mova` suivi de `fmov.s @r0,FRn` (au plus deux `mov.l @(disp,PC)` / `mov #imm` vers un
     autre registre entre les deux) : les 4 octets lus sont une constante non relogée du membre,
     égale à l'image.
4. **Mots relogés du membre** : externe connu par nom → l'image porte son adresse plus
   l'addende (`@sym`) ; pointeur dans la section de code → la fonction de ce nom (ou le même
   décalage de cette fonction) ; autre relocation SYSROF (externe inconnu, section de données) →
   masquée comme dans `sdk_matched` ; relocation ELF autre que `R_SH_DIR32` → refus.

Tout autre écart refuse la fonction. Plusieurs membres acceptés : le moins de mots différents,
puis l'ordre des kits (R10.1 Hitachi, NETSDK104, R10.1 Gnu, R11b Gnu), de la bibliothèque, du
module.

### Fichiers

- `tests/mwshc/sdk/equiv_<kit>_<bibliothèque>.equiv` (6 fichiers). Suffixe `.equiv` : jamais
  compilé, ignoré par `run_proofs.sh`, `match_units.py`, `phase_rows.py`, `unit_census.py`,
  `missing_proofs.py` (globs `*.c*`). Étiquettes : `// @library LIB MODULE`, `// @sym ADDR nom`
  (externes vérifiés), `// @equiv ADDR symbole MODULE`, puis une ligne par mot différent
  `//   +OFF genre nom ADRESSE [prouvee]` (genre `bsr`, `bra`, `lit`, `litw`, `mova`, `rel` ;
  `prouvee` : la cible est prouvée par `tests/mwshc` ou par `sdk_equiv`). Aucun octet ni
  désassemblage du kit ou de l'image : noms, adresses, décalages.
- `tests/mwshc/sdk/equiv_contre.equiv` : contre-épreuves écrites à la main (`// @refuse ADDR nom`).

### Commandes

- `python3 tools/sdk_equiv.py` : comptes. `--write` : réécrit les `.equiv` (garde
  `equiv_contre.equiv`). `--report FICHIER` : verdict de chaque candidat (CSV ; pour les refus,
  écarts sur la partie commune).
- `--check` : les fichiers sur disque sont ceux de la règle ; les contre-épreuves sont refusées ;
  trois mutations synthétiques sont refusées. Code 1 sinon. Sans aucune bibliothèque : sauté
  (code 0). Un fichier dont une `@library` manque est sauté, comme dans `run_proofs.sh`.
  Sortie déterministe (deux `--write` successifs : identiques).

### `coverage.py`

Deux colonnes nouvelles : `sdk_equiv` (`59/4912`) et `sdk_equiv_bytes_pct` (`0.64`). Compte les
`@equiv` de `tests/mwshc/sdk/equiv_*.equiv` dans `sdk_text` et hors des `@addr` passantes : une
fonction prouvée plus tard à l'octet quitte `sdk_equiv` et n'est comptée qu'une fois. Jamais
ajouté à `sdk_matched`. `coverage-history.csv` non touché (`--no-append`) : la prochaine passe
ajoutera les deux colonnes par l'outil (en-tête réécrit une fois, cellules anciennes vides).

README : une phrase dans la ligne d'état (`sdk_equiv` à part, lien vers ce document).

## 2. Liste (59)

| Bloc | Bibliothèque | Fonctions |
|---|---|---|
| mwSfd (40) | R10.1 `Hitachi/sofdec.lib` (`mwsfd`, `mwsfdsub`) | `mwSfdDestroy`, `mwSfdStartFname`, `mwSfdStartMem`, `mwSfdStartSj`, `mwSfdStopDec`, `mwl_ChkDispTime`, `mwlSfdExecDecSvrPrep`, `mwSfdExecDecSvrHndl`, `mwsfd_fx_callback`*, `mwPlyExecDrawSvr`*, `mwSfdExecServer`*, `mwSfdVsync`* (tranche 0x60), `mwSfdStartFrame`*, `mwSfdGetTime`*, `mwPlySetFastHalfpel`, `mwPlySetAdjustY16`, `mwPlySetMat`* (tranche 0x2A), `mwPlySetDispPos`, `mwPlySetDispSize`*, `mwPlySetBright`, `mwPlySetBrightOfst`, `mwPlySetDispZ`*, `mwSfdSetOutVol`, `mwSfdGetOutVol`, `mwSfdSetOutPan`, `mwSfdGetOutPan`, `mwPlySetIpicOnly`, `mwPlySetNeverSkip`, `mwPlyEntryDecExecCb`, `mwPlyEntryDecSkipCb`, `mwPlySetCompoMode`, `mwPlySfdFinish`, `mwPlySfdDestroy`*, `mwPlySfdStandby`*, `mwPlySfdStart`*, `mwPlySfdStop`*, `mwPlySfdGetWritePtr`, `mwPlySfdAddWritePtr`, `mwPlySfdIsEndDec`, `mwPlySfdSjCopyToSfd` |
| syRtc (7) | R10.1 `Hitachi/shinobi.lib` (`sg_syRtc`) | `syRtcGetDate`, `syRtcSetDate`, `syRtcGetAndCheckCount`, `syRtcAicaSetWriteFlag`, `syRtcAicaSetDateLo`, `syRtcAicaSetDateHi`, `syRtcMakeDayOfWeek` |
| ntTcp (4) | R10.1 `Hitachi/tcp.lib` (`pd_ftp`, `tcp`) | `pd_receiver1`, `pd_receiver2`, `TCP_TcbDelete`, `TCP_Drop` |
| syDds (2) | R10.1 `Hitachi/sg_syDds.lib` | `syDdsSetAppDir`, `syDdsSetAppTno` |
| syExtChk (3) | R11b `Gnu/libshinobi.a` (`sg_exck_.obj.elf`) | `syExtChkClearG2TimeOut`, `syExtChkConnectSyncDev`, `syExtChkDisableInterrupt` (tranche 0x56) |
| ETD (3) | R11b `Gnu/libNexGen.a` (`ngos_ETD_MISC.obj.elf`) | `ETD_G2Read8`, `ETD_G2Read16`, `ETD_G2Read32` (tranche 0x24) |

`*` : classées « autre version » par docs/235 lot 5 ; elles n'en diffèrent que par des littéraux
de pool partagé (valeur égale ou même nom de données) ou des `mov.w`. Mots différents vérifiés :
24 `bsr`, 4 `bra`, 81 `lit`, 23 `litw`, 1 `mova`, 5 `rel` (fichiers `.equiv`).

Les 40 « appels par nom » de docs/235 entrent toutes, avec la règle de `bin/bsrname.py --pool`
resserrée (mots égaux à cible extérieure vérifiés, relocations nommées vérifiées, `bt`/`bf`).
`mwPlyGetBright` et `mwPlyGetBrightOfst` (6 octets, « OK » dans `bsrname-pool.txt`) restent
refusées : moins de 8 octets (refus `court`), l'ancrage leur est contraire (docs/235).

## 3. Contre-épreuves

Réelles (`tests/mwshc/sdk/equiv_contre.equiv`, toutes refusées par `--check`) :

| Fonction | Écart |
|---|---|
| `mwlSfdSleepDecSvr` 8C34EC78 | `mov.l` vers r2 dans le membre, r1 dans l'image (+0, +2) |
| `syG2DmaSetPrm` 8C37AC9C | `mov #imm` de valeurs différentes (+42, +58) |
| `mwPlyInitSfdFx` 8C34FCE6 | mot de pool constant différent (+D8) |
| `mwSfdPause` 8C34F0F0 | branchements internes décalés, code différent dès +3A |
| `syRtcDbgSetLogAddr` 8C37A86C | littéraux vers d'autres noms : l'image lit 8C5782B8 là où le membre lit `_sygRtcDbgLogMax` (voir § 5, point 2) |

Synthétiques (faites par `--check` sur une copie en mémoire de l'image, première fonction
acceptée qui s'y prête, ici `mwSfdDestroy`) : un opcode ordinaire modifié (+0), un `bsr` redirigé
vers la fonction suivante (+E, autre nom), un littéral de pool partagé augmenté de 4 (+1E). Les
trois sont refusées.

## 4. Revue des « autre version » (58 lignes) et des autres restes

Classement de `scratch/p131/lot5/sdk-rest-classes.csv` (58 lignes `version` ; le tableau de
docs/235 dit 60) relu avec `--report` (`scratch/p132/lot3/version-review.csv`) :

| Verdict | Nombre | Fonctions |
|---|---:|---|
| Entrent dans `sdk_equiv` | 13 | marquées `*` au § 2 |
| Littéraux vers des données sans nom de bibliothèque dans `globals.csv` | 9 | `mwPlySfdErrFunc`, `mwPlySfdCreateSj`, `mwPlyResetSfdFx`, `pd_ftp_send`, `pd_ftp_close`, `pd_ftp_getaddr`, `pd_receiver_1st`, `pd_receiver_2nd` (noms `analysis` : `mwply_sfd_err_count` pour `_mwg_sfd_errcnt`, `tcp_packet_queue` pour `_tcp_que_tbl`…) ; `AT_apiCall` (statique CSG+0x24) |
| Littéraux vers une statique de données sans symbole (`gdfs_` DSG+0) | 4 | `gdFsSetGlobalErrG`, `gdFsOpenG`, `gdFsOpenRangeG`, `gdFsExecServerG` (tous lisent 8C40C8D0) |
| Littéraux vers un autre nom | 2 | `syRtcDbgSetLogAddr`, `syRtcDbgWriteLog` |
| Appel vers une statique sans symbole | 4 | `TCP_TimerExpire` (`bsr` vers `tcp_update_rto`, statique dans l'étendue de `_TCP_Rawsend`) ; `gdFsInitG`, `gdFsReinitG`, `gdFsLoadDirG` (R11b ELF : `bra`/`bsr` vers une statique) |
| Vrai code différent | 26 | registres, immédiats, pools, branchements internes, longueur (relocations décalées) : `mwPlyCreateSofdec`, `mw_sfd_start_ex`, `mwSfdExecDecServer`, `mwlSfdSleepDecSvr`, `mwSfdExecTexSvrHndl`, `mwPlyExecTexSvr`, `mwSfdPause`, `mwPlySfdInit`, `mwPlySfdCreate`, `mwPlySetAudioSw`, `mwPlyInitSfdFx`, `mwPlyFinishSfdFx`, `gdFsGetStatG`, `gdFsReadWG`, `syRtcAicaGetCount`, `syRtcMakeAgeOfMoon`, `syG2DmaOpen`, `syG2DmaSetPrm`, `syG2Read`, `pd_ftp_init`, `pd_ftp_open`, `TCP_Rawsend`, `INI_AllocateBuffer`, `AT_init`, `TcpIntervalTimerTaskFunc`, `AT_disp` |

Total : 13 + 9 + 4 + 2 + 4 + 26 = 58. `syG2Read` (meilleur candidat R11b ELF) diffère par deux
mots de pool.

Autres classes : `syExtChk` 3 entrent sur 7 (les 4 autres : taille, pool, littéraux,
branchements) ; `dl`/`ETD` 3 sur 41 (les autres : code différent de `libNexGen.a` R11b, ou aucun
membre) ; statiques sans symbole (8), lanceur (2), coïncidence (1), courtes (2) et
`njTexMemCopy` (borne) : refusées, sans changement.

Les 101 refus et leurs écarts sont dans `sdk-equiv-report.csv` (brouillon).

## 5. Limites et points à trancher

1. **Noms de données** : 8 fonctions n'entrent pas parce que `globals.csv` porte un nom
   d'analyse à l'adresse où la bibliothèque a un symbole (`mwply_sfd_err_count` /
   `_mwg_sfd_errcnt`, `pd_ftp_handle1` / `_pf_hndl_arp`, `tcp_packet_queue` / `_tcp_que_tbl`,
   `pd_recv_buffer` / `_pf_ifnum`…) ou rien (`_pd_disp`). Des lignes `sdk-reloc` à ces adresses
   (méthode de docs/235 lot 5) les feraient entrer sans changer la règle. Hors de mon lot
   (`globals.csv`).
2. **`sygRtcDbgLogAddr`** (8C5782B8, `sdk-reloc`) : le membre R10.1 `sg_syRtc`, dont le code
   est le même, lit `_sygRtcDbgLogMax` à cette adresse et `_sygRtcDbgLogAddr` en 8C5782B4
   (`globals.csv` : `sygRtcChangeStatFlag`). Décalage de 4 dans les lignes `sdk-reloc`, ou BSG
   d'une autre version. À vérifier par la base de BSG de `sg_syRtc` ; gardé en contre-épreuve.
3. **Statiques sans symbole** (`gdfs_` DSG+0, `tcp_update_rto`) : vérifiables seulement par la
   base de section (relocations de fonctions identiques) ; la règle « par nom » ne le fait pas.
4. **`mova`** : seule la forme `mova` + `fmov.s @r0` est admise, sur 4 octets (SHC simple
   précision, FPSCR.SZ = 0 supposé). Toute autre `mova` vers l'extérieur est refusée.
5. **Tranches** : quatre fonctions (`mwSfdVsync`, `mwPlySetMat`, `syExtChkDisableInterrupt`,
   `ETD_G2Read32`) sont comparées jusqu'au début suivant ; la suite du membre (statique placée
   ailleurs dans l'image) n'est pas prouvée. Leurs cibles PC-relatives au-delà sont vérifiées.
6. **Cible prouvée de préférence** : la règle exige le même nom, pas une cible prouvée. 68 des
   103 mots nommés (`bsr`, `bra`, `lit`, `rel`) visent une fonction prouvée (`prouvee` dans les
   `.equiv`) ; les autres visent une donnée de `globals.csv` ou une fonction nommée non prouvée.
7. **Intégration** : ajouter `python3 tools/sdk_equiv.py --check` à `tools/rebuild.sh` (à côté de
   `check_bodies.py`). Non fait : `rebuild.sh` n'est pas dans mon lot. Si les noms de
   `functions.csv` changent à une passe, `--check` le dira ; relancer `--write`.
8. **Choix du membre** : la règle préfère le moins de mots différents. Une fonction acceptée par
   deux kits peut changer de fichier si un kit manque ; `--check` saute alors le fichier.

## Auto-contrôle (graine 2026)

`scratch/p132/lot3/bin/selfcheck.py` : 20 `@equiv` tirées au hasard, relues sans
`sdk_equiv.py`. Le membre est relu par `sysrof.functions` (SYSROF) ou `mw_compare.parse_object`
(ELF). Les mots différents hors relocations doivent être exactement ceux du fichier. Pour un
`bsr`/`bra`, la cible décodée doit être l'adresse listée, au nom de `functions.csv`. Pour un
`lit`, la valeur lue doit être l'adresse listée, au nom de `functions.csv`/`globals.csv`
(décalage compris). Premier passage : 18/20 (`mwSfdGetTime`, `mwPlySetMat` : littéral
`_mwg_sfd_build` plus un décalage, non affiché). L'outil écrit depuis `nom+0xOFF` ; second
passage **20/20**, puis 59/59 sur toutes les entrées.

## Écarts

- Aucune variante, aucun `permute.py` ; balayages de script sous 300.
- Aucun processus tué. `coverage-history.csv` non modifié (`--no-append`).

## Fichiers modifiés

- `tools/sdk_equiv.py` (nouveau).
- `tools/coverage.py` : colonnes `sdk_equiv`, `sdk_equiv_bytes_pct`, aide.
- `tests/mwshc/sdk/equiv_katana_sofdec.equiv`, `equiv_katana_shinobi.equiv`,
  `equiv_katana_tcp.equiv`, `equiv_katana_sg_syDds.equiv`,
  `equiv_katana_r11b_libshinobi.equiv`, `equiv_katana_r11b_libNexGen.equiv` (générés),
  `equiv_contre.equiv` (à la main).
- `README.md` : une phrase dans la ligne d'état.
- Ce document.
- Pas touché : `tools/mw_compare.py`, `tools/sdk_library_proofs.py`, `symbols/`, docs/45.
