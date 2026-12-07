# Plan : Phase 128

- Six sous-agents Opus, worktrees `../wt/p128-1..6`, branches `phase128-1..6`, base au commit du plan.
- Lot 1 : `TObjCMSprCharSelBG.cpp`, `TFogCtrl.cpp`, `TPhotonLine.cpp`, `TWindowFukidasi.cpp`,
  `gap_8C206CE0.cpp`, `TObjRaderCol.cpp`, `TCMCharacter.cpp`, `slime_anim.cpp`.
- Lot 2 : `TObjPlayer_8C01E5C0.cpp`, `TObjDFHorming.cpp`, `TObjEneRe2Flower_EffSmoke.cpp`,
  `TBoss4Type1.cpp`, `TWindowMessageInfomation.cpp`, `TContainerAncient01.cpp`, `TTecCtrl.cpp`,
  `TRelFileHolder.cpp`, `TQuestThread.cpp`, `TObjAction_8C043774.cpp`, `TObjEneRe7Berura.cpp`,
  `TObjEneMe3Shinowa.cpp`, `TObjEneDubchik.cpp`, `TWindowSubStatus_8C087974.cpp`,
  `TODoorMachine01.cpp`.
- Lot 3 : fichiers SHC à petites `near` et en-têtes douteux. Lot 4 : fichiers SHC à grand écart.
- Lot 5 : `symbols/` (noms, `sdk-matches.csv`), `tests/mwshc/sdk/`, `tools/match_sdk_libs.py`,
  `tools/sdk_library_proofs.py`.
- Lot 6 : `tools/external/` (nouveau build), petites `near` du jeu (10 fichiers), zones
  `auto_inline off` hors des lots 1 et 2.
- Plages de patterns : P8.2800-2819 (lot 1), P8.2820-2839 (lot 2), P9.1420-1439 (lot 3),
  P9.1440-1459 (lot 4), P8.2840-2859 (lot 6).
- Plafonds : 100 variantes écrites et 30 minutes de `permute.py` par fonction ; balayages à 300.
