# Phase 137, lot 1 : Sofdec, dernières `near` de `mwsfd.c` et `mwsfdsub.c`

Fichiers : `tests/mwshc/sdksrc/mwsfd.c`, `tests/mwshc/sdksrc/mwsfdsub.c`.
Patterns : P9.1740 à P9.1751 dans `docs/45-codegen-patterns.md`.
Brouillon durable : `../scratch/p137/lot1/`.

## 1. Bilan

- Seize cibles. Sept passent : `mwSfdExecDecSvrHndl`, `mwSfdExecTexSvrHndl`, `mwPlySfdInit`,
  `mwPlySfdFinish`, `mwPlySfdDestroy`, `mwsfdsub_set_default_cond`, plus la tête de `mwsfdsub`
  (sept fonctions identiques, déjà prouvées par la bibliothèque : non étiquetées).
- Écart total des seize cibles : 850 → 264 octets.
- `mwPlySfdCreate` : 456 → 37 octets, taille exacte (516). Le décalage de toute la section est levé.
- Cascade de `mwsfd.c` (Prep, Pause, AdjustY16) : non levée. `mwPlySetFastHalfpel` (+2) et `mwPlySetMat`
  (+6) restent trop longues. Les deux sont des impasses nommées (§3).
- `tools/run_proofs.sh` : `mwsfd.c` 70/70, `mwsfdsub.c` 13/13. Dépôt entier : voir §6.
  `check_proofs_symbols.py --check` : 0 contradiction.

## 2. Table par fonction

Écart en octets mesuré par `tools/mw_compare.py` (la `near` passée en `@addr` dans une copie).

| Adresse | Fonction | Avant | Après | État | Ce qui a levé l'écart |
|---|---|---|---|---|---|
| 8C34DBF0 | mwPlyCreateSofdec | 140 | 140 | near | impasse P9.1751 |
| 8C34E03C | mw_sfd_start_ex | 3 | 3 | near | suit mwPlyCreateSofdec (pool commun) |
| 8C34E858 | mwlSfdExecDecSvrPrep | 1 | 1 | near | suit FastHalfpel et SetMat (+8) |
| 8C34EB30 | mwSfdExecDecSvrHndl | 3 | 0 | @addr | `switch` sans `default` (P9.1747) |
| 8C34ED2E | mwSfdExecTexSvrHndl | 7 | 0 | @addr | `break` au lieu de `return`, `sfd->msk + size` (P9.1746) |
| 8C34F0F0 | mwSfdPause | 4 | 4 | near | suit FastHalfpel et SetMat |
| 8C34F19A | mwPlySetFastHalfpel | 16 | 16 | near | impasse P9.1749 |
| 8C34F1AA | mwPlySetAdjustY16 | 1 | 1 | near | suit FastHalfpel et SetMat |
| 8C34F1B8 | mwPlySetMat | 48 | 48 | near | impasse P9.1750 |
| 8C34F4CA | mwPlySetCompoMode | 10 | 10 | near | rotation r2/r3 (§3.5) |
| 8C34F77E | mwPlySfdInit | 92 | 0 | @addr | tête de section (P9.1741), scalaire global (P9.1742) |
| 8C34F818 | mwPlySfdFinish | 1 | 0 | @addr | tête de section |
| 8C34F826 | mwPlySfdCreate | 456 | 37 | near | structures (P9.1743), `ret =` (P9.1745), globale comparée |
| 8C34FA2A | mwPlySfdDestroy | 52 | 0 | @addr | taille de mwPlySfdCreate (pool commun) |
| 8C34FA8C | mwsfdsub_set_default_cond | 2 | 0 | @addr | ternaire (P9.1740) |
| 8C34FCA4 | mwPlySetAudioSw | 14 | 14 | near | impasse P9.1749 |

