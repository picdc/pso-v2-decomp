# Implementation Plan: Phase 20

Quatre sous-agents, copies `build/ghidra-p20-1..4`.
- US1 cohérence : nouvel outil `tools/check_proofs_symbols.py` (branché dans `rebuild.sh` par
  l'agent principal), corrections dans `build/p20-us1/names.csv` (fusion par l'agent principal),
  `docs/89-proof-consistency.md` ;
- US2 signatures : `tools/signatures/`, `tools/infer_signatures.py`, `tools/gen_types.py`,
  `docs/90-signatures-4.md` ;
- US3 unités : `tests/mwshc/`, `symbols/proofs.csv`, `docs/91-units-13.md` ;
- US4 champs : `symbols/analysis-fields.csv`, `docs/92-field-roles-9.md`.
Tous : `docs/45` (ajouts).
