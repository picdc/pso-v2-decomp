# Feature Specification: Phase 114 — tables de saut, suite

**Feature Branch**: `113-jumptables-2`

**Created**: 2026-12-05

**Status**: Ready (phase 113 close)

**Input**: restes de la phase 113 (docs/217) : un faux début nommé dans l'étendue d'une preuve
(8C04A718), 25 tables SHC de `sdk_text` non recensées, `TLobbyBall_render` sans `switch` dans le C, et
une mesure des corps (code atteint contre corps Ghidra) restée au brouillon.

## User Stories

1. **US1 (P1)** : supprimer le faux début 8C04A718 `TObjAction_receive_player_attack_tail` (règle
   `pool` de `function_bounds.py`) ; la preuve de 8C048F80 le compte. Retirer ou annoter son nom.
2. **US2 (P1)** : étendre `tools/jump_tables.py` à `sdk_text` (tables `half`/`byte` SHC) et les
   appliquer par `ApplyJumpTables.java`.
3. **US3 (P2)** : `TLobbyBall_render` 8C24154C : `switch` absent du C (« Exceeded maximum restarts »).
   Cause, et correction si elle est sûre.
4. **US4 (P2)** : outil versionné de contrôle des corps (`tools/check_bodies.py`) : pour chaque
   fonction prouvée, code atteint depuis l'entrée contre corps de `functions.csv` ; débuts non prouvés
   dans l'étendue d'une preuve. Rapport dans `rebuild.sh`.

## Success Criteria

- **SC-001** : 0 début non prouvé dans une étendue prouvée ; corps tronqués ≤ 3 (cas expliqués).
- **SC-002** : 0 décompilation en échec ; preuves, `check_types` et `check_proofs_symbols` verts.
- **SC-003** : point fixe en au plus 3 passes.
- **SC-004** : bilan dans [218].
