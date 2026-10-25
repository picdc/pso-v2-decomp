# Feature Specification: Phase 58 — unités partielles (Opus, sans budget)

**Feature Branch**: `057-units-54`

**Created**: 2026-10-25

**Status**: Ready (phase 57 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 57)

- recompilation : 8 147 fonctions, 39,78 %, 925 unités, 258 partielles ([160]) ; partielles dont
  tous les manques sont jamais tentés : `TWindowSubShortMail`, `TWindowSubMag`, `TOKurage` et
  autres du recensement de [159].

## User Stories

1. **US1 — Partielles (P1)** : `TWindowSubShortMail`, `TWindowSubMag`, `TOKurage`, puis les autres
   partielles à manques jamais tentés, puis les plus grosses fonctions jamais tentées.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 40,2 % des octets recompilés ; ≥ 2 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
