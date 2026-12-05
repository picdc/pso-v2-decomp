# Feature Specification: Phase 110 — îlots SHC, petits écarts

**Feature Branch**: `109-shc-7`

**Created**: 2026-12-05

**Status**: Ready (phase 109 close)

**Input**: suite des phases 108 (+72) et 109 (+87) sur les îlots SHC.

## Contexte (fin de phase 109)

- Îlots SHC : 1 007 fonctions sur 1 153, 72,48 % des octets. Restent 122 `near` (34,9 Ko) et 24 fonctions
  hors `near` (2,4 Ko, surtout de l'assembleur manuscrit).

## User Stories

1. **US1 et US2 (P1, deux lots, fichiers disjoints)** : ASK et DRICAS ; PPP, modem, réseau et libc.

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; les îlots montent (> 72,48 %).
- **SC-002** : ≥ 30 fonctions SHC recompilées.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [214].
