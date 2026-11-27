# Implementation Plan: Phase 68

Six sous-agents d'unités (Opus, sans budget d'appels), consigne `docs/agents/common.txt`, sans copie
Ghidra. Un worktree par lot (`../wt/p68-N`, branche `phase68-units-N`), liens vers `tools/external`,
`build/baserom.bin`, `build/cw_plugin_host`, copie de docs/45, dossier de brouillon propre.
Plages P8 : lot N = P8.(235 + 15·(N−1)) à P8.(249 + 15·(N−1)). Sorties : nouveaux fichiers de
`tests/mwshc/units/`, `docs/45`, `docs/171-units-65-lotN.md`. L'agent principal intègre
`proofs.csv`, fusionne docs/45 et écrit `docs/171-units-65.md`.
