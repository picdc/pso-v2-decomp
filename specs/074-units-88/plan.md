# Implementation Plan: Phase 75

Comme la phase 74 : quatre sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p75-N`, branche `phase75-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Chaque lot reprend
les deux fichiers d'unité qu'il a créés en phase 74 (fonctions jamais tentées d'abord), puis, pour
les lots 1 à 3, crée celui d'une unité neuve. Plages P8 : lot N = P8.(820 + 20·(N−1)) à
P8.(839 + 20·(N−1)). Sorties : `tests/mwshc/units/`, docs/45, `docs/178-units-72-lotN.md`.
L'agent principal intègre et écrit `docs/178-units-72.md`.
