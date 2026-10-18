# Implementation Plan: Phase 14

**Branch**: `013-fpscr-islands-units` | **Date**: 2026-10-18 | **Spec**: [spec.md](spec.md)

Quatre sous-agents (US1 FPSCR, US2 îlots, US3 unités, US4 slots et classes) ; US5 (Flycast)
attend l'utilisateur, dont le guide de préparation est rédigé en parallèle (docs/66). Copies
`build/ghidra-p14-1..4`. Constitution inchangée.

Fichiers :
- US1 : `tools/ghidra/` (script de convention d'appel), `tools/rebuild.sh`, `tools/gen_types.py`
  si nécessaire, `docs/62-fpscr-render.md` ;
- US2 : `symbols/sdk-analysis-names.csv`, `symbols/globals.csv`, `symbols/types/globals.h`,
  `tools/function_bounds.py`, `symbols/function-bounds.csv`, `symbols/source-layout.csv`,
  `tools/match_sdk_libs.py` (si la méthode d'appariement par instruction devient un générateur),
  `docs/63-islands-integration.md` ;
- US3 : `tests/mwshc/`, `symbols/proofs.csv`, `tools/match_*.py`, `docs/64-units-7.md` ;
- US4 : `symbols/analysis-classes.csv`, `symbols/slot-names.csv`, sorties régénérées,
  `docs/65-classes-slots-2.md`.
- Tous : `docs/45` (ajouts).
