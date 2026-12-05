# Implementation Plan: Phase 112

US1 par l'agent principal. US2 (trous au-delà de 8C1F3000 : îlots SHC, sauf 8C23A11A) et US3 (cœur
mwshc, avant 8C1F3000) : deux sous-agents Opus, worktrees `../wt/p112-N`. Plages P9.985 à P9.999 (SHC)
et P8.2440 à P8.2459 (mwshc). Un début de fonction nouveau compte dès qu'une `@addr` le prouve
(règle `proof` de `function_bounds.py`) ; sinon le lot le note pour une ligne `manual`.
Documents `docs/216-bounds-1-lotN.md` ; l'agent principal écrit `docs/216-bounds-1.md`.
