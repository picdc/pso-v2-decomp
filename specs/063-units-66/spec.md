# Feature Specification: Phase 64 — unités partielles (Opus, sans budget)

**Feature Branch**: `063-units-66`

**Created**: 2026-10-27

**Status**: Ready (phase 63 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 63)

- recompilation : 8 432 fonctions, 43,56 %, 945 unités ([166]) ; recensement ([166] §4) :
  `TOTrapAncient01` 6/14, `TObjEneDarkGunCenter` 6/15, `TObjHMS_EZRope_Player` 2/11,
  `TObjEneBeast` 8/17, `TOBoss4Bird` 7/16, `TWindowSubQuestBoardSelect` 3/12,
  `TWindowSubCustomSelect` 1/11, `TObjCityAirCar_Car` 3/13, `TObjDFHorming` 4/14.

## User Stories

1. **US1 — Partielles (P1)** : la liste ci-dessus, puis les plus grosses fonctions jamais
   tentées.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 44,0 % des octets recompilés ; ≥ 3 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
