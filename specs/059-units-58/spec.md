# Feature Specification: Phase 60 — unités partielles (Opus, sans budget)

**Feature Branch**: `059-units-58`

**Created**: 2026-10-26

**Status**: Ready (phase 59 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 59)

- recompilation : 8 268 fonctions, 41,00 %, 930 unités ([162]) ; partielles à manques jamais
  tentés : `TWindowSubSymbolChat` (25), `TObjEneBm3Fly` (26), reste de `TBoss3VoloptP01`
  (constructeur, init, états, techniques) ; `TBoss2Mine` 38/40 (deux impasses).

## User Stories

1. **US1 — Partielles (P1)** : la liste ci-dessus, puis d'autres partielles à manques jamais
   tentés (nouveau recensement court), puis les plus grosses fonctions jamais tentées.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 41,5 % des octets recompilés ; ≥ 2 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
