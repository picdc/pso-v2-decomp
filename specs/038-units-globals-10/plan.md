# Implementation Plan: Phase 39

Deux sous-agents (économie), consignes `build/agents/common.txt`.
- US1 unités (sans copie Ghidra) : `tests/mwshc/units/`, `symbols/proofs.csv`,
  `docs/138-units-32.md` ; liste ses fichiers ;
- US2 globales (copie `build/ghidra-p39-2`) : `symbols/globals.csv`, `symbols/types/globals.h`
  (à la main), `docs/139-globals-10.md` ; outils non versionnés dans `build/p39-us2/`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
