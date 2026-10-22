# Implementation Plan: Phase 41

Deux sous-agents (économie), consignes `build/agents/common.txt`.
- US1 unités (sans copie Ghidra) : `tests/mwshc/units/`, `symbols/proofs.csv`,
  `docs/142-units-34.md` ; liste ses fichiers ;
- US2 signatures (copie `build/ghidra-p41-2`) : `tools/signatures/`, `tools/infer_signatures.py`,
  `tools/gen_types.py`, `symbols/signatures.csv`, `symbols/analysis-signatures.csv`,
  `symbols/types/base.h` (ajouts à la main seulement), `docs/143-signatures-13.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
