# Feature Specification: Phase 67 — unités partielles (Opus, sans budget)

**Feature Branch**: `066-units-72`

**Created**: 2026-10-30

**Status**: Ready (phase 66 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 66)

- recompilation : 8 591 fonctions, 45,11 %, 954 unités ([169]) ; partielles avancées en phase 66 :
  `TObjEneShark` 7/17, `TObjEneDimedian` 15/18, `TObjEneBeast` 15/17, `TWindowSubStatusDisp`
  15/18 ; unité `TOTrap` 17/68 (base déjà déclarée dans `TOTrapAncient01.cpp`) ; reste du
  recensement de [168] §4.

## User Stories

1. **US1 — Partielles (P1)** : finir Shark, Dimedian et Beast (constructeurs, rendus,
   chargements), puis `TOTrap`, puis le reste du recensement de [168] §4.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 45,6 % des octets recompilés ; ≥ 2 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
