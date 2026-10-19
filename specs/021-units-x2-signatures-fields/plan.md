# Implementation Plan: Phase 22

Quatre sous-agents, copies `build/ghidra-p22-1..4`, consignes `build/agents/common.txt`.
- US1 unités 8C010000–8C14FFFF et US2 unités 8C150000–8C28FFFF : `tests/mwshc/` (chacun ses
  fichiers, dans sa plage), `symbols/proofs.csv` (ajouts seulement, à leur adresse),
  `docs/97-units-15a.md`, `docs/98-units-15b.md` ;
- US3 signatures : `tools/signatures/`, `tools/infer_signatures.py`, `tools/gen_types.py`,
  `docs/99-signatures-5.md` ;
- US4 champs : `tools/field_names.py`, `tools/class_layouts.py`, `symbols/analysis-fields.csv`,
  `docs/100-field-roles-11.md`.
Tous : `docs/45` (ajouts).
