# Feature Specification: Phase 137 — derniers `near` de `sdk_text` en source C ; symboles

**Feature Branch**: `136-sdksrc-3`

**Created**: 2026-12-11

**Status**: Ready (phase 136 close)

**Input**: docs/240. `sdk_src` 125, `sdk_equiv` 16. Restent hors de `sdk_matched` et `sdk_src` : 43 fonctions
de `sdk_text` (11 494 octets), toutes déjà écrites et mesurées en `near` dans `tests/mwshc/sdksrc/` ; 16
d'entre elles sont dans `sdk_equiv`. Dernière phase sur `sdk_text` avant la phase « architecture ».

## User Stories

1. **US1 (P1)** : Sofdec (lot 1) : 16 `near` de `mwsfd.c` et `mwsfdsub.c` (`mwPlySetMat`, `mwPlyCreateSofdec`,
   tête de `mwsfdsub`, registres).
2. **US2 (P1)** : gdfs (lot 2) : 9 `near` de `gdfs.c` ; `gdfs_mount_disc` (794 octets au lieu de 818) décale
   les autres.
3. **US3 (P1)** : réseau (lot 3) : 10 `near` `dl_*`, `TCP_Rawsend`, `TCP_Drop`.
4. **US4 (P2)** : Shinobi et symboles (lot 4) : 6 `near` de `syg2.c`, `sg_exck.c`, `sydds.c` ; noms de travail
   de gdfs versés dans `globals.csv` avec preuve ; signature de `mwPlyGetDispZ` (rend un flottant).

## Success Criteria

- **SC-001** : fonctions prouvées en hausse, sinon impasses documentées ; 0 échec, 0 contradiction ;
  point fixe.
- **SC-002** : bilan dans [241].
