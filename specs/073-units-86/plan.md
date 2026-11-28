# Implementation Plan: Phase 74

Comme la phase 73 : quatre sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p74-N`, branche `phase74-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Chaque lot reprend
d'abord ses unités presque complètes (effort borné), puis crée deux fichiers d'unité neufs. Plages
P8 : lot N = P8.(740 + 20·(N−1)) à P8.(759 + 20·(N−1)). Sorties : `tests/mwshc/units/`, docs/45,
`docs/177-units-71-lotN.md`. L'agent principal intègre et écrit `docs/177-units-71.md`.
