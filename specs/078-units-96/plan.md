# Implementation Plan: Phase 79

Comme la phase 78, avec cinq sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p79-N`, branche `phase79-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Plages P8 : lot N =
P8.(1140 + 20·(N−1)) à P8.(1159 + 20·(N−1)). Sorties : `tests/mwshc/units/`, docs/45,
`docs/182-units-76-lotN.md`. L'agent principal intègre et écrit `docs/182-units-76.md`.
