# Implementation Plan: Phase 13

**Branch**: `012-units-dynamic-bounds` | **Date**: 2026-10-18 | **Spec**: [spec.md](spec.md)

Cinq sous-agents : unités (US1), lecteurs M et N (US2), bornes par pointeurs de données et
unités prouvées (US3), variadiques dans Ghidra (US4). US5 (Flycast) attend l'utilisateur.
Copies `build/ghidra-p13-1..5`. Constitution : inchangée, tous les principes respectés.

Fichiers :
- US1 : `tests/mwshc/`, `symbols/proofs.csv`, `tools/match_*.py`, `docs/57-units-6.md` ;
- US2 : `build/p13-us2/`, `build/p13-us3/` ; fusion et `docs/58-analysis-names-8.md` par
  l'agent principal ;
- US3 : `tools/function_bounds.py`, `symbols/function-bounds.csv`, `tools/translation_units.py`,
  `symbols/source-layout.csv`, `docs/59-bounds-units-names.md` ;
- US4 : `tools/ghidra/` (script des variadiques), `tools/gen_types.py` si nécessaire,
  `docs/60-varargs.md`.
- Tous : `docs/45` (ajouts).