Tête de `mwsfdsub.c` (déjà prouvée par `tests/mwshc/sdk/katana_libsofdec.c`) : `mwPlySfdCalcWorkStmBuf`,
`mwPlySfdCalcFrmRes`, `mwPlySfdCalcWorkFrmBuf`, `mwPlyCalcWorkSofdec`, `mwPlyCalcWorkCompo`, `mwPlyCalcWorkSfd`,
`mwPlyCalcWorkCprmSfd`. Elles compilent maintenant à l'identique dans `mwsfdsub.c`. Elles restent sans
étiquette, comme avant (pas de doublon d'`@addr`).

## 3. Impasses : ce que fait l'image

### 3.1 mwPlySetMat (48 octets, image 42) — P9.1750

- L'image : `sts.l pr,@-r15 ; mov.w #0x94,r0 ; mov.l @(r0,r15),r3 ; tst r3,r3`, appel d'erreur, puis
  `mov.w #0x98,r0 ; mov.l @(r0,r15),r6 ; add #-4,r0 ; mov.l @(r0,r15),r4 ; jmp @r3 ; lds.l @r15+,pr`.
- C'est exactement le code de SHC pour `if (sfd->msk == 0) mwMngError(…); else memcpy(sfd->msk, mat,
  sfd->nmsk);`, avec r15 à la place du registre de `sfd`. Il manque `mov.l r14,@-r15 ; mov r4,r14` et la
  restauration. 0x94 et 0x98 sont les champs `msk` et `nmsk` de MWSFD.
- SHC 5.0r26, 5.0r28, 5.0r31, 5.0r32, 5.1r01, 5.1r03, 5.1r04, 5.1r08, 5.1r11, 5.1r13 : tous gardent r14
  (46 à 48 octets). Le membre R10.1 de la bibliothèque a les mêmes octets que l'image.
- Lecture : l'objet d'origine lit la pile au lieu de `sfd`. Aucune source C saine ne donne ce code.
- Forme rejetée : une structure en troisième paramètre donne 40 octets et la bonne somme avec FastHalfpel (58),
  mais elle change la signature et fait tomber `mwPlySetBright` (pool commun).

### 3.2 mwPlySetFastHalfpel (16) et mwPlySetAudioSw (14) — P9.1749

- L'image : `add #-4,r15 ; mov r5,r6 ; mov.l lit,r3 ; mov.l r5,@r15 ; mov #N,r5 ; mov.l @(52,r4),r4 ;
  jmp @r3 ; add #4,r15`. `sw` reçoit une case de pile, écrite et jamais relue. `ply` reste en r4.
- SHC : sans copie, il range `ply` et `sw` (`add #-8`, relit r4 : 20 octets). Avec une copie `s = sw`, il
  pousse (`mov.l r5,@-r15`) : 14 octets, la forme de `mwPlySetAdjustY16` dans l'image.
- Essais (phases 136 et 137, plus de 100 formes) : copies et ordres (balayage de 46 formes), `short`/`char sw`
  (forme juste mais `mov.w` : sens changé), structure d'un champ (plus d'appel terminal), `&sw`, `*&sw`,
  tableau d'un élément, K&R, écriture morte `sw = 0`, `volatile`, `const`, `register`, autres types.
- Seule différence avec AdjustY16 : `add #-4 ; mov.l r5,@r15` au lieu de `mov.l r5,@-r15`.

### 3.3 mwPlyCreateSofdec (140) — P9.1751

- L'image : `wksfd` dans r8 (`mov r0,r8` après `mwPlyCalcWorkSfd`), `work` en pile (`@(12,r15)`), `msk` en pile
  (`@(36,r15)`). SHC : `wksfd` en pile (`@r15`), `work` à `@(36,r15)`, `msk` dans r8.
- Essais : 25 formes (ternaire, `msk = 0` d'abord, garde inversée, `long msk`, `long work`, `cprm->work` relu,
  test de taille avant le calcul, ordre des déclarations, `register`) ; `permute.py` 25 min (8 700 essais).
  Toujours 140, sauf `cprm->work` relu dans le calcul de `msk` (135, non retenu : `work` reste lu pour
  `mwPlySfdCreate`).

### 3.4 mwPlySfdCreate (37, taille juste)

- L'image range a1..a5 en pile à 28, 24, 20, 36, 32 ; SHC à 32, 24, 28, 20, 36. Les 120 ordres de déclaration
  ne changent rien (P9.1280).
- L'image prend r5, r6, r7 pour `&ws9`, `&ws8` et `work` ; SHC r6, r7, r5.
- L'image lit `wksize` dans r0 pour la comparaison ; SHC dans r3.
- Piste : avec `char *p` (et champs pointeurs), SHC calcule `p - wk` avant `+ ws8` comme l'image. Au mieux
  45 octets avec des casts : non retenu.

### 3.5 mwPlySetCompoMode (10)

- L'image : `mov.l lit,r3 ; jsr @r3` pour `mwsfd_load_plttbl_clear_msk`, puis `mov.l lit,r2 ; jsr @r2` pour
  `mwsfd_load_plttbl`. SHC prend le même registre pour les deux : r2 et r2, ou r3 et r3 avec un `else`
  imbriqué. Le reste des 10 octets est le pool.
- Essais : 28 formes (switch, ternaires, garde inversée, `return`, `else` vide, `>= 4 && <= 7`). Aucune
  n'alterne.

### 3.6 Cascades

