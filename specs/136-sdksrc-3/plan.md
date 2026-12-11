# Plan : Phase 137

- Quatre sous-agents Opus, worktrees `../wt/p137-1..4`, branches `phase137-1..4`, base au commit du plan.
- Lot 1 : `tests/mwshc/sdksrc/mwsfd.c`, `mwsfdsub.c`.
- Lot 2 : `tests/mwshc/sdksrc/gdfs.c`.
- Lot 3 : `tests/mwshc/sdksrc/` : `tcp*.c`, `dl*.c`.
- Lot 4 : `tests/mwshc/sdksrc/` : `syg2.c`, `sg_exck.c`, `sydds.c` ; `symbols/` (globales de gdfs lues dans
  `gdfs.c` en lecture seule, signature de `mwPlyGetDispZ`).
- Aucun lot ne touche `tests/mwshc/sdk/equiv_*.equiv` : régénérés à l'intégration.
- Plages de patterns : P9.1740-1759 (lot 1), P9.1760-1779 (lot 2), P9.1780-1799 (lot 3), P9.1800-1819 et
  P8.3200-3219 (lot 4).
- Brouillon durable : `../scratch/p137/lotN/`.
- Plafonds : 100 variantes écrites et 30 minutes de `permute.py` par fonction ; balayages à 300.
