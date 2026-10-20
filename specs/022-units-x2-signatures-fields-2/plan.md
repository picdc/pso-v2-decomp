# Implementation Plan: Phase 23

Quatre sous-agents, copies `build/ghidra-p23-1..4`, consignes `build/agents/common.txt`.
- US1 / US2 unités par moitié : `tests/mwshc/` (chacun sa plage), `symbols/proofs.csv` (ajouts),
  `docs/101-units-16a.md`, `docs/102-units-16b.md` ; chacun liste ses fichiers dans son rapport
  (l'agent principal ne commite que ceux-là) ;
- US3 signatures : `tools/signatures/`, `tools/infer_signatures.py`, `tools/gen_types.py`,
  `docs/103-signatures-6.md` ;
- US4 champs : `symbols/analysis-fields.csv`, `docs/104-field-roles-12.md`.
