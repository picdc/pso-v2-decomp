# Implementation Plan: Phase 35

Deux sous-agents (économie), consignes `build/agents/common.txt`.
- US1 unités (sans copie Ghidra) : `tests/mwshc/units/`, `symbols/proofs.csv`,
  `docs/130-units-28.md` ; liste ses fichiers ;
- US2 globales (copie `build/ghidra-p35-2`) : `symbols/globals.csv`, `symbols/types/globals.h`,
  `docs/131-globals-8.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
