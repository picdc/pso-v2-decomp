# Plan : Phase 132

- Quatre sous-agents Opus, worktrees `../wt/p132-1..4`, branches `phase132-1..4`, base au commit du plan.
- Lot 1 : tous les fichiers de `tests/mwshc/units/` qui portent une `// near`, sauf les fichiers du
  lot 2 ; blocs `near` seulement.
- Lot 2 : fichiers des 16 constructeurs d'ennemis à `(void)` (docs/235-near-12-lot3.md), dont
  `TObjEneBalClawClaw.cpp` (8C124EC4) et `TObjEneNanoDrago.cpp` (8C0BFBC8).
- Lot 3 : `tools/sdk_library_proofs.py`, `tools/coverage.py`, nouvel outil d'équivalence,
  `tests/mwshc/sdk/`, `symbols/` des preuves de bibliothèque.
- Lot 4 : `tests/mwshc/shc/`, `symbols/globals.csv` (`_header`, confiance de `roc_k56` et `dte_vxd`).
- Plages de patterns : P8.3020-3039 (lot 1), P8.3040-3059 (lot 2), P9.1560-1579 (lot 4).
- Brouillon durable : `../scratch/p132/lotN/`.
- Plafonds : 100 variantes écrites et 30 minutes de `permute.py` par fonction ; balayages à 300.
