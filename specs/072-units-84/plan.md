# Implementation Plan: Phase 73

Comme la phase 72 : trois sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p73-N`, branche `phase73-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Chaque lot reprend
les deux fichiers d'unité qu'il a créés en phase 72, puis crée celui d'une unité neuve. Plages P8 :
lot N = P8.(660 + 20·(N−1)) à P8.(679 + 20·(N−1)). Sorties : `tests/mwshc/units/`, docs/45,
`docs/176-units-70-lotN.md`. L'agent principal intègre et écrit `docs/176-units-70.md`.
