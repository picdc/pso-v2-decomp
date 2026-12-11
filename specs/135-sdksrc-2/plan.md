# Plan : Phase 136

- Quatre sous-agents Opus, worktrees `../wt/p136-1..4`, branches `phase136-1..4`, base au commit du plan.
- Lot 1 : `tests/mwshc/sdksrc/mwsfd*.c` (et nouveaux fichiers `mw*.c` de Sofdec).
- Lot 2 : `tests/mwshc/sdksrc/` : `gdfs*.c`, `sg_exck.c`, `sydds.c`, `syg2.c` (et nouveaux fichiers de Shinobi).
- Lot 3 : `tests/mwshc/sdksrc/` : `tcp*.c`, `dl*.c` (et nouveaux fichiers du réseau).
- Lot 4 : `symbols/`, `tools/function_bounds.py`, `tools/ghidra/`.
- Aucun lot ne touche `tests/mwshc/sdk/equiv_*.equiv` : régénérés à l'intégration.
- Plages de patterns : P9.1680-1699 (lot 1), P9.1700-1719 (lot 2), P9.1720-1739 (lot 3), P8.3180-3199 (lot 4).
- Brouillon durable : `../scratch/p136/lotN/`.
- Plafonds : 100 variantes écrites et 30 minutes de `permute.py` par fonction ; balayages à 300.
