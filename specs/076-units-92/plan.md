# Implementation Plan: Phase 77

Comme la phase 76 : quatre sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p77-N`, branche `phase77-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Chaque lot crée un
fichier d'unité pour une grosse unité, puis poursuit une unité de la phase 76. Plages P8 : lot N =
P8.(980 + 20·(N−1)) à P8.(999 + 20·(N−1)), soit P8.980 à P8.1059. Sorties : `tests/mwshc/units/`,
docs/45, `docs/180-units-74-lotN.md`. L'agent principal intègre et écrit `docs/180-units-74.md`.
