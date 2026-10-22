# Implementation Plan: Phase 37

Deux sous-agents (économie), consignes `build/agents/common.txt`.
- US1 unités (sans copie Ghidra) : `tests/mwshc/units/`, `symbols/proofs.csv`,
  `docs/134-units-30.md` ; liste ses fichiers ;
- US2 globales (copie `build/ghidra-p37-2`) : `symbols/globals.csv`, `symbols/types/globals.h`,
  `docs/135-globals-9.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
