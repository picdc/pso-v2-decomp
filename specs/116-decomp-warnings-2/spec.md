# Feature Specification: Phase 117 — avertissements du décompilateur, suite

**Feature Branch**: `116-decomp-warnings-2`

**Created**: 2026-12-05

**Status**: Ready (phase 116 close)

**Input**: restes de docs/220 : « Do nothing block with infinite loop » (150), « Heritage AFTER dead
removal » (42), « Exceeded maximum restarts » (23), 972 blocs « unreachable » sur `shld`/`shad`/`div1`
(branchement interne du p-code), tables `_quick_*mvn` chargées par littéral, `jmp` de 8C3862CC et
8C38628C vers 8C38631C, `kmiWaitVlank` 8C3C359C (compteur non `VOLATILE`), `CONCAT31(extraout_var…)`
de 8C35B7EA et 8C35B802.

## User Stories

1. **US1 (P1)** : boucles infinies : trier vraies (attente, tâches) et fausses (variable lue une fois
   faute de `volatile`, registre matériel, interruption) ; marquer `VOLATILE` les variables et
   registres partagés avec une interruption ou le matériel, par une règle documentée.
2. **US2 (P1)** : blocs « unreachable » de `shld`/`shad`/`div1` : même filtrage vérifié par
   instruction que la phase 116.
3. **US3 (P2)** : tables `_quick_*mvn` et `jmp` vers 8C38631C : lecture, correction sûre.
4. **US4 (P2)** : Heritage et restarts : causes par famille ; correction seulement si sûre et mesurée.
   `CONCAT31` des appelés `s8`/`s16`.

## Success Criteria

- **SC-001** : chaque famille a une cause écrite ; corrections mesurées (C avant/après, échantillon).
- **SC-002** : aucun type de retour ne recule dans `build/decomp` ; 0 décompilation en échec ;
  contrôles verts ; point fixe en au plus 3 passes.
- **SC-003** : bilan dans [221].
