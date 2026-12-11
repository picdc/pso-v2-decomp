# Plan : Phase 135

- Quatre sous-agents Opus, worktrees `../wt/p135-1..4`, branches `phase135-1..4`, base au commit du plan.
- Lot 1 : `tools/run_proofs.sh`, `tools/coverage.py`, `tools/check_proofs_symbols.py` si besoin,
  `tests/mwshc/sdksrc/dl_*.c` (fichiers dont le nom commence par `dl`).
- Lot 2 : `tests/mwshc/sdksrc/` hors `dl*` (un fichier par module, préfixe du module).
- Lot 3 : `tests/mwshc/shc/`.
- Lot 4 : `symbols/` (bornes : fichiers d'override des débuts et tailles), `tools/` du pipeline de bornes,
  et les preuves des 5 fonctions du jeu (nouveaux fichiers seulement).
- Plages de patterns : P9.1620-1639 (lot 1), P9.1640-1659 (lot 2), P9.1660-1679 (lot 3), P8.3160-3179 (lot 4).
- Brouillon durable : `../scratch/p135/lotN/`.
- Plafonds : 100 variantes écrites et 30 minutes de `permute.py` par fonction ; balayages à 300.
