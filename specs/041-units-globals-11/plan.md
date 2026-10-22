# Implementation Plan: Phase 42

Deux sous-agents (économie), consignes `build/agents/common.txt`.
- US1 unités (sans copie Ghidra) : `tests/mwshc/units/`, `symbols/proofs.csv`,
  `docs/144-units-35.md` ; liste ses fichiers ;
- US2 globales (copie `build/ghidra-p42-2`) : `symbols/globals.csv`, `symbols/types/globals.h`
  (à la main), `docs/145-globals-11.md` ; outils non versionnés dans `build/p42-us2/`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
