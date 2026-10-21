# Implementation Plan: Phase 28

Deux sous-agents (économie), consignes `build/agents/common.txt`.
- US1 unités (sans copie Ghidra) : `tests/mwshc/units/`, `symbols/proofs.csv`,
  `docs/116-units-21.md` ; liste ses fichiers ;
- US2 globales (copie `build/ghidra-p28-2`) : `symbols/globals.csv`, `tests/mwshc/include/`
  (renommages seulement), `docs/117-globals-5.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
