# Implementation Plan: Phase 70

Comme les phases 68 et 69 ([171], [172]) : six sous-agents d'unités (Opus, sans budget), consigne
`docs/agents/common.txt`, un worktree par lot (`../wt/p70-N`, branche `phase70-units-N`), liens vers
`tools/external`, `build/baserom.bin`, `build/cw_plugin_host`, brouillon propre. Plages P8 : lot N =
P8.(420 + 15·(N−1)) à P8.(434 + 15·(N−1)). Sorties : nouveaux fichiers de `tests/mwshc/units/`,
docs/45, `docs/173-units-67-lotN.md`. L'agent principal intègre, fusionne docs/45 et écrit
`docs/173-units-67.md`.
