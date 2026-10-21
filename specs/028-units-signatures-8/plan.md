# Implementation Plan: Phase 29

Deux sous-agents (économie), consignes `build/agents/common.txt`.
- US1 unités (sans copie Ghidra) : `tests/mwshc/units/`, `symbols/proofs.csv`,
  `docs/118-units-22.md` ; liste ses fichiers ;
- US2 signatures (copie `build/ghidra-p29-2`) : `tools/signatures/`, `tools/infer_signatures.py`,
  `symbols/analysis-names.csv` (renommages ponctuels), `symbols/proof-exceptions.csv`,
  `docs/119-signatures-8.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
