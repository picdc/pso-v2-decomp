# Implementation Plan: Phase 33

Deux sous-agents (économie), consignes `build/agents/common.txt`.
- US1 unités (sans copie Ghidra) : `tests/mwshc/units/`, `symbols/proofs.csv`,
  `docs/126-units-26.md` ; liste ses fichiers ;
- US2 globales (copie `build/ghidra-p33-2`) : `symbols/globals.csv`, `symbols/types/globals.h`,
  `docs/127-globals-7.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
