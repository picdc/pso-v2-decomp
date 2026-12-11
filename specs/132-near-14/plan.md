# Plan : Phase 133

- Quatre sous-agents Opus, worktrees `../wt/p133-1..4`, branches `phase133-1..4`, base au commit du plan.
- Lot 1 : fichiers de `tests/mwshc/units/` qui portent une `// near`, sauf ceux du lot 2 ; blocs `near`
  et zones d'inlining voisines des fonctions différées.
- Lot 2 : constructeurs d'ennemis (liste du lot 2 de la phase 132, plus `TObjEneMe1Canadin.cpp`,
  `TObjEnePackBase_8C0E3A94.cpp`), `TEffFreeze.cpp`, `TPhotonYoulla.cpp`.
- Lot 3 : `symbols/globals.csv`, `symbols/types/globals.h`, `tests/mwshc/sdk/`, `tools/sdk_equiv.py`.
- Lot 4 : `tests/mwshc/shc/` et les fichiers à lecture morte hors des lots 1 et 2 :
  `lobby_sync_clock_from_rtc.cpp`, `TItemLoad.cpp`, `TItemProUnit.cpp`, `TOAttackableCol.cpp`,
  `TObjHashiBase.cpp`, `TOVS2Wall01.cpp`, `TTcpSocket.cpp`, `TWindowChallengeResult.cpp`,
  `TWindowDuelResult.cpp`.
- Plages de patterns : P8.3060-3079 (lot 1), P8.3080-3099 (lot 2), P8.3100-3119 et P9.1580-1599 (lot 4).
- Brouillon durable : `../scratch/p133/lotN/`.
- Plafonds : 100 variantes écrites et 30 minutes de `permute.py` par fonction ; balayages à 300.
