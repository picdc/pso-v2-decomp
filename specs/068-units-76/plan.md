# Implementation Plan: Phase 69

Comme la phase 68 ([171]) : six sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p69-N`, branche `phase69-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Plages P8 : lot N =
P8.(330 + 15·(N−1)) à P8.(344 + 15·(N−1)). Sorties : nouveaux fichiers de `tests/mwshc/units/`,
docs/45, `docs/172-units-66-lotN.md`. L'agent principal intègre, fusionne docs/45, écrit
`docs/172-units-66.md`, puis lance `tools/permute.py` sur les impasses (US2).
