# Feature Specification: Phase 116 — avertissements du décompilateur

**Feature Branch**: `115-decomp-warnings-1`

**Created**: 2026-12-05

**Status**: Ready (phase 115 close)

**Input**: recensement de `build/decomp` après la phase 115. 99 615 « Removing unreachable block »
(4 832 fonctions) : bruit de la modélisation de `fmov` selon FPSCR.SZ (bit fixé par la convention de
la phase 14), C complet (échantillon 8C123FCC). Restent des avertissements qui peuvent signaler une
perte : « Exceeded maximum restarts » (23 fonctions, dont TBoss1Dragon 8C06C5D8 et 8C06E1EC où un
override de table fait mourir le décompilateur), « Heritage AFTER dead removal » (41), « Do nothing
block with infinite loop » (127), « Type propagation algorithm not settling » (14), « Could not find
normalized switch variable » (3), « Treating indirect jump as call » (144).

## User Stories

1. **US1 (P1)** : « Exceeded maximum restarts » et « Heritage AFTER dead removal » : cause par
   famille ; correction dans le pipeline si elle est sûre ; lien avec la mort sur override.
2. **US2 (P1)** : « Do nothing block with infinite loop » et « Treating indirect jump as call » :
   trier vraies boucles d'attente et vrais sauts de queue contre lectures fausses ; corriger les
   fausses.
3. **US3 (P2)** : « Type propagation not settling », « normalized switch » : cause, correction sûre.
4. **US4 (P2)** : retirer de `build/decomp` le bruit « Removing unreachable block » quand le bloc
   n'est que la branche FPSCR.SZ d'une instruction flottante (vérifié par instruction), sans toucher
   aux autres.

## Success Criteria

- **SC-001** : chaque famille a une cause écrite ; les corrections sont mesurées (C avant/après).
- **SC-002** : 0 décompilation en échec ; preuves, `check_types`, `check_proofs_symbols`,
  `check_bodies` verts ; point fixe en au plus 3 passes.
- **SC-003** : bilan dans [220].
