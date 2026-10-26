# Feature Specification: Phase 59 — unités partielles (Opus, sans budget)

**Feature Branch**: `058-units-56`

**Created**: 2026-10-26

**Status**: Ready (phase 58 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 58)

- recompilation : 8 196 fonctions, 40,35 %, 928 unités ([161]) ; partielles dont tous les manques
  sont jamais tentés : `TItemMagSub`, `TOHangceilingCave01Base`, `TBoss2Mine`, `TBoss3VoloptP01`,
  `TWindowSubSymbolChat`, `TObjEneBm3Fly` ; `TOKurage` 10/11 (impasse de registres).

## User Stories

1. **US1 — Partielles (P1)** : la liste ci-dessus, des plus petites aux plus grosses, puis les
   plus grosses fonctions jamais tentées des partielles.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 40,8 % des octets recompilés ; ≥ 2 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
