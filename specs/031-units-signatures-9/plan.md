# Implementation Plan: Phase 32

Deux sous-agents (économie), consignes `build/agents/common.txt`.
- US1 unités (sans copie Ghidra) : `tests/mwshc/units/`, `symbols/proofs.csv`,
  `docs/124-units-25.md` ; liste ses fichiers ;
- US2 signatures (copie `build/ghidra-p32-2`) : `tools/signatures/`, `tools/infer_signatures.py`,
  `tools/gen_types.py`, `symbols/signatures.csv`, `symbols/analysis-signatures.csv`,
  `docs/125-signatures-9.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
