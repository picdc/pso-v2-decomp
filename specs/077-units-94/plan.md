# Implementation Plan: Phase 78

Comme la phase 77 : quatre sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p78-N`, branche `phase78-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Chaque lot crée le
fichier d'une grosse unité (le lot 4 en crée deux). Plages P8 : lot N = P8.(1060 + 20·(N−1)) à
P8.(1079 + 20·(N−1)). Sorties : `tests/mwshc/units/`, docs/45, `docs/181-units-75-lotN.md`.
L'agent principal intègre et écrit `docs/181-units-75.md`.
