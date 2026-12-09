# Plan : Phase 131

- Cinq sous-agents Opus, worktrees `../wt/p131-1..5`, branches `phase131-1..5`, base au commit du plan.
- Lot 1 : `TNpcPlayer.cpp`, `vt8C2823C4.cpp`, `TWindowSubStatus_8C087974.cpp`,
  `TWindowSubCustomEquip.cpp`, `TWindowDD.cpp`, `TProtocol.cpp`, `TObjWarpBoss_8C1E7C88.cpp`,
  `TObjPlayerEnding.cpp`, `TObjNpcBase.cpp`, `TObjEneRe7Berura.cpp`, `TObjEneNanoDrago.cpp`,
  `TObjEneMe3Shinowa.cpp`, `TObjEneDubchik.cpp`, `TObjEneBalClawClaw.cpp`,
  `TObjCMLoadPlDataReq.cpp`, `subcommand_handlers_8C1951DC.cpp`.
- Lot 2 : `TObjPlayer_8C01E5C0.cpp` et les fichiers `near` des lots 1 et 2 de la phase 130.
- Lot 3 : fichiers de preuve qui portent un artifice signalé (inventaire de docs/234-near-11-lot4.md),
  hors fichiers des lots 1 et 2.
- Lot 4 : fichiers de `tests/mwshc/shc/` qui portent une `// near` (24 fichiers).
- Lot 5 : `symbols/`, `tools/function_bounds.py`, `tests/mwshc/sdk/`, `tests/mwshc/netsdk/`.
- Plages de patterns : P8.2960-2979 (lot 1), P8.2980-2999 (lot 2), P8.3000-3019 (lot 3),
  P9.1540-1559 (lot 4).
- Brouillon durable : `../scratch/p131/lotN/`.
- Plafonds : 100 variantes écrites et 30 minutes de `permute.py` par fonction ; balayages à 300.
