# Implementation Plan: Phase 82

Quatre sous-agents (Opus, sans budget), consigne `docs/agents/common.txt`, un worktree par lot
(`../wt/p82-N`, branche `phase82-N`), liens vers `tools/external`, `build/baserom.bin`,
`build/cw_plugin_host`, brouillon propre.

- Lot 1 (SHC) : outils (`tools/shc.sh`, `run_proofs.sh`, `mw_compare.py`), fichiers de preuve SHC
  dans `tests/mwshc/units/` ou un répertoire voisin, calibrage, document `docs/185-units-79-lot1.md`.
- Lots 2 à 4 (mwshc) : grosses fonctions jamais tentées ; documents `docs/185-units-79-lotN.md`.

Plages P8 : lot N = P8.(1440 + 20·(N−1)) à P8.(1459 + 20·(N−1)). L'agent principal intègre, vérifie
que la suite mwshc est inchangée et écrit `docs/185-units-79.md`.
