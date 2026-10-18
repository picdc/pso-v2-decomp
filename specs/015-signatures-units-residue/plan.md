# Implementation Plan: Phase 16

Quatre sous-agents, copies `build/ghidra-p16-1..4`.
- US1 signatures : `tools/infer_signatures.py`, `symbols/analysis-signatures.csv`,
  `tools/gen_types.py`, `docs/72-signatures-3.md` ;
- US2 unités : `tests/mwshc/`, `symbols/proofs.csv`, `tools/match_*.py`, `docs/73-units-9.md` ;
- US3 reliquat : `build/p16-us3/names.csv` (fusion par l'agent principal dans
  `symbols/analysis-names.csv`), `docs/74-game-residue.md` ;
- US4 points ouverts et rendu : `tools/function_bounds.py`, `tools/class_layouts.py`,
  `tools/field_names.py`, `symbols/slot-names.csv`, `symbols/analysis-classes.csv`,
  `symbols/globals.csv`, `tools/ghidra/`, `docs/75-open-points.md`.
Tous : `docs/45` (ajouts). L'agent principal relit (graine 11), intègre, commite.
