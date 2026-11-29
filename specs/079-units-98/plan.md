# Implementation Plan: Phase 80

Comme la phase 79 : cinq sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p80-N`, branche `phase80-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Plages P8 : lot N =
P8.(1240 + 20·(N−1)) à P8.(1259 + 20·(N−1)). Sorties : `tests/mwshc/units/`, docs/45,
`docs/183-units-77-lotN.md`. L'agent principal intègre et écrit `docs/183-units-77.md`.
