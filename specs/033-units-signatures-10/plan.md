# Implementation Plan: Phase 34

Deux sous-agents (économie), consignes `build/agents/common.txt`.
- US1 unités (sans copie Ghidra) : `tests/mwshc/units/`, `symbols/proofs.csv`,
  `docs/128-units-27.md` ; liste ses fichiers ;
- US2 signatures (copie `build/ghidra-p34-2`) : `tools/signatures/`, `tools/infer_signatures.py`,
  `tools/gen_types.py`, `symbols/signatures.csv`, `symbols/analysis-signatures.csv`,
  `docs/129-signatures-10.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
