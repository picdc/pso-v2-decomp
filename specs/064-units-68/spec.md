# Feature Specification: Phase 65 — unités partielles (Opus, sans budget)

**Feature Branch**: `064-units-68`

**Created**: 2026-10-27

**Status**: Ready (phase 64 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 64)

- recompilation : 8 477 fonctions, 44,06 %, 948 unités ([167]) ; restent du recensement de
  [166] §4 : `TOTrapAncient01`, `TObjHMS_EZRope_Player`, `TObjEneBeast`, `TObjCityAirCar_Car` ;
  au-delà, aucun recensement à jour.

## User Stories

1. **US1 — Partielles (P1)** : la liste ci-dessus ; puis un nouveau recensement court des
   partielles à manques jamais tentés (absents de toute source et des docs 138 à 167), classées
   par octets manquants ; puis les plus petites de ce recensement.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 44,5 % des octets recompilés ; ≥ 3 partielles complétées ; recensement versé
  dans [168] §4 ; `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
