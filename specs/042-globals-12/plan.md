# Implementation Plan: Phase 43

Un sous-agent (Sonnet, budget 80 appels), consignes `build/agents/common.txt`.
- US1 globales (copie `build/ghidra-p43-2`) : `symbols/globals.csv`, `symbols/types/globals.h`
  (à la main), `docs/146-globals-12.md` ; outils non versionnés dans `build/p43-us1/`. L'agent
  lance l'export final au premier plan (pas en tâche de fond) pour qu'une coupure ne le perde pas.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
