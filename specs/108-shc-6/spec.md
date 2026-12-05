# Feature Specification: Phase 109 — îlots SHC, `near` restantes

**Feature Branch**: `108-shc-6`

**Created**: 2026-12-05

**Status**: Ready (phase 108 close)

**Input**: le lot d'essai de la phase 108 a rendu +72 fonctions.

## Contexte (fin de phase 108)

- Îlots SHC : 920 fonctions sur 1 153, 62,50 % des octets. Restent 209 `near` (48,4 Ko) et de
  l'assembleur manuscrit.

## User Stories

1. **US1 à US3 (P1, trois lots, fichiers disjoints)** : ASK (49 `near`) ; DRICAS (90) ; PPP, modem,
   réseau et libc (70). D'abord les `near` qui décalent leurs voisines.

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; les îlots montent (> 62,50 %).
- **SC-002** : ≥ 50 fonctions SHC recompilées.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [213].
