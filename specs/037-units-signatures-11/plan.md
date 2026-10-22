# Implementation Plan: Phase 38

Deux sous-agents (économie), consignes `build/agents/common.txt`.
- US1 unités (sans copie Ghidra) : `tests/mwshc/units/`, `symbols/proofs.csv`,
  `docs/136-units-31.md` ; liste ses fichiers ;
- US2 signatures (copie `build/ghidra-p38-2`) : `tools/signatures/`, `tools/infer_signatures.py`,
  `tools/gen_types.py`, `symbols/signatures.csv`, `symbols/analysis-signatures.csv`,
  `docs/137-signatures-11.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
