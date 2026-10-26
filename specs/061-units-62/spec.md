# Feature Specification: Phase 62 — unités partielles (Opus, sans budget)

**Feature Branch**: `061-units-62`

**Created**: 2026-10-26

**Status**: Ready (phase 61 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 61)

- recompilation : 8 364 fonctions, 42,55 %, 938 unités ([164]) ; recensement des partielles à
  5–10 manques jamais tentés ([164] §4) : `TFootprint`, `TWindowActionPalette`, `TOHealGeneral`,
  `TEffStarLight2D` (lue), `TCameraModeDemo` ; `TPlyOnCountOver` en impasse ([109]).

## User Stories

1. **US1 — Partielles (P1)** : la liste ci-dessus, puis la suite du recensement de [164] §4,
   puis les plus grosses fonctions jamais tentées.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 43,0 % des octets recompilés ; ≥ 3 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
