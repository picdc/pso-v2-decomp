# Plan : Phase 129

- Six sous-agents Opus, worktrees `../wt/p129-1..6`, branches `phase129-1..6`, base au commit du plan.
- Lot 1 : `TObjCMSprCharSelBG.cpp`, `TPhotonLine.cpp`, `TFogCtrl.cpp`, `TWindowFukidasi.cpp`,
  `gap_8C206CE0.cpp`, `TObjRaderCol.cpp`.
- Lot 2 : `TObjPlayer_8C01E5C0.cpp`, `TODoorMachine01.cpp`, `TObjEneRe7Berura.cpp`,
  `TObjEneMe3Shinowa.cpp`, `TObjDFHorming.cpp`, `TCMCharacter.cpp`, `slime_anim.cpp`, `TTecCtrl.cpp`,
  `TContainerAncient01.cpp`, `TBoss4Type1.cpp`, `TWindowMessageInfomation.cpp`.
- Lot 3 : `tests/mwshc/shc/dricas_*.c` à `near`. Lot 4 : `ask_*.c`, `ppp_*.c`, `mdm_scif_api.c`,
  `hitachi_libc_xtostr.c` à `near`.
- Lot 5 : `tools/mw_compare.py` (lecteur SYSROF), nouvel outil, `tests/mwshc/netsdk/`.
- Lot 6 : `tools/function_bounds.py` et ses données, `symbols/` (bornes, noms de `sdk_text`),
  `tests/mwshc/sdk/`, `tools/sdk_library_proofs.py`.
- Plages de patterns : P8.2860-2879 (lot 1), P8.2880-2899 (lot 2), P9.1460-1479 (lot 3),
  P9.1480-1499 (lot 4).
- Plafonds : 100 variantes écrites et 30 minutes de `permute.py` par fonction ; balayages à 300.
