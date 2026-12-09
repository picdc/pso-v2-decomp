# Feature Specification: Phase 132 — P8.2960 sur les `near`, constructeurs sans artifice, `sdk_text` à appels près

**Feature Branch**: `131-near-13`

**Created**: 2026-12-09

**Status**: Ready (phase 131 close)

**Input**: docs/235. Un pragma `opt_*` agit sur la fonction précédente (P8.2960) : les diagnostics de
pragmas des phases passées visaient la voisine. La copie chaînée de `max_tp` (P8.2961) retire les
lectures mortes de deux constructeurs, sans encore passer. 40 fonctions de `sdk_text` ont le même
code que leur membre, à appels (`bsr`/`bra`) et littéraux de pool partagés près.

## User Stories

1. **US1 (P1)** : P8.2960 sur les 40 `near` du jeu (lot 1) : remesurer les voisines des zones de
   pragmas retirées en phase 127 ; relire 8C17BAE0 et 8C095BD4 (P8.326) ; chercher en source
   ordinaire l'effet d'un `opt_*` posé sur la fonction suivante.
2. **US2 (P1)** : constructeurs d'ennemis (lot 2) : P8.2961 et ses variantes sur les 16 constructeurs
   à `(void)`, pour une forme identique sans artifice.
3. **US3 (P2)** : `sdk_text` (lot 3) : indicateur séparé `sdk_equiv` pour les fonctions de même code à
   appels et littéraux vérifiés par nom près ; `sdk_matched` reste identique à l'octet.
4. **US4 (P2)** : SHC restantes et restes de données (lot 4).

## Success Criteria

- **SC-001** : fonctions prouvées ou artifices en baisse, sinon impasses documentées ; 0 échec,
  0 contradiction ; point fixe.
- **SC-002** : bilan dans [236].
