# Plan : Phase 126

- Six sous-agents Opus, worktrees `../wt/p126-1..6`, branches `phase126-1..6`, base au commit du plan.
- Lot 1 : `TObjPlayer_8C01E5C0.cpp`, `TObjAction_8C043774.cpp`, `TObjNpcBase.cpp`.
- Lot 2 : 8C1188F0, 8C173400, 8C105264, 8C09C04C, 8C1001B8, 8C0AF604, 8C04B924, 8C129310,
  8C226054, 8C1B4E78.
- Lot 3 : `dricas_bn_*.c`, `dricas_x509*.c`, `dricas_des.c`. Lot 4 : `ask_sysdic.c`,
  `ask_phrases.c`, `ask_reading.c`, `ask_conn.c`, `ask_comkan.c`, `dricas_ssl3_cipher.c`,
  `dricas_md5.c`.
- Lot 5 : `tests/mwshc/sdk/`, `tools/sdk_library_proofs.py`. Lot 6 : `tools/permute.py`,
  `tools/mw_compare.py`.
- Plages de patterns : P8.2720-2739 (lot 1), P8.2740-2759 (lot 2), P9.1340-1359 (lot 3),
  P9.1360-1379 (lot 4).
- Plafonds : 100 variantes écrites et 30 minutes de `permute.py` par fonction ; balayages à 300.
- Intégration par l'agent principal, comme en phase 125.
