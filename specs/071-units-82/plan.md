# Implementation Plan: Phase 72

Comme la phase 71, avec **trois** sous-agents d'unités au lieu de six (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p72-N`, branche `phase72-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Chaque lot reprend
deux fichiers d'unité de la phase 71 et crée les fichiers de deux unités neuves (unités neuves
d'abord). Plages P8 : lot N = P8.(600 + 20·(N−1)) à P8.(619 + 20·(N−1)). Sorties :
`tests/mwshc/units/`, docs/45, `docs/175-units-69-lotN.md`. L'agent principal intègre et écrit
`docs/175-units-69.md`.
