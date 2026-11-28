# Implementation Plan: Phase 71

Comme les phases 68 à 70 : six sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p71-N`, branche `phase71-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Chaque lot reprend
trois fichiers d'unité de la phase 70 (qu'il est seul à modifier) et crée le fichier d'une unité
neuve. Plages P8 : lot N = P8.(510 + 15·(N−1)) à P8.(524 + 15·(N−1)). Sorties : `tests/mwshc/units/`,
docs/45, `docs/174-units-68-lotN.md`. L'agent principal intègre et écrit `docs/174-units-68.md`.
