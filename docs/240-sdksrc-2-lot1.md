# 240 — Phase 136, lot 1 (US1) : Sofdec en source C (objets `mwsfd` et `mwsfdsub`)

_Chantier de la phase 136 (US1). Worktree `phase136-1`. 2026-12-11. Brouillon durable :
`pso/scratch/p136/lot1/` (`w.c` : source de travail de la section MwPly, `sub.c`, scripts `bin/`, sorties de
`permute.py` dans `perm/`, notes des `near` dans `tags_notes.txt`)._

## Bilan

- **Objet `mwsfd` écrit en entier** (section MwPly, 8C34D86C-8C34F57F, 80 fonctions, 0x1D14 octets), dans
  l'ordre de l'image. Les `bsr` internes et les pools partagés exigent la taille exacte de chaque fonction.
- **`mwsfd.c` : 68 fonctions identiques** (7 avant la phase). Section MwPly : 63 `@addr` sur 80, 17 `near`.
  Les sections `mwsfdifx` et MwMng restent identiques (5 fonctions).
- **34 fonctions de `sdk_equiv`** : 25 passent en source C (sortent de `sdk_equiv`, entrent dans `sdk_src` à
  la régénération des `.equiv`). 9 restent `near` : 6 dans `mwsfd.c`, 3 dans `mwsfdsub.c`.
- **Objet de tête (7 cibles de docs/239-sdksrc-1-lot2.md)** : 3 passent (`mwSfdExecDecServer`,
  `mwlSfdSleepDecSvr`, `mwPlyExecTexSvr`). 4 restent `near` : `mwPlyCreateSofdec` 140 (taille exacte),
  `mw_sfd_start_ex` 3, `mwSfdExecTexSvrHndl` 7, `mwSfdPause` 4.
- **31 fonctions déjà prouvées par la bibliothèque** (`sdk_matched`) passent aussi en C ; 7 restent `near`.
- **Deux débuts absents de `symbols/functions.csv`** prouvés : 8C34F32C `mwPlyGetDispZ`, 8C34F458
  `mwPlyGetNumDropFrm`.
- **`mwsfdsub.c`** : `mwPlySfdDestroy` passe en `void` (54 → 52). Les autres `near` ne bougent pas : la tête
  `mwPlySfdCalcWorkStmBuf` reste six octets trop courte (impasse de la phase 135).
- **Contrôles** : `tools/run_proofs.sh tests/mwshc/sdksrc/mwsfd.c` : 68 fonctions identiques, 155
  relocations sur 168 vérifiées ; `mwsfdsub.c` : 9 identiques ; tout le dépôt : 1425 fichiers, 0 échec.
  `check_proofs_symbols.py --check` : 0 contradiction.
- **Patterns de docs/45** : P9.1680 à P9.1692, avec treize lignes d'index rapide.

## Objets et fichiers

| Fichier | Objets de l'image | Fonctions | Identiques | `near` |
|---|---|---|---|---|
| `tests/mwshc/sdksrc/mwsfd.c` | `mwsfd` (MwPly 8C34D86C-8C34F57F), `mwsfdifx` (8C34FCD0-8C34FF8F), MwMng (8C36B654-8C36B65F) | 85 | 68 | 17 |
| `tests/mwshc/sdksrc/mwsfdsub.c` | `mwsfdsub` (8C34F580-8C34FCCF) | 22 | 9 étiquetées | 6 |

- Aucun fichier neuf : l'objet `mwsfd` était déjà ouvert dans `mwsfd.c` (un objet, un fichier).
- Les sections `mwsfdifx` et MwMng gardent leur source ; leurs types en double sont fusionnés avec ceux de la
  section MwPly (`MWSFD`, `&mwsfd_wk.obj[0]`).
- `mwsfd_wk` (8C5328A0) : `{ tête ; MWSFD obj[1] ; MWSFD_ERRST errst }`, 0x1CC octets ; `errst` est
  `mwsfd_error_callback_state` (8C532A60, déjà dans `globals.csv`).

## Compilateur et options

| Fichier | Versions qui passent | Gardé | Options |
|---|---|---|---|
| `mwsfd.c` | 5.1r03 à 5.1r13 (68/68) ; 5.0r31 et 5.1r01 : 64/68 | 5.1r13 | `-fpu=single -macsave=0 -size` |
| `mwsfdsub.c` | 5.1r03 à 5.1r13 (inchangé) | 5.1r13 | `-fpu=single -macsave=0` |

