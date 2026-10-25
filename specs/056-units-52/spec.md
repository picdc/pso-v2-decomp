# Feature Specification: Phase 57 — unités partielles (Opus, sans budget)

**Feature Branch**: `056-units-52`

**Created**: 2026-10-25

**Status**: Ready (phase 56 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 56)

- recompilation : 8 092 fonctions, 39,30 %, 922 unités, 261 partielles ([159]) ; 4 528 fonctions
  jamais tentées dans les partielles (869 ko) ; 17 partielles n'ont que des manques jamais tentés ;
  `TWindowSubSymbolChatPartsSet` : 8 fonctions jamais tentées (1 878 octets), les 4 premières
  prouvées du premier essai.

## User Stories

1. **US1 — Partielles (P1)** : finir `TWindowSubSymbolChatPartsSet` ; puis les 17 partielles
   dont tous les manques sont jamais tentés, les plus petites d'abord (chaque complétion compte) ;
   puis les plus grosses fonctions jamais tentées.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 39,7 % des octets recompilés ; ≥ 2 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
