# Implementation Plan: Phase 76

Comme la phase 75 : quatre sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p76-N`, branche `phase76-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Chaque lot crée
deux fichiers d'unité neufs ; les lots 2 et 3 font d'abord une reprise courte. Plages P8 : lot N =
P8.(900 + 20·(N−1)) à P8.(919 + 20·(N−1)). Sorties : `tests/mwshc/units/`, docs/45,
`docs/179-units-73-lotN.md`. L'agent principal intègre et écrit `docs/179-units-73.md`.
