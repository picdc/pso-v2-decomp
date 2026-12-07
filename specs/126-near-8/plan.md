# Plan : Phase 127

- Six sous-agents Opus, worktrees `../wt/p127-1..6`, branches `phase127-1..6`, base au commit du plan.
- Lot 1 : `TWindowSubTechnique.cpp`, `TObjNpcBase.cpp` ; recensement en lecture seule ailleurs.
- Lot 2 : petites `near` du jeu (14 fonctions, 12 fichiers). Lot 3 : petites `near` SHC.
  Lot 4 : `_xtostr`, `ssl2_get_server_hello`, `ask_connection_score`, `des_set_key`, `UA_Query`.
- Lot 5 : `symbols/` (noms), `tests/mwshc/sdk/`, `tools/sdk_library_proofs.py`.
- Lot 6 : `tools/permute.py`, `docs/223-shc-8-tools.md`.
- Plages de patterns : P8.2760-2779 (lot 1), P8.2780-2799 (lot 2), P9.1380-1399 (lot 3),
  P9.1400-1419 (lot 4).
- Plafonds : 100 variantes écrites et 30 minutes de `permute.py` par fonction ; balayages à 300.
