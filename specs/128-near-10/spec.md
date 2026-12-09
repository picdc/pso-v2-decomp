# Feature Specification: Phase 129 — `near` par d'autres formes, suffixe `L`, NETSDK104, bornes de `sdk_text`

**Feature Branch**: `128-near-10`

**Created**: 2026-12-09

**Status**: Ready (phase 128 close)

**Input**: docs/232. Les baisses du jeu viennent de `permute.py` lancé depuis une autre forme puis
réduit (P8.2801). En SHC, `28L` empêche une fusion de lectures (P9.1440) : piste pour les îlots
SSLeay. NETSDK104 (bibliothèques Hitachi SYSROF de 1999 : ASK, PPP, MODEM, DNS…) est hors dépôt dans
`tools/external/netsdk104/`. `sdk_text` : un faux début (8C3856F0) et trois débuts absents (+15
attendus) ; un nom faux (8C356BD8).

## User Stories

1. **US1 (P1)** : `near` du jeu (lots 1 et 2) par d'autres formes de départ et réduction (P8.2801).
2. **US2 (P1)** : `near` SHC (lots 3 et 4) : lot 3 îlots SSLeay (`dricas_*`, suffixe `L`, P9.1440) ;
   lot 4 ASK, PPP, modem, libc Hitachi.
3. **US3 (P1)** : NETSDK104 (lot 5) : lecteur SYSROF, comparaison avec les îlots SHC et `sdk_text`,
   étiquette de bibliothèque si des fonctions sont identiques.
4. **US4 (P2)** : bornes et noms de `sdk_text` (lot 6).

## Success Criteria

- **SC-001** : fonctions prouvées en hausse ou impasses documentées ; 0 échec, 0 contradiction ;
  point fixe.
- **SC-002** : bilan dans [233].
