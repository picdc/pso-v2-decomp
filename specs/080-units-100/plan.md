# Implementation Plan: Phase 81

Comme la phase 80 : cinq sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p81-N`, branche `phase81-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Plages P8 : lot N =
P8.(1340 + 20·(N−1)) à P8.(1359 + 20·(N−1)). Sorties : `tests/mwshc/units/`, docs/45,
`docs/184-units-78-lotN.md`. L'agent principal intègre et écrit `docs/184-units-78.md`.