- **Changement d'options de `mwsfd.c`** (avant : `-fpu=single`). `-macsave=0` : l'image fait `mul.l` sans
  sauver `macl` (`mwPlyCalcCompoBufSize`, `mwSfdExecTexSvrHndl`, P9.40). `-size` : `mwPlyCreateSofdec` passe
  de 596 à 504 octets faux avant les formes, `mwlSfdExecDecSvrPrep` à 1 octet (P9.1688). Aucune fonction déjà
  prouvée ne tombe ; `mwsfdifx` et MwMng passent avec les deux options.
- `-size` ne change rien à `mwsfdsub.c`.
- `mwPlyCalcCompoBufSize` est exacte avec SHC 5.0r26 à 5.1r01, mais le reste de l'objet demande 5.1r03 et
  plus : `near` 3 (registre r3 au lieu de r2).

## Tableau par fonction

Indicateur avant : `sdk_matched` (prouvée par la bibliothèque), `sdk_equiv`, `sdk_src`, « aucun (tête) »
(cible non tentée de l'objet de tête), « début absent » (pas de ligne dans `functions.csv`). Écart :
mesure de `tools/mw_compare.py`, chaque `near` passée en `@addr` le temps de la mesure. Avant la phase, aucune
fonction de la section MwPly n'avait de `near` ; seules `mwPlyGetBright` et `mwPlyGetBrightOfst` avaient une
`@addr`.

### `mwsfd.c`, section MwPly

| Adresse | Fonction | Avant | Écart (octets) | Gardé |
|---|---|---|---|---|
| 8C34D86C | `mwPlyLock` | `sdk_matched` | 0 | `@addr` |
| 8C34D884 | `mwPlyUnlock` | `sdk_matched` | 0 | `@addr` |
| 8C34D89A | `mwPlySetVertexBuffer` | `sdk_matched` | 0 | `@addr` |
| 8C34D8A8 | `mwPlyCalcCompoBufSize` | `sdk_matched` | 3 | `near` |
| 8C34D8E0 | `mwPlySetDispMode` | `sdk_matched` | 0 | `@addr` |
| 8C34D94C | `mw_sfd_create_rnvmv` | `sdk_matched` | 1 | `near` |
| 8C34D9B6 | `mw_sfd_create_rnvalph` | `sdk_matched` | 2 | `near` |
| 8C34D9EC | `mwsfd_load_plttbl` | `sdk_matched` | 6 | `near` |
| 8C34DA24 | `mwsfd_load_plttbl_clear_msk` | `sdk_matched` | 2 | `near` |
| 8C34DA3E | `mwPlySetAlphTbl` | `sdk_matched` | 375 | `near` |
| 8C34DBF0 | `mwPlyCreateSofdec` | aucun (tête) | 140 | `near` |
| 8C34DF98 | `mwSfdDestroy` | `sdk_equiv` | 0 | `@addr` |
| 8C34E03C | `mw_sfd_start_ex` | aucun (tête) | 3 | `near` |
| 8C34E110 | `mwSfdStartFname` | `sdk_equiv` | 0 | `@addr` |
| 8C34E214 | `mwSfdStartMem` | `sdk_equiv` | 0 | `@addr` |
| 8C34E24E | `mwSfdStartSj` | `sdk_equiv` | 0 | `@addr` |
| 8C34E290 | `mwSfdStopDec` | `sdk_equiv` | 0 | `@addr` |
| 8C34E300 | `mwSfdStop` | `sdk_matched` | 0 | `@addr` |
| 8C34E342 | `mwSfdGetStat` | `sdk_matched` | 0 | `@addr` |
| 8C34E3B0 | `mwSfdSetErrCode` | `sdk_matched` | 0 | `@addr` |
| 8C34E3DE | `mwPlyGetMvFrm` | `sdk_matched` | 0 | `@addr` |
| 8C34E426 | `mwPlyGetMskFrm` | `sdk_matched` | 0 | `@addr` |
| 8C34E474 | `mwPlySetAsync` | `sdk_matched` | 0 | `@addr` |
| 8C34E4A8 | `mwPlyGetInputSj` | `sdk_matched` | 0 | `@addr` |
| 8C34E4AE | `mwPlyEntryFxCb` | `sdk_matched` | 0 | `@addr` |
| 8C34E4D0 | `mwPlyLinkStm` | `sdk_matched` | 0 | `@addr` |
| 8C34E51E | `mwPlyGetNumDecPool` | `sdk_matched` | 0 | `@addr` |
| 8C34E524 | `mwPlyGetNumTotalDec` | `sdk_matched` | 0 | `@addr` |
| 8C34E53A | `mwPlyGetNumTotalSkip` | `sdk_matched` | 0 | `@addr` |
| 8C34E550 | `mwPlyGetNumIbufRoom` | `sdk_matched` | 0 | `@addr` |
| 8C34E568 | `mwPlyGetNumDispWait` | `sdk_matched` | 0 | `@addr` |
| 8C34E586 | `mwPlyGetNumRend` | `sdk_matched` | 0 | `@addr` |
| 8C34E5A4 | `mwPlyGetRnvImg` | `sdk_matched` | 0 | `@addr` |
| 8C34E5AA | `mwPlyGetRnvMsk` | `sdk_matched` | 0 | `@addr` |
| 8C34E5B0 | `mwPlyGetNumLoadFrm` | `sdk_matched` | 0 | `@addr` |
| 8C34E5B8 | `mwl_AdjustDrawcb` | `sdk_matched` | 0 | `@addr` |
| 8C34E5C8 | `mwl_ply_draw_alph_cbfn` | `sdk_matched` | 0 | `@addr` |
| 8C34E644 | `mwl_ply_draw_cbfn` | `sdk_matched` | 0 | `@addr` |
| 8C34E6A0 | `mwl_ChkDfno` | `sdk_matched` | 0 | `@addr` |
| 8C34E6D8 | `mwl_ChkDispTime` | `sdk_equiv` | 0 | `@addr` |
| 8C34E788 | `mwl_DebugDispCb` | `sdk_matched` | 22 | `near` |
| 8C34E7E6 | `mwl_ply_disp_cbfn` | `sdk_matched` | 0 | `@addr` |
| 8C34E858 | `mwlSfdExecDecSvrPrep` | `sdk_equiv` | 1 | `near` |
| 8C34EACC | `mwl_sfd_dmy` | `sdk_matched` | 0 | `@addr` |
| 8C34EAD2 | `mwlSfdExecDecSvrPlaying` | `sdk_matched` | 0 | `@addr` |
| 8C34EB30 | `mwSfdExecDecSvrHndl` | `sdk_equiv` | 3 | `near` |
| 8C34EBC0 | `mwSfdExecDecServer` | aucun (tête) | 0 | `@addr` |
| 8C34EC78 | `mwlSfdSleepDecSvr` | aucun (tête) | 0 | `@addr` |
| 8C34ECD0 | `mwsfd_fx_callback` | `sdk_equiv` | 0 | `@addr` |
| 8C34ED2E | `mwSfdExecTexSvrHndl` | aucun (tête) | 7 | `near` |
| 8C34EF86 | `mwPlyExecTexSvr` | aucun (tête) | 0 | `@addr` |
| 8C34EFC2 | `mwPlyExecDrawSvr` | `sdk_equiv` | 0 | `@addr` |
| 8C34EFF2 | `mwSfdExecServer` | `sdk_equiv` | 0 | `@addr` |
| 8C34F044 | `mwSfdVsync` | `sdk_equiv` | 0 | `@addr` |
| 8C34F0A4 | `mwSfdStartFrame` | `sdk_equiv` | 0 | `@addr` |
| 8C34F0AC | `mwSfdGetTime` | `sdk_equiv` | 0 | `@addr` |
| 8C34F0F0 | `mwSfdPause` | aucun (tête) | 4 | `near` |
| 8C34F19A | `mwPlySetFastHalfpel` | `sdk_equiv` | 16 | `near` |
| 8C34F1AA | `mwPlySetAdjustY16` | `sdk_equiv` | 1 | `near` |
| 8C34F1B8 | `mwPlySetMat` | `sdk_equiv` | 48 | `near` |
| 8C34F1E2 | `mwPlySetDispPos` | `sdk_equiv` | 0 | `@addr` |
| 8C34F22E | `mwPlySetDispSize` | `sdk_equiv` | 0 | `@addr` |
| 8C34F27A | `mwPlySetBright` | `sdk_equiv` | 0 | `@addr` |
| 8C34F2E4 | `mwPlySetBrightOfst` | `sdk_equiv` | 0 | `@addr` |
| 8C34F320 | `mwPlyGetBright` | `sdk_src` | 0 | `@addr` |
| 8C34F326 | `mwPlyGetBrightOfst` | `sdk_src` | 0 | `@addr` |
| 8C34F32C | `mwPlyGetDispZ` | début absent | 0 | `@addr` |
| 8C34F332 | `mwPlySetDispZ` | `sdk_equiv` | 0 | `@addr` |
| 8C34F374 | `mwSfdSetOutVol` | `sdk_equiv` | 0 | `@addr` |
| 8C34F392 | `mwSfdGetOutVol` | `sdk_equiv` | 0 | `@addr` |
| 8C34F3B8 | `mwSfdSetOutPan` | `sdk_equiv` | 0 | `@addr` |
| 8C34F3D6 | `mwSfdGetOutPan` | `sdk_equiv` | 0 | `@addr` |
| 8C34F3FC | `mwPlySetIpicOnly` | `sdk_equiv` | 0 | `@addr` |
| 8C34F410 | `mwPlySetNeverSkip` | `sdk_equiv` | 0 | `@addr` |
| 8C34F424 | `mwPlyEntryDecExecCb` | `sdk_equiv` | 0 | `@addr` |
| 8C34F43E | `mwPlyEntryDecSkipCb` | `sdk_equiv` | 0 | `@addr` |
| 8C34F458 | `mwPlyGetNumDropFrm` | début absent | 0 | `@addr` |
| 8C34F488 | `mwPlySetVideoSw` | `sdk_matched` | 0 | `@addr` |
| 8C34F4C4 | `mwPlyGetVideoSw` | `sdk_matched` | 0 | `@addr` |
| 8C34F4CA | `mwPlySetCompoMode` | `sdk_equiv` | 10 | `near` |

### `mwsfdsub.c` (cibles du lot)

| Adresse | Fonction | Avant | Écart avant | Écart | Gardé |
|---|---|---|---|---|---|
| 8C34F77E | `mwPlySfdInit` | aucun (`near`) | 92 | 92 | `near` |
| 8C34F818 | `mwPlySfdFinish` | `sdk_equiv` | 1 | 1 | `near` |
| 8C34F826 | `mwPlySfdCreate` | aucun (`near`) | 456 | 456 | `near` |
| 8C34FA2A | `mwPlySfdDestroy` | `sdk_equiv` | 54 | 52 | `near` |
| 8C34FA8C | `mwsfdsub_set_default_cond` | aucun (`near`) | 2 | 2 | `near` |
| 8C34FCA4 | `mwPlySetAudioSw` | `sdk_equiv` | 14 | 14 | `near` |

## Formes trouvées

- **Copie `sfd = ply` du paramètre** (P9.1684) : `mwl_ply_draw_cbfn` 62 → 0, `mwl_ply_disp_cbfn`,
  `mwPlyGetMskFrm`, `mwPlySetDispPos`, `mwPlySetDispSize`, `mwl_ply_draw_alph_cbfn`.
- **Affectation en chaîne** (P9.1680, P9.404) : `sj = sfd->sjin = sfd->sj;` fait passer `mwSfdStartFname`
  (227 → 0) et recale `mwSfdDestroy`, `mwSfdStartMem`, `mwSfdStartSj`, `mwSfdStopDec`.
  `sfd->f9c = sfd->fa8 = -1;` donne la taille exacte de `mw_sfd_start_ex` et de `mwPlyCreateSofdec`.
- **Lecture avant le test de nullité** (P9.1681) : `mwPlyEntryDecExecCb` et `mwPlyEntryDecSkipCb` (22 → 0) ;
  leur taille recale sept voisines (`mwPlySetBrightOfst` à `mwPlySetNeverSkip`).
- **`if … else if …` vers le même appel** (P9.1682) et `sfdh = sfd->sfd = f(…)` (P9.1683) :
  `mwPlyCreateSofdec` 442 → 140, taille exacte.
- **Index gardé par une copie** (P9.1685) : `mwsfd_load_plttbl` (corps exact), `mwPlySetAlphTbl` (taille).
- **Boucle d'un tour** (P9.1686) : `mwPlyExecTexSvr`.
- **`if` imbriqués** (P9.1692) : `mwl_ChkDfno` 23 → 0.
- **Copies de `permute.py`** (P9.1690, formes ordinaires) : `mwSfdExecDecServer` (5 → 0),
  `mwSfdExecTexSvrHndl` (14 → 7), `mwl_DebugDispCb` (47 → 22, taille exacte, ce qui fait passer
  `mwl_ply_disp_cbfn`).
- **Autres formes** : `ret = f(); if (ret != 0)` (P9.1648) pour `SFD_GetTrHn` et `mwGscStart` ;
  `if ((frm->buf = f()) == 0) return 0;` (`mwPlyGetMvFrm`, `mwPlyGetMskFrm`) ; minimum en ternaire
  `n = (room > 1) ? 1 : room;` ; `switch` séparés `if (sw == 1) f(h, 4, 1); else f(h, 4, 0);`
  (`mwPlySetIpicOnly`, `mwPlySetNeverSkip`) ; `mwg_vcnt` `volatile` (variable d'interruption, P9.1645).

## Artifices signalés

- `mwSfdStartMem`, `mwSfdStartSj` : `long rsv[2];` jamais lu (cadre de 8 octets de plus dans l'image).
- `mwPlyCreateSofdec` : `memset(sfd, sizeof(MWSFD), 0)`, arguments inversés comme dans l'image (r5 = 0x1BC,
  r6 = 0). Le sens est celui de l'image : la mise à zéro ne fait rien. À trancher.
- Copies `t0 = t1a`, `sz = size`, `d = vcnt`, `val = sw` : formes ordinaires (règle commune), commentées.
  `d` est non signée (écart d'un compteur qui reboucle).

## Impasses

- **`mwPlySetMat`** (48, `sdk_equiv`) : l'image lit `msk` et `nmsk` en pile (entrée + 0x90 et + 0x94) et garde
  `mat` dans r5 (P9.1691). Six octets de trop ici ; ils décalent le `bsr` de `mwlSfdExecDecSvrPrep` vers
  `mwPlySetVideoSw` (1) et les pools de `mwSfdPause` (4) et `mwPlySetAdjustY16` (1).
- **`mwPlySetFastHalfpel`** (16) et **`mwPlySetAudioSw`** (14) : cadre `add #-4` puis `mov.l r5,@r15` avant
  le `jmp` (P9.1689). 30 formes ; `short` seul donne la taille (sens changé, rejeté).
- **Registres r2/r3** (P9.1662) : `mwSfdExecDecSvrHndl` 3, `mwPlySetCompoMode` 10 (2 dans le corps, le reste
  est le pool final), `mwSfdExecTexSvrHndl` 7, `mwPlyCalcCompoBufSize` 3.
- **`mwPlyCreateSofdec`** (140, taille exacte) : l'image garde `wksfd` dans r8 et `msk` en pile (sp+36) ; SHC
  fait l'inverse. 80 ordres de déclaration (deux balayages) et `permute.py` sans gain. Le pool interne de
  `mw_sfd_start_ex` (3) en dépend.
- **`mwPlySetAlphTbl`** (375, taille exacte) : l'image teste la fin des boucles sur le pointeur source et sur
  le compteur `i * 256` (`cmp/ge`) ; 22 formes sans gain. Le pool commun qu'elle porte décale
  `mw_sfd_create_rnvmv` (1), `mw_sfd_create_rnvalph` (2), `mwsfd_load_plttbl` (6),
  `mwsfd_load_plttbl_clear_msk` (2).
- **`mwl_DebugDispCb`** (22, taille exacte) : registres r1, r4, r6, r7 permutés autour de la soustraction.
- **`mwsfdsub`** : `mwPlySfdCalcWorkStmBuf` garde `bps / 8` dans r14 à travers `__divls` (phase 135) ; essais
  de la phase : `bps /= 8`, `register`, copie relue : sans effet. Tout ce qui suit dans la section est
  décalé (`mwPlySfdInit`, `mwPlySfdFinish`, `mwPlySfdCreate`, le pool de `mwPlySfdDestroy`).
  `mwPlySfdInit` : l'image place un pool au milieu de la fonction ; ici un seul pool à la fin.

## Débuts manquants et noms de travail

- Débuts absents de `symbols/functions.csv`, prouvés : 8C34F32C `mwPlyGetDispZ` (6 octets), 8C34F458
  `mwPlyGetNumDropFrm` (6 octets de code, puis le pool commun jusqu'à 8C34F488). Noms des membres `mwsfd` de
  la bibliothèque.
- Noms de travail absents de `symbols/globals.csv` : `mwsfd_wk` (8C5328A0, 0x1CC octets), `mwsfd_alphplt`
  (8C532ECC, palette de 256 octets), `mwl_dfno_skip_cnt` (8C40B634).
- Lignes CSV proposées (sans virgule dans les notes) : dans le brouillon, `csv_proposees.txt`.

## Plafonds

- `permute.py` : 11 lancers de 2 à 6 minutes (`mwSfdExecDecServer` : correspondance en 3 s). Aucun dépassement
  des 30 minutes par fonction.
- Variantes écrites : `mwPlyCreateSofdec` environ 100 (plafond atteint) plus deux balayages de 40 ordres de
  déclaration ; `mwPlyEntryDecExecCb` environ 30 ; les autres moins de 40. Balayages de script : au plus 40.

## Points à trancher

1. `memset` aux arguments inversés de `mwPlyCreateSofdec` : reproduit tel quel (sens de l'image).
2. `mwPlySfdDestroy` passe de `long` à `void` (P9.1687) : les appelants de `mwsfd.c` déclaraient déjà
   `void`.
3. `d` non signée dans `mwl_DebugDispCb` (justifiée par le rebouclage du compteur, gain 41 → 22).
4. Les deux débuts de fonction et les trois noms de travail à verser dans `symbols/`.
5. Les 25 fonctions de `sdk_equiv` passées en C : régénérer `tests/mwshc/sdk/equiv_katana_sofdec.equiv`.

## Auto-contrôle

- **Tout le dépôt** : `tools/run_proofs.sh` : 1425 fichiers, 0 échec, 0 erreur ; 15196 fonctions
  recompilées identiques, 4854 de bibliothèque ; 31 contre-épreuves échouent comme prévu.
  `tools/check_proofs_symbols.py --check` : 0 contradiction.
- **Fichiers du lot** : `mwsfd.c` 68/68 `@addr` ; `mwsfdsub.c` 9/9. Toutes les `near` passées en `@addr`
  dans une copie : 68/85 et 9/15, écarts égaux à ceux des étiquettes (86 lignes du tableau vérifiées contre
  les étiquettes du source : 0 écart).
- **Versions** : `mwsfd.c` 68/68 avec SHC 5.1r03, 5.1r04, 5.1r08, 5.1r11, 5.1r13 ; 64/68 avec 5.0r31 et
  5.1r01.
- **20 lignes tirées au hasard** (graine 2026, sur les 86 lignes des deux tableaux), remesurées par
  `tools/mw_compare.py` :

| Adresse | Fonction | Écart du doc | Écart remesuré | Gardé | Conforme |
|---|---|---|---|---|---|
| 8C34D86C | `mwPlyLock` | 0 | 0 | `@addr` | oui |
| 8C34DBF0 | `mwPlyCreateSofdec` | 140 | 140 | `near` | oui |
| 8C34E110 | `mwSfdStartFname` | 0 | 0 | `@addr` | oui |
| 8C34E24E | `mwSfdStartSj` | 0 | 0 | `@addr` | oui |
| 8C34E53A | `mwPlyGetNumTotalSkip` | 0 | 0 | `@addr` | oui |
| 8C34E568 | `mwPlyGetNumDispWait` | 0 | 0 | `@addr` | oui |
| 8C34E788 | `mwl_DebugDispCb` | 22 | 22 | `near` | oui |
| 8C34F044 | `mwSfdVsync` | 0 | 0 | `@addr` | oui |
| 8C34F0F0 | `mwSfdPause` | 4 | 4 | `near` | oui |
| 8C34F27A | `mwPlySetBright` | 0 | 0 | `@addr` | oui |
| 8C34F320 | `mwPlyGetBright` | 0 | 0 | `@addr` | oui |
| 8C34F326 | `mwPlyGetBrightOfst` | 0 | 0 | `@addr` | oui |
| 8C34F3B8 | `mwSfdSetOutPan` | 0 | 0 | `@addr` | oui |
| 8C34F3D6 | `mwSfdGetOutPan` | 0 | 0 | `@addr` | oui |
| 8C34F410 | `mwPlySetNeverSkip` | 0 | 0 | `@addr` | oui |
| 8C34F43E | `mwPlyEntryDecSkipCb` | 0 | 0 | `@addr` | oui |
| 8C34F458 | `mwPlyGetNumDropFrm` | 0 | 0 | `@addr` | oui |
| 8C34F4C4 | `mwPlyGetVideoSw` | 0 | 0 | `@addr` | oui |
| 8C34F4CA | `mwPlySetCompoMode` | 10 | 10 | `near` | oui |
| 8C34F826 | `mwPlySfdCreate` | 456 | 456 | `near` | oui |

20/20 conformes.
