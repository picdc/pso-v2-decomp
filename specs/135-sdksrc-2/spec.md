# Feature Specification: Phase 136 — `sdk_text` en source C, par objet ; symboles et bornes

**Feature Branch**: `135-sdksrc-2`

**Created**: 2026-12-11

**Status**: Ready (phase 135 close)

**Input**: docs/239. La source C compilée par SHC 5.1r13 prouve les fonctions de `sdk_text` d'une autre
version (`sdk_src` : 72). Restent hors des trois indicateurs : 38 fonctions (`near` de `sdksrc/` et objets
non tentés : tête de mwsfd, gdfs, `TCP_Rawsend`). Les 51 fonctions de `sdk_equiv` peuvent aussi passer en
source C, preuve plus forte. Un objet se prouve en un seul fichier.

## User Stories

1. **US1 (P1)** : Sofdec (lot 1) : objets mwsfd (34 fonctions de `sdk_equiv`, `near` de `mwsfd.c` et
   `mwsfdsub.c`, objet de tête non tenté).
2. **US2 (P1)** : Shinobi (lot 2) : gdfs, syExtChk, syDds, syG2.
3. **US3 (P1)** : réseau (lot 3) : TCP (`tcp_disp`, `TCP_*`, `AT_*`), pilote LAN (`dl_*`, `ETD_*`).
4. **US4 (P2)** : symboles et bornes (lot 4) : `proof_starts` lit `sdksrc/`, débuts manquants, noms de
   travail des preuves versés dans `globals.csv` avec preuve.

## Success Criteria

- **SC-001** : fonctions prouvées en hausse, sinon impasses documentées ; 0 échec, 0 contradiction ;
  point fixe.
- **SC-002** : bilan dans [240].
