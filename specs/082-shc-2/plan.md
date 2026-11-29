# Implementation Plan: Phase 83

Quatre sous-agents (Opus, sans budget), consigne `docs/agents/common.txt`, un worktree par lot
(`../wt/p83-N`, branche `phase83-N`), liens vers `tools/external`, `build/baserom.bin`,
`build/cw_plugin_host`, brouillon propre. Fichiers `.c` dans `tests/mwshc/shc/` (un fichier par
objet de bibliothèque, `@unit-partial` de l'îlot), `// @compiler shc-5.1r13`. Plages P9 : lot N =
P9.(20·N) à P9.(20·N + 19). Documents `docs/186-units-80-lotN.md`. L'agent principal intègre et écrit
`docs/186-units-80.md`.
