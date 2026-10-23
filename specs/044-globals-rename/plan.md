# Implementation Plan: Phase 45

Un sous-agent (Sonnet, budget 80 appels), consignes `build/agents/common.txt`.
- `symbols/globals.csv` (les 280 lignes de [146] seulement), `docs/148-globals-rename.md` ;
  outils non versionnés dans `build/p45-us1/`. Pas de copie Ghidra : l'agent principal mesure par
  la reconstruction (les noms ne changent pas la couverture, seuls les types le peuvent).
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