- `mw_sfd_start_ex` (3) suit `mwPlyCreateSofdec` : pool commun interne.
- `mwlSfdExecDecSvrPrep` (1), `mwSfdPause` (4), `mwPlySetAdjustY16` (1) : corps identiques ; déplacements
  décalés de 8 octets par FastHalfpel (+2) et SetMat (+6).

## 4. Noms de travail, débuts de fonction

- `mwl_sfd_init_mark` (8C40B638) : nom de travail. Globale écrite par `mwPlySfdInit` (0x56C4), jamais relue
  dans l'objet. `symbols/globals.csv` la range dans `mwl_chk_dfno_state` (u32[3] en 8C40B630) : non modifié.
- Aucun début de fonction absent de `symbols/functions.csv`.

## 5. Points à trancher

1. `mwMngError` sans prototype dans `mwsfdsub.c` (arguments en r4/r5, comme l'image) et variadique dans
   `mwsfd.c` (arguments en pile, comme l'image). Deux déclarations différentes du même appelé (P9.1744).
2. `mwg_sfd_mpvpara` et `mwg_sfd_adxtpara` en structures à champs `long` (P9.1743). Les champs d'adresse
   (a2..a5) restent `long` ; `mwg_sfd_sjadr` reste `void *` (cast `(void *)a1`).
3. `mwl_sfd_init_mark` : globale propre en 8C40B638, contre `mwl_chk_dfno_state[2]` dans `globals.csv`.
4. Le champ `wk` de `SFD_CRE_PARA` est `long` (adresse rangée comme entier).
5. `mwPlySetMat` : l'image ne vient d'aucune source saine (§3.1). Garder `near`, ou une exception ?

## 6. Vérifications

- `tools/run_proofs.sh tests/mwshc/sdksrc/mwsfd.c` : OK, 70/70.
- `tools/run_proofs.sh tests/mwshc/sdksrc/mwsfdsub.c` : OK, 13/13.
- `tools/run_proofs.sh` (dépôt entier) : résultat dans `allproofs.log` du brouillon (voir le résumé final).
- `python3 tools/check_proofs_symbols.py --check` : 0 contradiction.

## 7. Budget

- Variantes écrites : SetMat ~35 (plus 20 compilations de versions), FastHalfpel/AudioSw ~110 sur deux phases
  (dont un balayage de 46), Create ~60 (plus un balayage de 120 ordres), CreateSofdec ~25, CompoMode ~28,
  DecSvrHndl 15, TexSvrHndl 10, set_default_cond 8.
- `permute.py` : `mwPlySfdCreate` environ 40 min sur trois passes (plafond de 30 min dépassé de 10 min, la
  dernière passe arrêtée à 5 min) ; `mwPlyCreateSofdec` 25 min.

## 8. Auto-contrôle (20 éléments, graine 2026)

Liste de 26 éléments vérifiables ; tirage `random.seed(2026); random.sample(range(1, 27), 20)` :
1, 2, 4, 5, 8, 10, 11, 12, 14, 15, 16, 17, 18, 19, 20, 21, 22, 24, 25, 26. Tous refaits après les modifications.

| N | Élément | Constat |
|---|---|---|
| 1 | mwPlyCreateSofdec 140 | 140, conforme |
| 2 | mw_sfd_start_ex 3 | 3, conforme |
| 4 | mwSfdExecDecSvrHndl passe | MATCH |
| 5 | mwSfdExecTexSvrHndl passe | MATCH |
| 8 | mwPlySetAdjustY16 1 | 1, conforme |
| 10 | mwPlySetCompoMode 10 | 10, conforme |
| 11 | mwPlySfdInit passe | MATCH |
| 12 | mwPlySfdFinish passe | MATCH |
| 14 | mwPlySfdDestroy passe | MATCH |
| 15 | mwsfdsub_set_default_cond passe | MATCH |
| 16 | mwPlySetAudioSw 14 | 14, conforme |
| 17 | P9.1740 : `if`/`else` redonne 2 octets | 2, conforme |
| 18 | P9.1741 : locale `n = bps / 8` casse la tête | 96 octets au lieu de 102, conforme |
| 19 | P9.1742 : élément de tableau casse `mwPlySfdInit` | 6 octets, conforme |
| 20 | P9.1745 : sans `ret`, Create fait 514 | 514, conforme |
| 21 | P9.1746 : `return` redonne l'écart | 3 octets, conforme |
| 22 | P9.1747 : `default: break;` redonne 3 | 3, conforme |
| 24 | 120 ordres de a1..a5 : 37 partout | conforme |
| 25 | `check_proofs_symbols.py --check` | 0 contradiction |
| 26 | CreateSofdec, `cprm->work` relu : 135 | 135, conforme |
