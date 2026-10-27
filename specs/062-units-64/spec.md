# Feature Specification: Phase 63 — unités partielles (Opus, sans budget)

**Feature Branch**: `062-units-64`

**Created**: 2026-10-27

**Status**: Ready (phase 62 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 62)

- recompilation : 8 404 fonctions, 43,02 %, 942 unités ([165]) ; recensement restant ([165] §4) :
  `TWindowFukidasi`, `TeneFakeTecThunderEff`, `TTecZondeEff`, `TObjContainerIdo`, etc. ;
  `TOHealGeneral` 12/13 et `TEffStarLight2D` 10/11 en impasse de registres.

## User Stories

1. **US1 — Partielles (P1)** : la liste ci-dessus, puis la suite du recensement de [165] §4,
   puis les plus grosses fonctions jamais tentées.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 43,5 % des octets recompilés ; ≥ 3 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
